# 05 — Access Control, RBAC, Consent & Row-Level Security (RLS)

## 1. Platform-Level vs. Organization-Level Roles (Correction #16)

`roles.role_scope` partitions all roles into two non-overlapping namespaces:

| Scope | Table Used | Example Roles | Who Can Grant |
|---|---|---|---|
| `platform` | `platform_user_roles` | `platform_super_admin`, `platform_support`, `platform_ml_ops` | Only `platform_super_admin` |
| `organization` | `membership_roles` | `hospital_admin`, `hospital_manager`, `doctor`, `nurse`, `lab_technician`, `receptionist` | `hospital_admin` / `hospital_manager` (within their own `organization_id` only) |

**Database Guardrail:** PostgreSQL triggers (and application validation) reject inserting a `'platform'` role into `membership_roles` or an `'organization'` role into `platform_user_roles`. A `hospital_admin` can never escalate to or grant platform-level privileges.

---

## 2. Role-Permission Matrix

| Permission Code | Platform Super Admin | Hospital Admin | Hospital Manager | Doctor | Nurse / Staff | Lab Tech | Receptionist | Patient (Self) |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| `platform.org.manage` | Yes | — | — | — | — | — | — | — |
| `platform.ai_model.manage` | Yes | — | — | — | — | — | — | — |
| `org.branch.manage` | — | Yes | Branch-scoped | — | — | — | — | — |
| `org.member.manage` | — | Yes | Branch-scoped | — | — | — | — | — |
| `doctor_request.review` | — | Yes | Yes | — | — | — | — | — |
| `patient.register` | — | Yes | Yes | — | — | — | Yes | — |
| `patient.clinical.read` | — | Metadata only | Metadata only | Care-scoped | Care-scoped | Order-scoped | — | Own only |
| `medical_record.write` | — | — | — | Care-scoped | Vitals only | — | — | — |
| `diagnosis.write` | — | — | — | Care-scoped | — | — | — | — |
| `prescription.write` | — | — | — | Care-scoped | — | — | — | — |
| `lab_order.write` | — | — | — | Care-scoped | — | — | — | — |
| `lab_report.upload` | — | — | — | — | — | Yes | — | — |
| `appointment.manage` | — | Yes | Yes | Own branch | Branch-scoped | — | Yes | Request/Cancel own |
| `iot.device.manage` | — | Yes | Yes | — | Branch-scoped | — | — | — |
| `iot.reading.read` | — | — | — | Care-scoped | Care-scoped | — | — | Own only |
| `ai_prediction.read` | — | — | — | Care-scoped | — | — | — | Own only |
| `ai_prediction.feedback` | — | — | — | Care-scoped | — | — | — | — |
| `audit_log.read` | Platform-wide | Org-wide | — | — | — | — | — | — |

---

## 3. Doctor Approval Workflow (Correction #2)

1. A verified doctor (`doctor_profiles.verification_status = 'verified'`) submits a row to `doctor_hospital_requests` (`status = 'pending'`).
2. **Zero access is granted** at submission time.
3. An authorized `hospital_admin` or `hospital_manager` reviews the request in a single atomic transaction:
   - Updates `doctor_hospital_requests.status = 'approved'`, sets `reviewed_by_membership_id` and `reviewed_at`.
   - Inserts or activates `hospital_memberships` (`membership_type = 'doctor'`, `status = 'active'`).
   - Inserts `membership_roles` assigning the organization `'doctor'` role.
   - Inserts `doctor_branch_assignments` for the approved branch(es) (`status = 'active'`).
   - Optionally inserts `doctor_departments` for approved department(s).
   - Writes `notifications` and `audit_logs`.

---

## 4. Patient Access Rules & Consent Workflow (Corrections #5 & #6)

### Doctor / Clinician Access Rule
A doctor in Organization $O$ can access `medical_records`, `diagnoses`, `prescriptions`, `lab_reports`, `iot_readings`, and `predictions` for `hospital_patient_id = P` **only if** at least one of these holds:
1. **Active Care Team:** Exists an active `patient_care_team` row for `(P, doctor_branch_assignment_id, status = 'active')`.
2. **Appointment Relationship:** Exists a non-cancelled `appointments` row linking `P` and `doctor_branch_assignment_id`.
3. **Explicit Patient Consent:** Exists an active `patient_consents` row for `P` where `status = 'active'`, `now() BETWEEN effective_from AND COALESCE(effective_to, 'infinity')`, and `granted_to_membership_id = current_membership_id` (or `granted_to_role` matches), covering the requested `scope`.

### Consent Lifecycle
- **Grant:** Patient creates `patient_consents` (`status = 'active'`, `purpose`, `scope`, `effective_from`, optional `effective_to`).
- **Revoke:** Patient sets `status = 'revoked'`, `revoked_at = now()`, `revoked_reason`. Access terminates immediately on the next query.
- **Expire:** Queries always check `effective_to IS NULL OR effective_to > now()`.

---

## 5. Row-Level Security (RLS) Architecture (Correction #15)

### Trusted Backend Session Context
FastAPI **never** trusts `organization_id` from request headers or body. On every authenticated request:
1. FastAPI verifies the Supabase JWT (`sub` -> `users.id`).
2. FastAPI queries `hospital_memberships` (and `platform_user_roles`) to confirm the user is an `active` member of the target organization (or a registered `patient_profiles` user).
3. Inside the SQLAlchemy transaction, FastAPI executes:
   ```sql
   SET LOCAL app.current_user_id = '<uuid>';
   SET LOCAL app.current_org_id = '<uuid>';
   SET LOCAL app.current_membership_id = '<uuid>';
   SET LOCAL app.is_platform_admin = 'false';
   ```

### RLS Policy Patterns

#### A. Organization-Isolated Tables (e.g., `hospital_branches`, `departments`, `iot_devices`)
```sql
ALTER TABLE hospital_branches ENABLE ROW LEVEL SECURITY;

CREATE POLICY org_isolation_branches ON hospital_branches
    USING (
        current_setting('app.is_platform_admin', true) = 'true'
        OR organization_id = NULLIF(current_setting('app.current_org_id', true), '')::uuid
    );
```

#### B. Care-Scoped Clinical Tables (e.g., `medical_records`, `prescriptions`, `lab_reports`, `predictions`)
```sql
ALTER TABLE medical_records ENABLE ROW LEVEL SECURITY;

CREATE POLICY clinical_record_access ON medical_records
    FOR SELECT
    USING (
        organization_id = NULLIF(current_setting('app.current_org_id', true), '')::uuid
        AND (
            -- 1. Patient viewing their own records
            EXISTS (
                SELECT 1 FROM hospital_patients hp
                WHERE hp.id = medical_records.hospital_patient_id
                  AND hp.patient_user_id = NULLIF(current_setting('app.current_user_id', true), '')::uuid
            )
            -- 2. Doctor on active care team or appointment
            OR EXISTS (
                SELECT 1 FROM doctor_branch_assignments dba
                WHERE dba.membership_id = NULLIF(current_setting('app.current_membership_id', true), '')::uuid
                  AND dba.organization_id = medical_records.organization_id
                  AND dba.status = 'active'
                  AND (
                      EXISTS (
                          SELECT 1 FROM patient_care_team pct
                          WHERE pct.hospital_patient_id = medical_records.hospital_patient_id
                            AND pct.doctor_branch_assignment_id = dba.id
                            AND pct.status = 'active'
                      )
                      OR EXISTS (
                          SELECT 1 FROM appointments a
                          WHERE a.hospital_patient_id = medical_records.hospital_patient_id
                            AND a.doctor_branch_assignment_id = dba.id
                            AND a.status NOT IN ('cancelled')
                      )
                  )
            )
            -- 3. Explicit active patient consent
            OR EXISTS (
                SELECT 1 FROM patient_consents pc
                WHERE pc.hospital_patient_id = medical_records.hospital_patient_id
                  AND pc.organization_id = medical_records.organization_id
                  AND pc.granted_to_membership_id = NULLIF(current_setting('app.current_membership_id', true), '')::uuid
                  AND pc.status = 'active'
                  AND pc.effective_from <= now()
                  AND (pc.effective_to IS NULL OR pc.effective_to > now())
            )
        )
    );
```

---

## 6. Sensitive Record Access Audit Requirements (Correction #7)

- Every `READ`, `CREATE`, `UPDATE`, `EXPORT`, `APPROVE`, `REJECT`, or `REVOKE` on sensitive clinical/consent tables (`medical_records`, `diagnoses`, `prescriptions`, `lab_reports`, `patient_consents`, `predictions`, `file_metadata`) inserts an immutable row into `audit_logs`.
- `audit_logs.access_reason` records *why* access was permitted (e.g., `active_care_team`, `patient_self_view`, `explicit_consent`).
- `audit_logs.metadata` stores **only sanitized metadata** (e.g., `{"changed_fields": ["status"], "http_status": 200}`)—never clinical notes, diagnoses text, or lab values.
