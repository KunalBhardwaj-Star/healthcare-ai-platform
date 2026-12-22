import uuid
from datetime import date, datetime, timezone

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class HospitalPatient(Base):
    __tablename__ = "hospital_patients"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("hospital_organizations.id", ondelete="RESTRICT"),
        nullable=False,
    )
    patient_user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("patient_profiles.user_id", ondelete="RESTRICT"),
        nullable=False,
    )
    primary_branch_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
    )
    hospital_mrn: Mapped[str] = mapped_column(String(60), nullable=False)
    registration_status: Mapped[str] = mapped_column(
        String(20),
        default="active",
        nullable=False,
    )
    registered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    registered_by_membership_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    __table_args__ = (
        ForeignKeyConstraint(
            ["primary_branch_id", "organization_id"],
            ["hospital_branches.id", "hospital_branches.organization_id"],
            ondelete="SET NULL",
            name="fk_hosp_patient_branch_org",
        ),
        ForeignKeyConstraint(
            ["registered_by_membership_id", "organization_id"],
            ["hospital_memberships.id", "hospital_memberships.organization_id"],
            ondelete="SET NULL",
            name="fk_hosp_patient_registrar_org",
        ),
        UniqueConstraint("id", "organization_id", name="uq_hosp_patient_id_org"),
        UniqueConstraint(
            "organization_id",
            "patient_user_id",
            name="uq_hosp_patient_org_user",
        ),
        UniqueConstraint(
            "organization_id",
            "hospital_mrn",
            name="uq_hosp_patient_org_mrn",
        ),
        CheckConstraint(
            "registration_status IN ('active', 'inactive', 'deceased', 'transferred')",
            name="ck_hosp_patient_status",
        ),
    )


class PatientContact(Base):
    __tablename__ = "patient_contacts"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    hospital_patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    contact_name: Mapped[str] = mapped_column(String(200), nullable=False)
    relationship: Mapped[str] = mapped_column(String(50), nullable=False)
    phone: Mapped[str] = mapped_column(String(30), nullable=False)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_emergency_contact: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )
    is_primary: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    __table_args__ = (
        ForeignKeyConstraint(
            ["hospital_patient_id", "organization_id"],
            ["hospital_patients.id", "hospital_patients.organization_id"],
            ondelete="CASCADE",
            name="fk_pt_contact_patient_org",
        ),
    )


class PatientAllergy(Base):
    __tablename__ = "patient_allergies"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    hospital_patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    allergen: Mapped[str] = mapped_column(String(200), nullable=False)
    allergen_type: Mapped[str] = mapped_column(
        String(40),
        default="medication",
        nullable=False,
    )
    reaction: Mapped[str | None] = mapped_column(Text, nullable=True)
    severity: Mapped[str] = mapped_column(
        String(20),
        default="moderate",
        nullable=False,
    )
    status: Mapped[str] = mapped_column(
        String(20),
        default="active",
        nullable=False,
    )
    recorded_by_membership_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
    )
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    __table_args__ = (
        ForeignKeyConstraint(
            ["hospital_patient_id", "organization_id"],
            ["hospital_patients.id", "hospital_patients.organization_id"],
            ondelete="CASCADE",
            name="fk_pt_allergy_patient_org",
        ),
        ForeignKeyConstraint(
            ["recorded_by_membership_id", "organization_id"],
            ["hospital_memberships.id", "hospital_memberships.organization_id"],
            ondelete="SET NULL",
            name="fk_pt_allergy_recorder_org",
        ),
        CheckConstraint(
            "allergen_type IN ('medication', 'food', 'environmental', 'biologic', 'other')",
            name="ck_pt_allergy_type",
        ),
        CheckConstraint(
            "severity IN ('mild', 'moderate', 'severe', 'life_threatening')",
            name="ck_pt_allergy_severity",
        ),
        CheckConstraint(
            "status IN ('active', 'resolved', 'entered_in_error')",
            name="ck_pt_allergy_status",
        ),
    )


class PatientCondition(Base):
    __tablename__ = "patient_conditions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    hospital_patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    condition_name: Mapped[str] = mapped_column(String(255), nullable=False)
    icd10_code: Mapped[str | None] = mapped_column(String(20), nullable=True)
    clinical_status: Mapped[str] = mapped_column(
        String(20),
        default="active",
        nullable=False,
    )
    onset_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    resolved_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    recorded_by_membership_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
    )
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    __table_args__ = (
        ForeignKeyConstraint(
            ["hospital_patient_id", "organization_id"],
            ["hospital_patients.id", "hospital_patients.organization_id"],
            ondelete="CASCADE",
            name="fk_pt_cond_patient_org",
        ),
        ForeignKeyConstraint(
            ["recorded_by_membership_id", "organization_id"],
            ["hospital_memberships.id", "hospital_memberships.organization_id"],
            ondelete="SET NULL",
            name="fk_pt_cond_recorder_org",
        ),
        CheckConstraint(
            "clinical_status IN ('active', 'recurrence', 'relapse', 'inactive', 'remission', 'resolved')",
            name="ck_pt_cond_status",
        ),
        CheckConstraint(
            "resolved_date IS NULL OR onset_date IS NULL OR resolved_date >= onset_date",
            name="ck_pt_cond_dates",
        ),
    )


class PatientConsent(Base):
    __tablename__ = "patient_consents"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    hospital_patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    granted_to_membership_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
    )
    granted_to_role: Mapped[str | None] = mapped_column(String(50), nullable=True)
    purpose: Mapped[str] = mapped_column(String(40), nullable=False)
    scope: Mapped[str] = mapped_column(String(40), nullable=False)
    status: Mapped[str] = mapped_column(
        String(20),
        default="active",
        nullable=False,
    )
    effective_from: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    effective_to: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    revoked_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    granted_by_user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    __table_args__ = (
        ForeignKeyConstraint(
            ["hospital_patient_id", "organization_id"],
            ["hospital_patients.id", "hospital_patients.organization_id"],
            ondelete="CASCADE",
            name="fk_pt_consent_patient_org",
        ),
        ForeignKeyConstraint(
            ["granted_to_membership_id", "organization_id"],
            ["hospital_memberships.id", "hospital_memberships.organization_id"],
            ondelete="SET NULL",
            name="fk_pt_consent_grantee_org",
        ),
        CheckConstraint(
            "purpose IN ('treatment', 'ai_analysis', 'iot_monitoring', 'research', 'data_sharing')",
            name="ck_pt_consent_purpose",
        ),
        CheckConstraint(
            "scope IN ('full_record', 'appointments_only', 'clinical_summary', 'iot_data', 'lab_reports')",
            name="ck_pt_consent_scope",
        ),
        CheckConstraint(
            "status IN ('active', 'revoked', 'expired')",
            name="ck_pt_consent_status",
        ),
        CheckConstraint(
            "effective_to IS NULL OR effective_to > effective_from",
            name="ck_pt_consent_dates",
        ),
        Index(
            "idx_consents_active_lookup",
            "organization_id",
            "hospital_patient_id",
            "granted_to_membership_id",
            postgresql_where=text("status = 'active'"),
        ),
    )


class PatientCareTeam(Base):
    __tablename__ = "patient_care_team"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    branch_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    hospital_patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    doctor_branch_assignment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    care_role: Mapped[str] = mapped_column(String(40), nullable=False)
    status: Mapped[str] = mapped_column(
        String(20),
        default="active",
        nullable=False,
    )
    assigned_from: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    assigned_to: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    assigned_by_membership_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
    )
    source_appointment_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    __table_args__ = (
        ForeignKeyConstraint(
            ["hospital_patient_id", "organization_id"],
            ["hospital_patients.id", "hospital_patients.organization_id"],
            ondelete="CASCADE",
            name="fk_care_team_patient_org",
        ),
        ForeignKeyConstraint(
            ["doctor_branch_assignment_id", "organization_id", "branch_id"],
            [
                "doctor_branch_assignments.id",
                "doctor_branch_assignments.organization_id",
                "doctor_branch_assignments.branch_id",
            ],
            ondelete="CASCADE",
            name="fk_care_team_doc_branch_org",
        ),
        ForeignKeyConstraint(
            ["assigned_by_membership_id", "organization_id"],
            ["hospital_memberships.id", "hospital_memberships.organization_id"],
            ondelete="SET NULL",
            name="fk_care_team_assigner_org",
        ),
        ForeignKeyConstraint(
            ["source_appointment_id", "organization_id"],
            ["appointments.id", "appointments.organization_id"],
            ondelete="SET NULL",
            name="fk_care_team_appt_org",
            use_alter=True,
        ),
        CheckConstraint(
            "care_role IN ('primary_physician', 'consulting_specialist', 'attending_doctor', 'iot_reviewer')",
            name="ck_care_team_role",
        ),
        CheckConstraint(
            "status IN ('active', 'ended')",
            name="ck_care_team_status",
        ),
        Index(
            "uq_care_team_active",
            "hospital_patient_id",
            "doctor_branch_assignment_id",
            "care_role",
            unique=True,
            postgresql_where=text("status = 'active'"),
        ),
        Index(
            "idx_care_team_patient_active",
            "hospital_patient_id",
            "doctor_branch_assignment_id",
            postgresql_where=text("status = 'active'"),
        ),
    )
