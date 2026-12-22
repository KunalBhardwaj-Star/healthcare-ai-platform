import uuid
from datetime import date, datetime, time, timezone
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Numeric,
    SmallInteger,
    String,
    Text,
    Time,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class HospitalMembership(Base):
    __tablename__ = "hospital_memberships"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("hospital_organizations.id", ondelete="RESTRICT"),
        nullable=False,
    )
    membership_type: Mapped[str] = mapped_column(String(30), nullable=False)
    status: Mapped[str] = mapped_column(
        String(20),
        default="pending",
        nullable=False,
    )
    employee_code: Mapped[str | None] = mapped_column(String(60), nullable=True)
    joined_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    ended_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    invited_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    approved_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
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
        UniqueConstraint("user_id", "organization_id", name="uq_membership_user_org"),
        UniqueConstraint("id", "organization_id", name="uq_membership_id_org"),
        CheckConstraint(
            "membership_type IN ('doctor', 'staff', 'admin', 'manager', 'other')",
            name="ck_membership_type",
        ),
        CheckConstraint(
            "status IN ('pending', 'active', 'suspended', 'revoked')",
            name="ck_membership_status",
        ),
        Index("idx_memberships_org_status", "organization_id", "status"),
        Index(
            "idx_memberships_user_active",
            "user_id",
            postgresql_where=text("status = 'active'"),
        ),
    )


class MembershipRole(Base):
    __tablename__ = "membership_roles"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    membership_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    role_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("roles.id", ondelete="RESTRICT"),
        nullable=False,
    )
    assigned_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    assigned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    __table_args__ = (
        ForeignKeyConstraint(
            ["membership_id", "organization_id"],
            ["hospital_memberships.id", "hospital_memberships.organization_id"],
            ondelete="CASCADE",
            name="fk_mem_role_membership_org",
        ),
        Index(
            "uq_membership_active_role",
            "membership_id",
            "role_id",
            unique=True,
            postgresql_where=text("is_active = TRUE"),
        ),
        Index(
            "idx_membership_roles_lookup",
            "membership_id",
            postgresql_where=text("is_active = TRUE"),
        ),
    )


class DoctorHospitalRequest(Base):
    __tablename__ = "doctor_hospital_requests"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    doctor_user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("doctor_profiles.user_id", ondelete="CASCADE"),
        nullable=False,
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("hospital_organizations.id", ondelete="CASCADE"),
        nullable=False,
    )
    requested_branch_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
    )
    requested_department_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
    )
    request_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(
        String(20),
        default="pending",
        nullable=False,
    )
    reviewed_by_membership_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
    )
    review_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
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
            ["requested_branch_id", "organization_id"],
            ["hospital_branches.id", "hospital_branches.organization_id"],
            ondelete="SET NULL",
            name="fk_doc_req_branch_org",
        ),
        ForeignKeyConstraint(
            ["requested_department_id", "requested_branch_id", "organization_id"],
            ["departments.id", "departments.branch_id", "departments.organization_id"],
            ondelete="SET NULL",
            name="fk_doc_req_dept_branch_org",
        ),
        ForeignKeyConstraint(
            ["reviewed_by_membership_id", "organization_id"],
            ["hospital_memberships.id", "hospital_memberships.organization_id"],
            ondelete="SET NULL",
            name="fk_doc_req_reviewer_org",
        ),
        CheckConstraint(
            "status IN ('pending', 'approved', 'rejected', 'withdrawn')",
            name="ck_doc_req_status",
        ),
        Index(
            "uq_doc_req_pending",
            "doctor_user_id",
            "organization_id",
            unique=True,
            postgresql_where=text("status = 'pending'"),
        ),
    )


class DoctorBranchAssignment(Base):
    __tablename__ = "doctor_branch_assignments"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    membership_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    branch_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    is_primary_branch: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
    )
    consultation_fee: Mapped[Decimal | None] = mapped_column(
        Numeric(10, 2),
        nullable=True,
    )
    status: Mapped[str] = mapped_column(
        String(20),
        default="active",
        nullable=False,
    )
    assigned_from: Mapped[date] = mapped_column(
        Date,
        default=date.today,
        nullable=False,
    )
    assigned_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    assigned_by_membership_id: Mapped[uuid.UUID | None] = mapped_column(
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
            ["membership_id", "organization_id"],
            ["hospital_memberships.id", "hospital_memberships.organization_id"],
            ondelete="CASCADE",
            name="fk_doc_branch_membership_org",
        ),
        ForeignKeyConstraint(
            ["branch_id", "organization_id"],
            ["hospital_branches.id", "hospital_branches.organization_id"],
            ondelete="RESTRICT",
            name="fk_doc_branch_org",
        ),
        ForeignKeyConstraint(
            ["assigned_by_membership_id", "organization_id"],
            ["hospital_memberships.id", "hospital_memberships.organization_id"],
            ondelete="SET NULL",
            name="fk_doc_branch_assigner_org",
        ),
        UniqueConstraint(
            "id",
            "organization_id",
            "branch_id",
            name="uq_doc_branch_id_org_branch",
        ),
        UniqueConstraint("id", "organization_id", name="uq_doc_branch_id_org"),
        UniqueConstraint("membership_id", "branch_id", name="uq_doc_branch_unique"),
        CheckConstraint(
            "consultation_fee IS NULL OR consultation_fee >= 0",
            name="ck_doc_consultation_fee",
        ),
        CheckConstraint(
            "status IN ('active', 'inactive', 'suspended')",
            name="ck_doc_branch_status",
        ),
        CheckConstraint(
            "assigned_to IS NULL OR assigned_to >= assigned_from",
            name="ck_doc_branch_dates",
        ),
    )


class DoctorDepartment(Base):
    __tablename__ = "doctor_departments"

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
    doctor_branch_assignment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    department_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    is_primary_department: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    assigned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    removed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    __table_args__ = (
        ForeignKeyConstraint(
            ["doctor_branch_assignment_id", "organization_id", "branch_id"],
            [
                "doctor_branch_assignments.id",
                "doctor_branch_assignments.organization_id",
                "doctor_branch_assignments.branch_id",
            ],
            ondelete="CASCADE",
            name="fk_doc_dept_assignment_org_branch",
        ),
        ForeignKeyConstraint(
            ["department_id", "branch_id", "organization_id"],
            ["departments.id", "departments.branch_id", "departments.organization_id"],
            ondelete="RESTRICT",
            name="fk_doc_dept_dept_branch_org",
        ),
        Index(
            "uq_doc_dept_active",
            "doctor_branch_assignment_id",
            "department_id",
            unique=True,
            postgresql_where=text("is_active = TRUE"),
        ),
    )


class DoctorSchedule(Base):
    __tablename__ = "doctor_schedules"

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
    doctor_branch_assignment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    day_of_week: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)
    slot_duration_minutes: Mapped[int] = mapped_column(
        SmallInteger,
        default=15,
        nullable=False,
    )
    max_patients_per_slot: Mapped[int] = mapped_column(
        SmallInteger,
        default=1,
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    effective_from: Mapped[date] = mapped_column(
        Date,
        default=date.today,
        nullable=False,
    )
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)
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
            ["doctor_branch_assignment_id", "organization_id", "branch_id"],
            [
                "doctor_branch_assignments.id",
                "doctor_branch_assignments.organization_id",
                "doctor_branch_assignments.branch_id",
            ],
            ondelete="CASCADE",
            name="fk_doc_sched_assignment_org_branch",
        ),
        CheckConstraint("day_of_week BETWEEN 0 AND 6", name="ck_doc_sched_dow"),
        CheckConstraint("end_time > start_time", name="ck_doc_sched_times"),
        CheckConstraint("slot_duration_minutes > 0", name="ck_doc_sched_slot_dur"),
        CheckConstraint("max_patients_per_slot > 0", name="ck_doc_sched_max_pts"),
    )


class DoctorLeave(Base):
    __tablename__ = "doctor_leaves"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    membership_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    branch_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
    )
    leave_type: Mapped[str] = mapped_column(String(30), nullable=False)
    start_datetime: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    end_datetime: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(
        String(20),
        default="pending",
        nullable=False,
    )
    approved_by_membership_id: Mapped[uuid.UUID | None] = mapped_column(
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
            ["membership_id", "organization_id"],
            ["hospital_memberships.id", "hospital_memberships.organization_id"],
            ondelete="CASCADE",
            name="fk_doc_leave_membership_org",
        ),
        ForeignKeyConstraint(
            ["branch_id", "organization_id"],
            ["hospital_branches.id", "hospital_branches.organization_id"],
            ondelete="SET NULL",
            name="fk_doc_leave_branch_org",
        ),
        ForeignKeyConstraint(
            ["approved_by_membership_id", "organization_id"],
            ["hospital_memberships.id", "hospital_memberships.organization_id"],
            ondelete="SET NULL",
            name="fk_doc_leave_approver_org",
        ),
        CheckConstraint(
            "leave_type IN ('annual', 'sick', 'conference', 'emergency', 'other')",
            name="ck_doc_leave_type",
        ),
        CheckConstraint("end_datetime > start_datetime", name="ck_doc_leave_dates"),
        CheckConstraint(
            "status IN ('pending', 'approved', 'rejected', 'cancelled')",
            name="ck_doc_leave_status",
        ),
    )


class StaffBranchAssignment(Base):
    __tablename__ = "staff_branch_assignments"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    membership_id: Mapped[uuid.UUID] = mapped_column(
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
    is_primary_branch: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
    )
    status: Mapped[str] = mapped_column(
        String(20),
        default="active",
        nullable=False,
    )
    assigned_from: Mapped[date] = mapped_column(
        Date,
        default=date.today,
        nullable=False,
    )
    assigned_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    assigned_by_membership_id: Mapped[uuid.UUID | None] = mapped_column(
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
            ["membership_id", "organization_id"],
            ["hospital_memberships.id", "hospital_memberships.organization_id"],
            ondelete="CASCADE",
            name="fk_staff_branch_membership_org",
        ),
        ForeignKeyConstraint(
            ["branch_id", "organization_id"],
            ["hospital_branches.id", "hospital_branches.organization_id"],
            ondelete="RESTRICT",
            name="fk_staff_branch_org",
        ),
        ForeignKeyConstraint(
            ["department_id", "branch_id", "organization_id"],
            ["departments.id", "departments.branch_id", "departments.organization_id"],
            ondelete="SET NULL",
            name="fk_staff_dept_branch_org",
        ),
        ForeignKeyConstraint(
            ["assigned_by_membership_id", "organization_id"],
            ["hospital_memberships.id", "hospital_memberships.organization_id"],
            ondelete="SET NULL",
            name="fk_staff_assigner_org",
        ),
        UniqueConstraint(
            "id",
            "organization_id",
            "branch_id",
            name="uq_staff_branch_id_org_branch",
        ),
        UniqueConstraint("membership_id", "branch_id", name="uq_staff_branch_unique"),
        CheckConstraint(
            "status IN ('active', 'inactive', 'suspended')",
            name="ck_staff_branch_status",
        ),
        CheckConstraint(
            "assigned_to IS NULL OR assigned_to >= assigned_from",
            name="ck_staff_branch_dates",
        ),
    )


class StaffSchedule(Base):
    __tablename__ = "staff_schedules"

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
    staff_branch_assignment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    shift_name: Mapped[str | None] = mapped_column(String(60), nullable=True)
    day_of_week: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    effective_from: Mapped[date] = mapped_column(
        Date,
        default=date.today,
        nullable=False,
    )
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)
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
            ["staff_branch_assignment_id", "organization_id", "branch_id"],
            [
                "staff_branch_assignments.id",
                "staff_branch_assignments.organization_id",
                "staff_branch_assignments.branch_id",
            ],
            ondelete="CASCADE",
            name="fk_staff_sched_assignment_org_branch",
        ),
        CheckConstraint("day_of_week BETWEEN 0 AND 6", name="ck_staff_sched_dow"),
    )


class StaffAttendance(Base):
    __tablename__ = "staff_attendance"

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
    staff_branch_assignment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
    attendance_date: Mapped[date] = mapped_column(Date, nullable=False)
    check_in_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    check_out_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    status: Mapped[str] = mapped_column(
        String(20),
        default="present",
        nullable=False,
    )
    recorded_by_membership_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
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
            ["staff_branch_assignment_id", "organization_id", "branch_id"],
            [
                "staff_branch_assignments.id",
                "staff_branch_assignments.organization_id",
                "staff_branch_assignments.branch_id",
            ],
            ondelete="CASCADE",
            name="fk_staff_att_assignment_org_branch",
        ),
        ForeignKeyConstraint(
            ["recorded_by_membership_id", "organization_id"],
            ["hospital_memberships.id", "hospital_memberships.organization_id"],
            ondelete="SET NULL",
            name="fk_staff_att_recorder_org",
        ),
        UniqueConstraint(
            "staff_branch_assignment_id",
            "attendance_date",
            name="uq_staff_attendance_date",
        ),
        CheckConstraint(
            "check_out_at IS NULL OR check_in_at IS NULL OR check_out_at >= check_in_at",
            name="ck_staff_att_times",
        ),
        CheckConstraint(
            "status IN ('present', 'absent', 'late', 'on_leave', 'half_day')",
            name="ck_staff_att_status",
        ),
    )
