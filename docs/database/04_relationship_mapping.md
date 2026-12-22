# 04 — Relationship Mapping & Tenant Integrity

This document catalogs all **1:1**, **1:N**, and **M:N** relationships across the 48 tables and explains how **composite foreign keys** enforce multi-tenant organization and branch boundaries at the database level.

---

## 1. One-to-One (1:1) Relationships

| Parent Table | Child Table | FK / Unique Column | Purpose |
|---|---|---|---|
| `users` | `patient_profiles` | `patient_profiles.user_id` (`UNIQUE`) | Global patient demographics for a user |
| `users` | `doctor_profiles` | `doctor_profiles.user_id` (`UNIQUE`) | Global medical license & specialization |
| `users` | `staff_profiles` | `staff_profiles.user_id` (`UNIQUE`) | Global staff qualification & designation |
| `appointment_requests` | `appointments` | `appointments.appointment_request_id` (nullable) | Optional 1:1 conversion from request to scheduled appointment |

---

## 2. One-to-Many (1:N) Relationships

### Identity & Organization
- `hospital_organizations` 1 → N `hospital_branches`
- `hospital_organizations` 1 → N `hospital_memberships`
- `hospital_organizations` 1 → N `hospital_patients`
- `hospital_organizations` 1 → N `iot_devices`
- `hospital_branches` 1 → N `departments`
- `hospital_branches` 1 → N `doctor_branch_assignments`
- `hospital_branches` 1 → N `staff_branch_assignments`
- `hospital_branches` 1 → N `appointments`

### Clinical & Care Workflows
- `doctor_profiles` (`user_id`) 1 → N `doctor_hospital_requests`
- `doctor_branch_assignments` 1 → N `doctor_schedules`
- `doctor_branch_assignments` 1 → N `appointments`
- `staff_branch_assignments` 1 → N `staff_schedules`
- `staff_branch_assignments` 1 → N `staff_attendance`
- `hospital_patients` 1 → N `patient_contacts`, `patient_allergies`, `patient_conditions`, `patient_consents`
- `hospital_patients` 1 → N `appointment_requests`, `appointments`, `medical_records`, `prescriptions`, `lab_orders`
- `appointments` 1 → N `appointment_status_history`
- `medical_records` 1 → N `diagnoses`
- `medical_records` 1 → N `medical_records` (self-referencing `previous_version_id` version chain)
- `prescriptions` 1 → N `prescription_items`
- `lab_orders` 1 → N `lab_reports`
- `lab_reports` 1 → N `lab_reports` (self-referencing `previous_version_id` version chain)

### IoT, AI/ML & Security
- `iot_devices` 1 → N `device_patient_assignments` (non-overlapping over time)
- `iot_devices` 1 → N `iot_readings`
- `ai_models` 1 → N `model_versions`
- `model_versions` 1 → N `predictions`
- `predictions` 1 → N `prediction_feedback`
- `file_metadata` 1 → N `lab_reports` (or 1:1 attachment)
- `users` 1 → N `notifications`, `audit_logs`

---

## 3. Many-to-Many (M:N) Relationships (via Junction Tables)

| Left Entity | Right Entity | Junction Table | Extra Attributes |
|---|---|---|---|
| `roles` | `permissions` | `role_permissions` | Composite PK `(role_id, permission_id)` |
| `users` | `roles` (`platform`) | `platform_user_roles` | `granted_by`, `status`, `granted_at`, `revoked_at` |
| `users` | `hospital_organizations` | `hospital_memberships` | `membership_type`, `status`, `employee_code`, `joined_at` |
| `hospital_memberships` | `roles` (`organization`) | `membership_roles` | `organization_id`, `assigned_by`, `is_active`, `assigned_at` |
| `doctor_branch_assignments` | `departments` | `doctor_departments` | `organization_id`, `branch_id`, `is_primary_department`, `is_active` |
| `hospital_patients` | `doctor_branch_assignments` | `patient_care_team` | `care_role`, `status`, `assigned_from`, `assigned_to` |
| `iot_devices` | `hospital_patients` | `device_patient_assignments` | `assigned_at`, `unassigned_at`, `is_active` |

---

## 4. Composite Foreign Keys & Cross-Tenant Isolation (Corrections #3 & #4)

In a multi-hospital database, single-column foreign keys (e.g., `branch_id REFERENCES hospital_branches(id)`) are **not enough**: a buggy query could pair `organization_id = Org_A` with `branch_id` from `Org_B`.  

To make cross-organization and cross-branch corruption **impossible**, parent tables declare composite `UNIQUE` keys and child tables enforce composite `FOREIGN KEY` constraints:

| Parent Unique Key | Child Table(s) | Enforced Invariant |
|---|---|---|
| `hospital_branches (id, organization_id)` | `departments`, `management_assignments`, `doctor_hospital_requests`, `doctor_branch_assignments`, `staff_branch_assignments`, `hospital_patients`, `appointment_requests`, `appointments`, `medical_records`, `prescriptions`, `lab_orders`, `iot_devices` | Branch always belongs to the row's `organization_id`. |
| `hospital_memberships (id, organization_id)` | `membership_roles`, `management_assignments`, `doctor_branch_assignments`, `doctor_leaves`, `staff_branch_assignments`, `patient_consents`, `medical_records`, `diagnoses`, `prescriptions`, `lab_orders`, `lab_reports`, `prediction_feedback` | Membership/clinician always belongs to the row's `organization_id`. |
| `departments (id, branch_id, organization_id)` | `management_assignments`, `doctor_departments`, `staff_branch_assignments`, `doctor_hospital_requests`, `appointment_requests`, `appointments` | Department belongs to the exact `branch_id` AND `organization_id`. |
| `doctor_branch_assignments (id, organization_id, branch_id)` | `doctor_departments`, `doctor_schedules`, `appointments`, `patient_care_team` | Doctor must have an assignment at that exact `branch_id` and `organization_id` before being scheduled or booked there. |
| `hospital_patients (id, organization_id)` | `patient_contacts`, `patient_allergies`, `patient_conditions`, `patient_consents`, `appointment_requests`, `appointments`, `patient_care_team`, `medical_records`, `diagnoses`, `prescriptions`, `lab_orders`, `lab_reports`, `device_patient_assignments`, `iot_readings`, `iot_measurement_summaries`, `predictions`, `file_metadata` | Patient registration belongs to the row's `organization_id`. |
| `iot_devices (id, organization_id)` | `device_patient_assignments`, `iot_readings`, `iot_measurement_summaries` | Device belongs to the same `organization_id` as the patient and reading. |
| `predictions (id, organization_id)` | `prediction_feedback`, `diagnoses` (`ai_prediction_id`) | Feedback and manual diagnosis references stay within the same `organization_id`. |
