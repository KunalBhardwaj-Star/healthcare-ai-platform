# 06 — Data Flow and Core Workflows

This document traces the exact database tables and transactions for all 11 core platform workflows.

---

## 1. User Registration (Supabase Auth + Global Profile)
1. User signs up via **Supabase Auth** (`auth.users`).
2. Backend syncs/creates `users` (`id = auth.users.id`, `email`, `full_name`, `account_status = 'active'`).
3. Depending on registration type:
   - Patient → creates `patient_profiles`.
   - Doctor → creates `doctor_profiles` (`verification_status = 'pending'`).
   - Staff → creates `staff_profiles`.
4. No `hospital_memberships` row is created yet unless invited/approved by a hospital.

## 2. Hospital Creation
1. A `platform_super_admin` (verified via `platform_user_roles`) creates `hospital_organizations`.
2. Creates initial headquarters `hospital_branches` (`is_headquarters = TRUE`).
3. Creates `hospital_memberships` for the initial `hospital_admin` (`status = 'active'`) and assigns the organization `hospital_admin` role in `membership_roles`.
4. Logs `CREATE` in `audit_logs`.

## 3. Branch Creation
1. Authorized `hospital_admin` creates `hospital_branches` under their `organization_id`.
2. Creates initial `departments` rows (`(branch_id, organization_id)`).
3. Optionally assigns branch managers in `management_assignments` (`management_scope = 'branch'`).

## 4. Doctor Joining Request and Approval
1. Doctor submits `doctor_hospital_requests` (`status = 'pending'`, optional `requested_branch_id`, `requested_department_id`).
2. Notification sent via `notifications` to hospital admins/managers.
3. Admin approves in a single DB transaction:
   - `doctor_hospital_requests.status` → `'approved'`.
   - `hospital_memberships` → created/activated (`membership_type = 'doctor'`, `status = 'active'`).
   - `membership_roles` → assigned `'doctor'` role.
   - `doctor_branch_assignments` → created (`status = 'active'`).
   - `doctor_departments` → created if department specified.
4. `notifications` sent to doctor; `audit_logs` records `APPROVE`.

## 5. Staff Assignment
1. Hospital admin/manager creates `hospital_memberships` (`membership_type = 'staff'`, `status = 'active'`) and assigns role (`nurse`, `lab_technician`, `receptionist`) in `membership_roles`.
2. Creates `staff_branch_assignments` (`branch_id`, optional `department_id`).
3. Creates recurring shifts in `staff_schedules`.
4. Daily check-ins/check-outs are recorded in `staff_attendance`.

## 6. Patient Registration (Multi-Hospital)
1. Patient already has global `users` + `patient_profiles` (or registers on arrival).
2. Hospital receptionist/admin creates `hospital_patients` (`organization_id`, `patient_user_id`, unique `hospital_mrn`, `primary_branch_id`).
3. Adds `patient_contacts`, initial `patient_allergies`, `patient_conditions`, and initial `patient_consents`.
4. The same `patient_user_id` can repeat this at another `hospital_organizations` with a separate `hospital_mrn` and isolated clinical records.

## 7. Appointment Creation
1. Patient (or staff) creates `appointment_requests` (`status = 'pending'`).
2. Receptionist/doctor reviews and converts it into `appointments`:
   - Composite FKs verify `hospital_patient_id`, `branch_id`, `department_id`, and `doctor_branch_assignment_id` all belong to the same `organization_id` and `branch_id`.
   - `doctor_schedules` and `doctor_leaves` are checked before confirming slot availability.
3. `appointment_requests.status` → `'converted'`.
4. `appointment_status_history` appends `(from_status = NULL, to_status = 'scheduled')`.
5. Every subsequent status transition (`confirmed` → `checked_in` → `in_progress` → `completed` / `cancelled`) updates `appointments.status` and appends a row to `appointment_status_history`.

## 8. Medical Record Creation (Append-Only Versioning)
1. During/after an appointment, an authorized doctor creates `medical_records` (`record_version = 1`, `is_current = TRUE`, `previous_version_id = NULL`).
2. If the doctor needs to amend the note later:
   - Existing row is updated only to set `is_current = FALSE`, `superseded_at = now()`, `superseded_by_membership_id`.
   - A **new** `medical_records` row is inserted with `record_version = v + 1`, `previous_version_id = old.id`, `is_current = TRUE`.
3. Confirmed clinical findings are written to `diagnoses` linked to `medical_record_id`.
4. `audit_logs` records `CREATE` / `UPDATE` (without raw clinical text).

## 9. Prescription and Laboratory Report Management
1. **Prescriptions:** Doctor creates `prescriptions` (`prescription_number`, `medical_record_id`) + one or more `prescription_items`.
2. **Lab Orders:** Doctor creates `lab_orders` (`order_number`, `test_code`, `priority`).
3. **Lab Reports:** Lab technician uploads PDF/image to **Supabase Storage**, inserts `file_metadata`, and inserts `lab_reports` (`report_version = 1`, `file_metadata_id`, `structured_results`). Re-issues create `report_version + 1` with `previous_version_id`.

## 10. IoT Ingestion (Redis Buffer → Durable PostgreSQL)
```mermaid
flowchart LR
    D["IoT Device / Edge Gateway"] -->|"device_event_id + metric"| API["FastAPI Ingestion"]
    API -->|"Buffer stream"| R["Redis (Ephemeral)"]
    R -->|"Batch Worker"| DB1["iot_readings (ON CONFLICT DO NOTHING)"]
    DB1 -->|"Windowed Aggregation"| DB2["iot_measurement_summaries"]
```
1. Device/gateway sends telemetry with `device_identifier` and `device_event_id`.
2. FastAPI validates device ownership (`iot_devices`) and active assignment (`device_patient_assignments` at `recorded_at`).
3. High-frequency readings may buffer briefly in **Redis**, then worker persists durably into `iot_readings` using `ON CONFLICT (organization_id, iot_device_id, device_event_id) DO NOTHING` for idempotency.
4. Periodic aggregation job computes hourly/daily/weekly stats into `iot_measurement_summaries`.

## 11. AI Prediction Generation and Clinician Review
1. Authorized PyTorch pipeline checks active `patient_consents` (`purpose = 'ai_analysis'`).
2. Reads patient `medical_records` / `patient_conditions` / `iot_measurement_summaries`.
3. Executes inference using an active `model_versions` (`status = 'production'`).
4. Inserts immutable `predictions` row (`model_version_id`, `result_payload`, `risk_level`, `confidence_score`, `input_provenance`, `disclaimer_flag = TRUE`).
5. **Never** inserts into `diagnoses` automatically.
6. Treating doctor reviews the prediction, records `prediction_feedback` (`clinically_useful`, `false_positive`, etc.), and—only if clinically warranted—creates a separate `diagnoses` row.
