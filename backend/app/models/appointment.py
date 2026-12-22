import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class AppointmentRequest(Base):
    __tablename__ = "appointment_requests"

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
    preferred_doctor_membership_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
    )
    department_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
    )
    requested_date: Mapped[date] = mapped_column(Date, nullable=False)
    preferred_time_slot: Mapped[str | None] = mapped_column(String(40), nullable=True)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    urgency: Mapped[str] = mapped_column(
        String(20),
        default="routine",
        nullable=False,
    )
    status: Mapped[str] = mapped_column(
        String(20),
        default="pending",
        nullable=False,
    )
    reviewed_by_membership_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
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
            ["branch_id", "organization_id"],
            ["hospital_branches.id", "hospital_branches.organization_id"],
            ondelete="RESTRICT",
            name="fk_appt_req_branch_org",
        ),
        ForeignKeyConstraint(
            ["hospital_patient_id", "organization_id"],
            ["hospital_patients.id", "hospital_patients.organization_id"],
            ondelete="CASCADE",
            name="fk_appt_req_patient_org",
        ),
        ForeignKeyConstraint(
            ["preferred_doctor_membership_id", "organization_id"],
            ["hospital_memberships.id", "hospital_memberships.organization_id"],
            ondelete="SET NULL",
            name="fk_appt_req_doc_org",
        ),
        ForeignKeyConstraint(
            ["department_id", "branch_id", "organization_id"],
            ["departments.id", "departments.branch_id", "departments.organization_id"],
            ondelete="SET NULL",
            name="fk_appt_req_dept_branch_org",
        ),
        ForeignKeyConstraint(
            ["reviewed_by_membership_id", "organization_id"],
            ["hospital_memberships.id", "hospital_memberships.organization_id"],
            ondelete="SET NULL",
            name="fk_appt_req_reviewer_org",
        ),
        UniqueConstraint("id", "organization_id", name="uq_appt_req_id_org"),
        CheckConstraint(
            "urgency IN ('routine', 'urgent', 'emergency')",
            name="ck_appt_req_urgency",
        ),
        CheckConstraint(
            "status IN ('pending', 'approved', 'rejected', 'cancelled', 'converted')",
            name="ck_appt_req_status",
        ),
    )


class Appointment(Base):
    __tablename__ = "appointments"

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
    department_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
    )
    hospital_patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    doctor_branch_assignment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    appointment_request_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
    )
    scheduled_start: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    scheduled_end: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    appointment_type: Mapped[str] = mapped_column(
        String(30),
        default="in_person",
        nullable=False,
    )
    status: Mapped[str] = mapped_column(
        String(20),
        default="scheduled",
        nullable=False,
    )
    chief_complaint: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(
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
            ["branch_id", "organization_id"],
            ["hospital_branches.id", "hospital_branches.organization_id"],
            ondelete="RESTRICT",
            name="fk_appt_branch_org",
        ),
        ForeignKeyConstraint(
            ["department_id", "branch_id", "organization_id"],
            ["departments.id", "departments.branch_id", "departments.organization_id"],
            ondelete="SET NULL",
            name="fk_appt_dept_branch_org",
        ),
        ForeignKeyConstraint(
            ["hospital_patient_id", "organization_id"],
            ["hospital_patients.id", "hospital_patients.organization_id"],
            ondelete="RESTRICT",
            name="fk_appt_patient_org",
        ),
        ForeignKeyConstraint(
            ["doctor_branch_assignment_id", "organization_id", "branch_id"],
            [
                "doctor_branch_assignments.id",
                "doctor_branch_assignments.organization_id",
                "doctor_branch_assignments.branch_id",
            ],
            ondelete="RESTRICT",
            name="fk_appt_doc_branch_org",
        ),
        ForeignKeyConstraint(
            ["appointment_request_id", "organization_id"],
            ["appointment_requests.id", "appointment_requests.organization_id"],
            ondelete="SET NULL",
            name="fk_appt_req_org",
        ),
        UniqueConstraint("id", "organization_id", name="uq_appt_id_org"),
        CheckConstraint("scheduled_end > scheduled_start", name="ck_appt_times"),
        CheckConstraint(
            "appointment_type IN ('in_person', 'telehealth', 'follow_up', 'emergency')",
            name="ck_appt_type",
        ),
        CheckConstraint(
            "status IN ('scheduled', 'confirmed', 'checked_in', 'in_progress', 'completed', 'cancelled', 'no_show')",
            name="ck_appt_status",
        ),
        Index(
            "idx_appointments_org_branch_start",
            "organization_id",
            "branch_id",
            "scheduled_start",
        ),
        Index(
            "idx_appointments_doctor_start",
            "doctor_branch_assignment_id",
            "scheduled_start",
        ),
        Index(
            "idx_appointments_patient_start",
            "hospital_patient_id",
            text("scheduled_start DESC"),
        ),
    )


class AppointmentStatusHistory(Base):
    __tablename__ = "appointment_status_history"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    appointment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    from_status: Mapped[str | None] = mapped_column(String(20), nullable=True)
    to_status: Mapped[str] = mapped_column(String(20), nullable=False)
    changed_by_user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    change_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    changed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    __table_args__ = (
        ForeignKeyConstraint(
            ["appointment_id", "organization_id"],
            ["appointments.id", "appointments.organization_id"],
            ondelete="CASCADE",
            name="fk_appt_hist_appt_org",
        ),
    )


class MedicalRecord(Base):
    __tablename__ = "medical_records"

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
    appointment_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
    )
    author_membership_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    record_type: Mapped[str] = mapped_column(String(40), nullable=False)
    record_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    previous_version_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("medical_records.id", ondelete="SET NULL"),
        nullable=True,
    )
    is_current: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    chief_complaint: Mapped[str | None] = mapped_column(Text, nullable=True)
    clinical_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    vitals: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    superseded_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    superseded_by_membership_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    __table_args__ = (
        ForeignKeyConstraint(
            ["branch_id", "organization_id"],
            ["hospital_branches.id", "hospital_branches.organization_id"],
            ondelete="RESTRICT",
            name="fk_med_rec_branch_org",
        ),
        ForeignKeyConstraint(
            ["hospital_patient_id", "organization_id"],
            ["hospital_patients.id", "hospital_patients.organization_id"],
            ondelete="RESTRICT",
            name="fk_med_rec_patient_org",
        ),
        ForeignKeyConstraint(
            ["appointment_id", "organization_id"],
            ["appointments.id", "appointments.organization_id"],
            ondelete="SET NULL",
            name="fk_med_rec_appt_org",
        ),
        ForeignKeyConstraint(
            ["author_membership_id", "organization_id"],
            ["hospital_memberships.id", "hospital_memberships.organization_id"],
            ondelete="RESTRICT",
            name="fk_med_rec_author_org",
        ),
        ForeignKeyConstraint(
            ["superseded_by_membership_id", "organization_id"],
            ["hospital_memberships.id", "hospital_memberships.organization_id"],
            ondelete="SET NULL",
            name="fk_med_rec_superseder_org",
        ),
        UniqueConstraint("id", "organization_id", name="uq_med_rec_id_org"),
        CheckConstraint(
            "record_type IN ('consultation_note', 'progress_note', 'discharge_summary', 'vitals_entry', 'clinical_assessment')",
            name="ck_med_rec_type",
        ),
        CheckConstraint("record_version >= 1", name="ck_med_rec_version"),
        Index(
            "idx_medical_records_patient_current",
            "organization_id",
            "hospital_patient_id",
            text("recorded_at DESC"),
            postgresql_where=text("is_current = TRUE"),
        ),
    )


class Diagnosis(Base):
    __tablename__ = "diagnoses"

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
    medical_record_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    diagnosed_by_membership_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    icd10_code: Mapped[str | None] = mapped_column(String(20), nullable=True)
    diagnosis_name: Mapped[str] = mapped_column(String(255), nullable=False)
    diagnosis_type: Mapped[str] = mapped_column(
        String(20),
        default="primary",
        nullable=False,
    )
    certainty: Mapped[str] = mapped_column(
        String(20),
        default="confirmed",
        nullable=False,
    )
    clinical_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    ai_prediction_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
    )
    diagnosed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    __table_args__ = (
        ForeignKeyConstraint(
            ["hospital_patient_id", "organization_id"],
            ["hospital_patients.id", "hospital_patients.organization_id"],
            ondelete="RESTRICT",
            name="fk_diag_patient_org",
        ),
        ForeignKeyConstraint(
            ["medical_record_id", "organization_id"],
            ["medical_records.id", "medical_records.organization_id"],
            ondelete="CASCADE",
            name="fk_diag_med_rec_org",
        ),
        ForeignKeyConstraint(
            ["diagnosed_by_membership_id", "organization_id"],
            ["hospital_memberships.id", "hospital_memberships.organization_id"],
            ondelete="RESTRICT",
            name="fk_diag_author_org",
        ),
        ForeignKeyConstraint(
            ["ai_prediction_id", "organization_id"],
            ["predictions.id", "predictions.organization_id"],
            ondelete="SET NULL",
            name="fk_diag_prediction_org",
        ),
        CheckConstraint(
            "diagnosis_type IN ('primary', 'secondary', 'differential', 'provisional')",
            name="ck_diag_type",
        ),
        CheckConstraint(
            "certainty IN ('confirmed', 'working', 'ruled_out')",
            name="ck_diag_certainty",
        ),
    )


class Prescription(Base):
    __tablename__ = "prescriptions"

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
    medical_record_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
    )
    prescribed_by_membership_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    prescription_number: Mapped[str] = mapped_column(String(60), nullable=False)
    status: Mapped[str] = mapped_column(
        String(20),
        default="active",
        nullable=False,
    )
    valid_until: Mapped[date | None] = mapped_column(Date, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    prescribed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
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
            ["branch_id", "organization_id"],
            ["hospital_branches.id", "hospital_branches.organization_id"],
            ondelete="RESTRICT",
            name="fk_rx_branch_org",
        ),
        ForeignKeyConstraint(
            ["hospital_patient_id", "organization_id"],
            ["hospital_patients.id", "hospital_patients.organization_id"],
            ondelete="RESTRICT",
            name="fk_rx_patient_org",
        ),
        ForeignKeyConstraint(
            ["medical_record_id", "organization_id"],
            ["medical_records.id", "medical_records.organization_id"],
            ondelete="SET NULL",
            name="fk_rx_med_rec_org",
        ),
        ForeignKeyConstraint(
            ["prescribed_by_membership_id", "organization_id"],
            ["hospital_memberships.id", "hospital_memberships.organization_id"],
            ondelete="RESTRICT",
            name="fk_rx_prescriber_org",
        ),
        UniqueConstraint("id", "organization_id", name="uq_rx_id_org"),
        UniqueConstraint(
            "organization_id",
            "prescription_number",
            name="uq_rx_org_number",
        ),
        CheckConstraint(
            "status IN ('draft', 'active', 'dispensed', 'completed', 'cancelled')",
            name="ck_rx_status",
        ),
        Index(
            "idx_prescriptions_patient",
            "organization_id",
            "hospital_patient_id",
            text("prescribed_at DESC"),
        ),
    )


class PrescriptionItem(Base):
    __tablename__ = "prescription_items"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    prescription_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    medication_name: Mapped[str] = mapped_column(String(200), nullable=False)
    generic_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    dosage: Mapped[str] = mapped_column(String(80), nullable=False)
    frequency: Mapped[str] = mapped_column(String(100), nullable=False)
    route: Mapped[str | None] = mapped_column(String(50), nullable=True)
    duration_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    quantity: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    instructions: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    __table_args__ = (
        ForeignKeyConstraint(
            ["prescription_id", "organization_id"],
            ["prescriptions.id", "prescriptions.organization_id"],
            ondelete="CASCADE",
            name="fk_rx_item_rx_org",
        ),
        CheckConstraint(
            "duration_days IS NULL OR duration_days > 0",
            name="ck_rx_item_duration",
        ),
        CheckConstraint(
            "quantity IS NULL OR quantity > 0",
            name="ck_rx_item_quantity",
        ),
    )


class LabOrder(Base):
    __tablename__ = "lab_orders"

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
    medical_record_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
    )
    ordered_by_membership_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    order_number: Mapped[str] = mapped_column(String(60), nullable=False)
    test_name: Mapped[str] = mapped_column(String(200), nullable=False)
    test_code: Mapped[str | None] = mapped_column(String(50), nullable=True)
    priority: Mapped[str] = mapped_column(
        String(20),
        default="routine",
        nullable=False,
    )
    status: Mapped[str] = mapped_column(
        String(20),
        default="ordered",
        nullable=False,
    )
    clinical_indication: Mapped[str | None] = mapped_column(Text, nullable=True)
    ordered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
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
            ["branch_id", "organization_id"],
            ["hospital_branches.id", "hospital_branches.organization_id"],
            ondelete="RESTRICT",
            name="fk_lab_order_branch_org",
        ),
        ForeignKeyConstraint(
            ["hospital_patient_id", "organization_id"],
            ["hospital_patients.id", "hospital_patients.organization_id"],
            ondelete="RESTRICT",
            name="fk_lab_order_patient_org",
        ),
        ForeignKeyConstraint(
            ["medical_record_id", "organization_id"],
            ["medical_records.id", "medical_records.organization_id"],
            ondelete="SET NULL",
            name="fk_lab_order_med_rec_org",
        ),
        ForeignKeyConstraint(
            ["ordered_by_membership_id", "organization_id"],
            ["hospital_memberships.id", "hospital_memberships.organization_id"],
            ondelete="RESTRICT",
            name="fk_lab_order_author_org",
        ),
        UniqueConstraint("id", "organization_id", name="uq_lab_order_id_org"),
        UniqueConstraint(
            "organization_id",
            "order_number",
            name="uq_lab_order_org_number",
        ),
        CheckConstraint(
            "priority IN ('routine', 'urgent', 'stat')",
            name="ck_lab_order_priority",
        ),
        CheckConstraint(
            "status IN ('ordered', 'sample_collected', 'in_progress', 'completed', 'cancelled')",
            name="ck_lab_order_status",
        ),
        Index(
            "idx_lab_orders_patient_status",
            "organization_id",
            "hospital_patient_id",
            "status",
        ),
    )


class LabReport(Base):
    __tablename__ = "lab_reports"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    lab_order_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    hospital_patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    uploaded_by_membership_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    verified_by_membership_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
    )
    report_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    previous_version_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("lab_reports.id", ondelete="SET NULL"),
        nullable=True,
    )
    is_current: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    result_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    structured_results: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    abnormal_flag: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    file_metadata_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("file_metadata.id", ondelete="SET NULL"),
        nullable=True,
    )
    reported_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    __table_args__ = (
        ForeignKeyConstraint(
            ["lab_order_id", "organization_id"],
            ["lab_orders.id", "lab_orders.organization_id"],
            ondelete="CASCADE",
            name="fk_lab_rep_order_org",
        ),
        ForeignKeyConstraint(
            ["hospital_patient_id", "organization_id"],
            ["hospital_patients.id", "hospital_patients.organization_id"],
            ondelete="RESTRICT",
            name="fk_lab_rep_patient_org",
        ),
        ForeignKeyConstraint(
            ["uploaded_by_membership_id", "organization_id"],
            ["hospital_memberships.id", "hospital_memberships.organization_id"],
            ondelete="RESTRICT",
            name="fk_lab_rep_uploader_org",
        ),
        ForeignKeyConstraint(
            ["verified_by_membership_id", "organization_id"],
            ["hospital_memberships.id", "hospital_memberships.organization_id"],
            ondelete="SET NULL",
            name="fk_lab_rep_verifier_org",
        ),
        CheckConstraint("report_version >= 1", name="ck_lab_rep_version"),
    )
