"""Scope-enforcement triggers, Row-Level Security (RLS), and seed RBAC data.

Revision ID: 002_rls_triggers_and_seed
Revises: 001_initial_schema
Create Date: 2026-12-21 22:11:00.000000

"""
from typing import Sequence, Union

from alembic import op


revision: str = "002_rls_triggers_and_seed"
down_revision: Union[str, Sequence[str], None] = "001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


ORG_ISOLATED_TABLES = [
    "hospital_branches",
    "hospital_memberships",
    "membership_roles",
    "departments",
    "management_assignments",
    "doctor_hospital_requests",
    "doctor_branch_assignments",
    "doctor_departments",
    "doctor_schedules",
    "doctor_leaves",
    "staff_branch_assignments",
    "staff_schedules",
    "staff_attendance",
    "hospital_patients",
    "patient_contacts",
    "patient_allergies",
    "patient_conditions",
    "patient_consents",
    "appointment_requests",
    "appointments",
    "appointment_status_history",
    "patient_care_team",
    "lab_orders",
    "iot_devices",
    "device_patient_assignments",
    "iot_measurement_summaries",
    "prediction_feedback",
    "file_metadata",
    "audit_logs",
]

CARE_SCOPED_CLINICAL_TABLES = [
    "medical_records",
    "diagnoses",
    "prescriptions",
    "lab_reports",
    "iot_readings",
    "predictions",
]


def upgrade() -> None:
    # 1. Enforce role_scope separation between platform_user_roles and membership_roles
    op.execute(
        """
        CREATE OR REPLACE FUNCTION enforce_platform_role_scope()
        RETURNS TRIGGER AS $$
        DECLARE
            v_scope VARCHAR(20);
        BEGIN
            SELECT role_scope INTO v_scope FROM roles WHERE id = NEW.role_id;
            IF v_scope IS DISTINCT FROM 'platform' THEN
                RAISE EXCEPTION 'Only platform-scoped roles may be assigned in platform_user_roles';
            END IF;
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_enforce_platform_role_scope
        BEFORE INSERT OR UPDATE OF role_id ON platform_user_roles
        FOR EACH ROW EXECUTE FUNCTION enforce_platform_role_scope();
        """
    )

    op.execute(
        """
        CREATE OR REPLACE FUNCTION enforce_org_role_scope()
        RETURNS TRIGGER AS $$
        DECLARE
            v_scope VARCHAR(20);
        BEGIN
            SELECT role_scope INTO v_scope FROM roles WHERE id = NEW.role_id;
            IF v_scope IS DISTINCT FROM 'organization' THEN
                RAISE EXCEPTION 'Only organization-scoped roles may be assigned in membership_roles';
            END IF;
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_enforce_org_role_scope
        BEFORE INSERT OR UPDATE OF role_id ON membership_roles
        FOR EACH ROW EXECUTE FUNCTION enforce_org_role_scope();
        """
    )

    # 2. Organization-level RLS policies (fail-closed if app.current_org_id is unset)
    for table in ORG_ISOLATED_TABLES:
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(
            f"""
            CREATE POLICY org_isolation_{table} ON {table}
            USING (
                current_setting('app.is_platform_admin', true) = 'true'
                OR organization_id = NULLIF(current_setting('app.current_org_id', true), '')::uuid
            )
            WITH CHECK (
                current_setting('app.is_platform_admin', true) = 'true'
                OR organization_id = NULLIF(current_setting('app.current_org_id', true), '')::uuid
            );
            """
        )

    # 3. Care-scoped clinical RLS policies (patient self-view, care team/appointment, or explicit consent)
    for table in CARE_SCOPED_CLINICAL_TABLES:
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(
            f"""
            CREATE POLICY clinical_access_{table}_select ON {table}
            FOR SELECT
            USING (
                current_setting('app.is_platform_admin', true) = 'true'
                OR (
                    organization_id = NULLIF(current_setting('app.current_org_id', true), '')::uuid
                    AND (
                        EXISTS (
                            SELECT 1 FROM hospital_patients hp
                            WHERE hp.id = {table}.hospital_patient_id
                              AND hp.patient_user_id = NULLIF(current_setting('app.current_user_id', true), '')::uuid
                        )
                        OR EXISTS (
                            SELECT 1 FROM doctor_branch_assignments dba
                            WHERE dba.membership_id = NULLIF(current_setting('app.current_membership_id', true), '')::uuid
                              AND dba.organization_id = {table}.organization_id
                              AND dba.status = 'active'
                              AND (
                                  EXISTS (
                                      SELECT 1 FROM patient_care_team pct
                                      WHERE pct.hospital_patient_id = {table}.hospital_patient_id
                                        AND pct.doctor_branch_assignment_id = dba.id
                                        AND pct.status = 'active'
                                  )
                                  OR EXISTS (
                                      SELECT 1 FROM appointments a
                                      WHERE a.hospital_patient_id = {table}.hospital_patient_id
                                        AND a.doctor_branch_assignment_id = dba.id
                                        AND a.status NOT IN ('cancelled')
                                  )
                              )
                        )
                        OR EXISTS (
                            SELECT 1 FROM patient_consents pc
                            WHERE pc.hospital_patient_id = {table}.hospital_patient_id
                              AND pc.organization_id = {table}.organization_id
                              AND pc.granted_to_membership_id = NULLIF(current_setting('app.current_membership_id', true), '')::uuid
                              AND pc.status = 'active'
                              AND pc.effective_from <= now()
                              AND (pc.effective_to IS NULL OR pc.effective_to > now())
                        )
                    )
                )
            );
            """
        )
        op.execute(
            f"""
            CREATE POLICY clinical_access_{table}_write ON {table}
            FOR ALL
            USING (
                current_setting('app.is_platform_admin', true) = 'true'
                OR organization_id = NULLIF(current_setting('app.current_org_id', true), '')::uuid
            )
            WITH CHECK (
                current_setting('app.is_platform_admin', true) = 'true'
                OR organization_id = NULLIF(current_setting('app.current_org_id', true), '')::uuid
            );
            """
        )

    # 4. Seed baseline platform and organization roles
    op.execute(
        """
        INSERT INTO roles (id, name, role_scope, description) VALUES
            (gen_random_uuid(), 'platform_super_admin', 'platform', 'Full platform administration'),
            (gen_random_uuid(), 'platform_support', 'platform', 'Platform support and diagnostics'),
            (gen_random_uuid(), 'platform_ml_ops', 'platform', 'AI/ML model registry management'),
            (gen_random_uuid(), 'hospital_admin', 'organization', 'Full hospital organization administration'),
            (gen_random_uuid(), 'hospital_manager', 'organization', 'Branch or department management'),
            (gen_random_uuid(), 'doctor', 'organization', 'Licensed physician'),
            (gen_random_uuid(), 'nurse', 'organization', 'Nursing staff'),
            (gen_random_uuid(), 'lab_technician', 'organization', 'Laboratory diagnostics staff'),
            (gen_random_uuid(), 'receptionist', 'organization', 'Front-desk and appointment coordination')
        ON CONFLICT (name, role_scope) DO NOTHING;
        """
    )

    # 5. Seed baseline permissions
    op.execute(
        """
        INSERT INTO permissions (id, permission_code, description) VALUES
            (gen_random_uuid(), 'platform.org.manage', 'Create and manage hospital organizations'),
            (gen_random_uuid(), 'platform.ai_model.manage', 'Manage AI models and versions'),
            (gen_random_uuid(), 'org.branch.manage', 'Create and manage hospital branches'),
            (gen_random_uuid(), 'org.member.manage', 'Manage hospital memberships and roles'),
            (gen_random_uuid(), 'doctor_request.review', 'Approve or reject doctor join requests'),
            (gen_random_uuid(), 'patient.register', 'Register patients in a hospital'),
            (gen_random_uuid(), 'patient.clinical.read', 'Read authorized patient clinical records'),
            (gen_random_uuid(), 'medical_record.write', 'Create versioned medical records'),
            (gen_random_uuid(), 'diagnosis.write', 'Record clinical diagnoses'),
            (gen_random_uuid(), 'prescription.write', 'Issue prescriptions'),
            (gen_random_uuid(), 'lab_order.write', 'Order laboratory tests'),
            (gen_random_uuid(), 'lab_report.upload', 'Upload and verify lab reports'),
            (gen_random_uuid(), 'appointment.manage', 'Manage appointments and schedules'),
            (gen_random_uuid(), 'iot.device.manage', 'Register and assign IoT devices'),
            (gen_random_uuid(), 'iot.reading.read', 'View patient IoT measurements'),
            (gen_random_uuid(), 'ai_prediction.read', 'View AI risk assessments'),
            (gen_random_uuid(), 'ai_prediction.feedback', 'Submit clinician feedback on AI predictions'),
            (gen_random_uuid(), 'audit_log.read', 'View audit logs')
        ON CONFLICT (permission_code) DO NOTHING;
        """
    )


def downgrade() -> None:
    for table in CARE_SCOPED_CLINICAL_TABLES:
        op.execute(f"DROP POLICY IF EXISTS clinical_access_{table}_write ON {table}")
        op.execute(f"DROP POLICY IF EXISTS clinical_access_{table}_select ON {table}")
        op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY")

    for table in ORG_ISOLATED_TABLES:
        op.execute(f"DROP POLICY IF EXISTS org_isolation_{table} ON {table}")
        op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY")

    op.execute("DROP TRIGGER IF EXISTS trg_enforce_org_role_scope ON membership_roles")
    op.execute("DROP FUNCTION IF EXISTS enforce_org_role_scope()")
    op.execute("DROP TRIGGER IF EXISTS trg_enforce_platform_role_scope ON platform_user_roles")
    op.execute("DROP FUNCTION IF EXISTS enforce_platform_role_scope()")
