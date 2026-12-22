from app.models.ai import (
    AIModel,
    ModelVersion,
    Prediction,
    PredictionFeedback,
)
from app.models.appointment import (
    Appointment,
    AppointmentRequest,
    AppointmentStatusHistory,
    Diagnosis,
    LabOrder,
    LabReport,
    MedicalRecord,
    Prescription,
    PrescriptionItem,
)
from app.models.authorization import (
    Permission,
    PlatformUserRole,
    Role,
    RolePermission,
)
from app.models.hospital import (
    Department,
    HospitalBranch,
    HospitalOrganization,
    ManagementAssignment,
)
from app.models.iot import (
    DevicePatientAssignment,
    IoTDevice,
    IoTMeasurementSummary,
    IoTReading,
)
from app.models.membership import (
    DoctorBranchAssignment,
    DoctorDepartment,
    DoctorHospitalRequest,
    DoctorLeave,
    DoctorSchedule,
    HospitalMembership,
    MembershipRole,
    StaffAttendance,
    StaffBranchAssignment,
    StaffSchedule,
)
from app.models.patient import (
    HospitalPatient,
    PatientAllergy,
    PatientCareTeam,
    PatientCondition,
    PatientConsent,
    PatientContact,
)
from app.models.security import (
    AuditLog,
    FileMetadata,
    Notification,
)
from app.models.user import (
    DoctorProfile,
    PatientProfile,
    StaffProfile,
    User,
)

__all__ = [
    # Module A: Identity & RBAC
    "User",
    "PatientProfile",
    "DoctorProfile",
    "StaffProfile",
    "Role",
    "Permission",
    "RolePermission",
    "PlatformUserRole",
    # Module B: Hospital Organization
    "HospitalOrganization",
    "HospitalBranch",
    "HospitalMembership",
    "MembershipRole",
    "Department",
    "ManagementAssignment",
    # Module C: Doctor Management
    "DoctorHospitalRequest",
    "DoctorBranchAssignment",
    "DoctorDepartment",
    "DoctorSchedule",
    "DoctorLeave",
    # Module D: Staff Management
    "StaffBranchAssignment",
    "StaffSchedule",
    "StaffAttendance",
    # Module E: Patient Management
    "HospitalPatient",
    "PatientContact",
    "PatientAllergy",
    "PatientCondition",
    "PatientConsent",
    # Module F: Appointments & Clinical Records
    "AppointmentRequest",
    "Appointment",
    "AppointmentStatusHistory",
    "PatientCareTeam",
    "MedicalRecord",
    "Diagnosis",
    "Prescription",
    "PrescriptionItem",
    "LabOrder",
    "LabReport",
    # Module G: IoT & Device Management
    "IoTDevice",
    "DevicePatientAssignment",
    "IoTReading",
    "IoTMeasurementSummary",
    # Module H: AI / ML Management
    "AIModel",
    "ModelVersion",
    "Prediction",
    "PredictionFeedback",
    # Module I: Documents & Security
    "FileMetadata",
    "Notification",
    "AuditLog",
]
