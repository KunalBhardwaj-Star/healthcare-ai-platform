# 08 — Alembic Migration & Implementation Plan

This plan organizes SQLAlchemy 2.0 model implementation and Alembic migrations in strict foreign-key dependency order for a three-member student team.

---

## 1. Recommended SQLAlchemy Model Module Structure (`backend/app/models/`)

Consolidate the existing placeholder files cleanly:
- `user.py` *(existing)*: `User`, `PatientProfile`, `DoctorProfile`, `StaffProfile`
- `authorization.py` *(existing)*: `Role`, `Permission`, `RolePermission`, `PlatformUserRole` *(remove empty `role.py` after approval)*
- `hospital.py`: `HospitalOrganization`, `HospitalBranch`, `Department`, `ManagementAssignment`
- `membership.py`: `HospitalMembership`, `MembershipRole`, `DoctorHospitalRequest`, `DoctorBranchAssignment`, `DoctorDepartment`, `DoctorSchedule`, `DoctorLeave`, `StaffBranchAssignment`, `StaffSchedule`, `StaffAttendance`
- `patient.py`: `HospitalPatient`, `PatientContact`, `PatientAllergy`, `PatientCondition`, `PatientConsent`, `PatientCareTeam`
- `appointment.py`: `AppointmentRequest`, `Appointment`, `AppointmentStatusHistory`, `MedicalRecord`, `Diagnosis`, `Prescription`, `PrescriptionItem`, `LabOrder`, `LabReport`
- `iot.py`: `IoTDevice`, `DevicePatientAssignment`, `IoTReading`, `IoTMeasurementSummary`
- `ai.py`: `AIModel`, `ModelVersion`, `Prediction`, `PredictionFeedback`
- `security.py` *(new)*: `FileMetadata`, `Notification`, `AuditLog`
- `__init__.py`: Re-export all 48 models so `alembic/env.py` automatically discovers `Base.metadata`.

---

## 2. Dependency-Aware Alembic Migration Phases

| Phase | Migration Name | Tables / Objects Created | Dependencies |
|---|---|---|---|
| **Phase 1** | `001_identity_and_rbac` | `users`, `patient_profiles`, `doctor_profiles`, `staff_profiles`, `roles`, `permissions`, `role_permissions`, `platform_user_roles` | None (mirrors `auth.users.id`) |
| **Phase 2** | `002_hospital_organizations` | `hospital_organizations`, `hospital_branches`, `hospital_memberships`, `membership_roles`, `departments`, `management_assignments` | Phase 1 |
| **Phase 3** | `003_doctor_and_staff_mgmt` | `doctor_hospital_requests`, `doctor_branch_assignments`, `doctor_departments`, `doctor_schedules`, `doctor_leaves`, `staff_branch_assignments`, `staff_schedules`, `staff_attendance` | Phase 2 |
| **Phase 4** | `004_patient_management` | `hospital_patients`, `patient_contacts`, `patient_allergies`, `patient_conditions`, `patient_consents` | Phases 1, 2 |
| **Phase 5** | `005_appointments_and_clinical` | `appointment_requests`, `appointments`, `appointment_status_history`, `patient_care_team`, `medical_records`, `prescriptions`, `prescription_items`, `lab_orders` | Phases 3, 4 |
| **Phase 6** | `006_iot_and_devices` | Enable `btree_gist`; `iot_devices`, `device_patient_assignments`, `iot_readings`, `iot_measurement_summaries` | Phases 2, 4 |
| **Phase 7** | `007_ai_ml_and_documents` | `ai_models`, `model_versions`, `predictions`, `prediction_feedback`, `diagnoses`, `file_metadata`, `lab_reports`, `notifications`, `audit_logs` | Phases 5, 6 (`diagnoses` links to `predictions`; `lab_reports` links to `file_metadata`) |
| **Phase 8** | `008_rls_triggers_and_seed` | Scope-enforcement triggers (`platform_user_roles` vs `membership_roles`), RLS policies, and seed `roles` + `permissions` | Phases 1–7 |

> **Team Split Suggestion (3 Students):**  
> - **Member 1:** Phases 1–3 (Identity, RBAC, Hospital Org, Doctor/Staff)  
> - **Member 2:** Phases 4–5 (Patient Mgmt, Appointments, Clinical Records)  
> - **Member 3:** Phases 6–8 (IoT, AI/ML, Files, Audit Logs, RLS & Seed Data)
