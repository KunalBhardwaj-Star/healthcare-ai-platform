import uuid
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class AIModel(Base):
    __tablename__ = "ai_models"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    model_code: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    clinical_domain: Mapped[str] = mapped_column(String(80), nullable=False)
    task_type: Mapped[str] = mapped_column(String(40), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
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
        CheckConstraint(
            "task_type IN ('risk_scoring', 'anomaly_detection', 'triage', 'readmission_prediction')",
            name="ck_ai_model_task_type",
        ),
    )


class ModelVersion(Base):
    __tablename__ = "model_versions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    ai_model_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("ai_models.id", ondelete="RESTRICT"),
        nullable=False,
    )
    version_tag: Mapped[str] = mapped_column(String(50), nullable=False)
    framework: Mapped[str] = mapped_column(
        String(30),
        default="pytorch",
        nullable=False,
    )
    artifact_uri: Mapped[str] = mapped_column(Text, nullable=False)
    training_dataset_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    metrics: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    status: Mapped[str] = mapped_column(
        String(20),
        default="staging",
        nullable=False,
    )
    approved_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    deployed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    __table_args__ = (
        UniqueConstraint("ai_model_id", "version_tag", name="uq_model_version_tag"),
        CheckConstraint(
            "framework IN ('pytorch', 'onnx', 'scikit_learn', 'other')",
            name="ck_model_ver_framework",
        ),
        CheckConstraint(
            "status IN ('staging', 'validated', 'production', 'deprecated', 'retired')",
            name="ck_model_ver_status",
        ),
    )


class Prediction(Base):
    __tablename__ = "predictions"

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
    model_version_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("model_versions.id", ondelete="RESTRICT"),
        nullable=False,
    )
    medical_record_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
    )
    iot_summary_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("iot_measurement_summaries.id", ondelete="SET NULL"),
        nullable=True,
    )
    prediction_type: Mapped[str] = mapped_column(String(60), nullable=False)
    result_payload: Mapped[dict] = mapped_column(JSONB, nullable=False)
    risk_level: Mapped[str] = mapped_column(String(20), nullable=False)
    confidence_score: Mapped[Decimal] = mapped_column(
        Numeric(5, 4),
        nullable=False,
    )
    input_provenance: Mapped[dict] = mapped_column(JSONB, nullable=False)
    disclaimer_flag: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )
    generated_at: Mapped[datetime] = mapped_column(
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
            name="fk_pred_patient_org",
        ),
        ForeignKeyConstraint(
            ["medical_record_id", "organization_id"],
            ["medical_records.id", "medical_records.organization_id"],
            ondelete="SET NULL",
            name="fk_pred_med_rec_org",
        ),
        UniqueConstraint("id", "organization_id", name="uq_prediction_id_org"),
        CheckConstraint(
            "risk_level IN ('low', 'moderate', 'high', 'critical')",
            name="ck_pred_risk_level",
        ),
        CheckConstraint(
            "confidence_score >= 0 AND confidence_score <= 1",
            name="ck_pred_confidence",
        ),
        CheckConstraint("disclaimer_flag = TRUE", name="ck_pred_disclaimer"),
        Index(
            "idx_predictions_patient_time",
            "organization_id",
            "hospital_patient_id",
            text("generated_at DESC"),
        ),
    )


class PredictionFeedback(Base):
    __tablename__ = "prediction_feedback"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    prediction_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    reviewer_membership_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    review_status: Mapped[str] = mapped_column(String(30), nullable=False)
    clinical_comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_at: Mapped[datetime] = mapped_column(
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
            ["prediction_id", "organization_id"],
            ["predictions.id", "predictions.organization_id"],
            ondelete="CASCADE",
            name="fk_pred_fb_pred_org",
        ),
        ForeignKeyConstraint(
            ["reviewer_membership_id", "organization_id"],
            ["hospital_memberships.id", "hospital_memberships.organization_id"],
            ondelete="RESTRICT",
            name="fk_pred_fb_reviewer_org",
        ),
        CheckConstraint(
            "review_status IN ('acknowledged', 'clinically_useful', 'false_positive', 'false_negative', 'disagreed')",
            name="ck_pred_fb_status",
        ),
    )
