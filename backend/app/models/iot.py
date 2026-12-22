import uuid
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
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
from sqlalchemy.dialects.postgresql import ExcludeConstraint, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class IoTDevice(Base):
    __tablename__ = "iot_devices"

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
    branch_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
    )
    device_identifier: Mapped[str] = mapped_column(String(120), nullable=False)
    device_type: Mapped[str] = mapped_column(String(40), nullable=False)
    manufacturer: Mapped[str | None] = mapped_column(String(120), nullable=True)
    model_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    firmware_version: Mapped[str | None] = mapped_column(String(60), nullable=True)
    status: Mapped[str] = mapped_column(
        String(20),
        default="active",
        nullable=False,
    )
    last_seen_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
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
            ["branch_id", "organization_id"],
            ["hospital_branches.id", "hospital_branches.organization_id"],
            ondelete="SET NULL",
            name="fk_iot_dev_branch_org",
        ),
        ForeignKeyConstraint(
            ["registered_by_membership_id", "organization_id"],
            ["hospital_memberships.id", "hospital_memberships.organization_id"],
            ondelete="SET NULL",
            name="fk_iot_dev_registrar_org",
        ),
        UniqueConstraint("id", "organization_id", name="uq_iot_device_id_org"),
        UniqueConstraint(
            "organization_id",
            "device_identifier",
            name="uq_iot_device_org_ident",
        ),
        CheckConstraint(
            "device_type IN ('pulse_oximeter', 'ecg_monitor', 'bp_monitor', 'glucometer', 'thermometer', 'wearable_multi', 'other')",
            name="ck_iot_dev_type",
        ),
        CheckConstraint(
            "status IN ('active', 'inactive', 'maintenance', 'retired')",
            name="ck_iot_dev_status",
        ),
    )


class DevicePatientAssignment(Base):
    __tablename__ = "device_patient_assignments"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    iot_device_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    hospital_patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    assigned_by_membership_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
    )
    assigned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    unassigned_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    assignment_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    __table_args__ = (
        ForeignKeyConstraint(
            ["iot_device_id", "organization_id"],
            ["iot_devices.id", "iot_devices.organization_id"],
            ondelete="RESTRICT",
            name="fk_dev_assign_device_org",
        ),
        ForeignKeyConstraint(
            ["hospital_patient_id", "organization_id"],
            ["hospital_patients.id", "hospital_patients.organization_id"],
            ondelete="RESTRICT",
            name="fk_dev_assign_patient_org",
        ),
        ForeignKeyConstraint(
            ["assigned_by_membership_id", "organization_id"],
            ["hospital_memberships.id", "hospital_memberships.organization_id"],
            ondelete="SET NULL",
            name="fk_dev_assign_assigner_org",
        ),
        CheckConstraint(
            "unassigned_at IS NULL OR unassigned_at > assigned_at",
            name="ck_dev_assign_times",
        ),
        CheckConstraint(
            "(is_active = TRUE AND unassigned_at IS NULL) OR (is_active = FALSE AND unassigned_at IS NOT NULL)",
            name="ck_dev_assign_active_state",
        ),
        Index(
            "uq_device_single_active",
            "iot_device_id",
            unique=True,
            postgresql_where=text("is_active = TRUE"),
        ),
        ExcludeConstraint(
            (text("iot_device_id"), "="),
            (text("tstzrange(assigned_at, COALESCE(unassigned_at, 'infinity'))"), "&&"),
            name="excl_device_assignment_overlap",
            using="gist",
        ),
    )


class IoTReading(Base):
    __tablename__ = "iot_readings"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    iot_device_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    hospital_patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    device_event_id: Mapped[str] = mapped_column(String(128), nullable=False)
    sequence_number: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    metric_type: Mapped[str] = mapped_column(String(40), nullable=False)
    metric_value: Mapped[Decimal] = mapped_column(Numeric(12, 4), nullable=False)
    unit: Mapped[str] = mapped_column(String(20), nullable=False)
    quality_score: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 2),
        nullable=True,
    )
    raw_payload: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    ingested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    __table_args__ = (
        ForeignKeyConstraint(
            ["iot_device_id", "organization_id"],
            ["iot_devices.id", "iot_devices.organization_id"],
            ondelete="RESTRICT",
            name="fk_iot_read_device_org",
        ),
        ForeignKeyConstraint(
            ["hospital_patient_id", "organization_id"],
            ["hospital_patients.id", "hospital_patients.organization_id"],
            ondelete="RESTRICT",
            name="fk_iot_read_patient_org",
        ),
        UniqueConstraint(
            "organization_id",
            "iot_device_id",
            "device_event_id",
            name="uq_iot_reading_idempotent",
        ),
        CheckConstraint(
            "quality_score IS NULL OR (quality_score >= 0 AND quality_score <= 100)",
            name="ck_iot_read_quality",
        ),
        Index(
            "idx_iot_readings_patient_metric_time",
            "organization_id",
            "hospital_patient_id",
            "metric_type",
            text("recorded_at DESC"),
        ),
        Index(
            "idx_iot_readings_device_time",
            "iot_device_id",
            text("recorded_at DESC"),
        ),
    )


class IoTMeasurementSummary(Base):
    __tablename__ = "iot_measurement_summaries"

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
    iot_device_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
    )
    metric_type: Mapped[str] = mapped_column(String(40), nullable=False)
    window_type: Mapped[str] = mapped_column(String(20), nullable=False)
    window_start: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    window_end: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    sample_count: Mapped[int] = mapped_column(Integer, nullable=False)
    min_value: Mapped[Decimal | None] = mapped_column(Numeric(12, 4), nullable=True)
    max_value: Mapped[Decimal | None] = mapped_column(Numeric(12, 4), nullable=True)
    avg_value: Mapped[Decimal | None] = mapped_column(Numeric(12, 4), nullable=True)
    std_dev: Mapped[Decimal | None] = mapped_column(Numeric(12, 4), nullable=True)
    anomaly_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    computed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    __table_args__ = (
        ForeignKeyConstraint(
            ["hospital_patient_id", "organization_id"],
            ["hospital_patients.id", "hospital_patients.organization_id"],
            ondelete="CASCADE",
            name="fk_iot_sum_patient_org",
        ),
        ForeignKeyConstraint(
            ["iot_device_id", "organization_id"],
            ["iot_devices.id", "iot_devices.organization_id"],
            ondelete="SET NULL",
            name="fk_iot_sum_device_org",
        ),
        UniqueConstraint(
            "organization_id",
            "hospital_patient_id",
            "metric_type",
            "window_type",
            "window_start",
            name="uq_iot_summary_window",
        ),
        CheckConstraint(
            "window_type IN ('hourly', 'daily', 'weekly')",
            name="ck_iot_sum_window_type",
        ),
        CheckConstraint("window_end > window_start", name="ck_iot_sum_window_times"),
        CheckConstraint("sample_count >= 0", name="ck_iot_sum_sample_count"),
        CheckConstraint("anomaly_count >= 0", name="ck_iot_sum_anomaly_count"),
        Index(
            "idx_iot_summaries_patient_window",
            "organization_id",
            "hospital_patient_id",
            "metric_type",
            text("window_start DESC"),
        ),
    )
