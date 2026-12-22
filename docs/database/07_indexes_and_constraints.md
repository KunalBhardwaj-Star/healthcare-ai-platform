# 07 — Indexes, Constraints, and Performance Considerations

## 1. Unique Constraints & Partial Unique Indexes

| Table | Constraint / Index Name | Columns / Predicate | Purpose |
|---|---|---|---|
| `users` | `uq_users_email` | `(email)` | Global unique login email |
| `doctor_profiles` | `uq_doctor_registration_authority_number` | `(registration_authority, medical_registration_number)` | Prevent duplicate medical license registration |
| `roles` | `uq_role_name_scope` | `(name, role_scope)` | Unique role name per scope |
| `platform_user_roles` | `uq_platform_user_active_role` | `(user_id, role_id) WHERE status = 'active'` | Prevent duplicate active platform roles |
| `hospital_organizations` | `uq_org_slug` | `(slug)` | Unique org URL identifier |
| `hospital_branches` | `uq_branch_id_org`, `uq_branch_org_code` | `(id, organization_id)`, `(organization_id, branch_code)` | Composite FK target + unique branch code per org |
| `hospital_memberships` | `uq_membership_user_org`, `uq_membership_id_org` | `(user_id, organization_id)`, `(id, organization_id)` | One membership per user per org + composite FK target |
| `membership_roles` | `uq_membership_active_role` | `(membership_id, role_id) WHERE is_active = TRUE` | Prevent duplicate active org roles |
| `departments` | `uq_dept_id_branch_org`, `uq_dept_branch_code` | `(id, branch_id, organization_id)`, `(branch_id, department_code)` | Composite FK target + unique dept code per branch |
| `doctor_hospital_requests` | `uq_doc_req_pending` | `(doctor_user_id, organization_id) WHERE status = 'pending'` | One pending join request per doctor per hospital |
| `doctor_branch_assignments` | `uq_doc_branch_id_org_branch`, `uq_doc_branch_unique` | `(id, organization_id, branch_id)`, `(membership_id, branch_id)` | Composite FK target + one assignment per doctor per branch |
| `hospital_patients` | `uq_hosp_patient_id_org`, `uq_hosp_patient_org_user`, `uq_hosp_patient_org_mrn` | `(id, organization_id)`, `(organization_id, patient_user_id)`, `(organization_id, hospital_mrn)` | One registration & MRN per patient per org |
| `iot_devices` | `uq_iot_device_id_org`, `uq_iot_device_org_ident` | `(id, organization_id)`, `(organization_id, device_identifier)` | Org-scoped device identifier uniqueness |
| `device_patient_assignments` | `uq_device_single_active`, `excl_device_assignment_overlap` | `(iot_device_id) WHERE is_active = TRUE` + GiST `tstzrange` exclusion | Zero overlapping active or historical assignments |
| `iot_readings` | `uq_iot_reading_idempotent` | `(organization_id, iot_device_id, device_event_id)` | Idempotent IoT ingestion |
| `iot_measurement_summaries` | `uq_iot_summary_window` | `(organization_id, hospital_patient_id, metric_type, window_type, window_start)` | One summary per patient/metric/window |
| `file_metadata` | `uq_file_bucket_path` | `(storage_bucket, storage_path)` | Unique Supabase Storage object reference |

---

## 2. Performance Indexes (Query-Driven)

### Multi-Tenant & RBAC Lookups
- `idx_memberships_org_status` on `hospital_memberships (organization_id, status)`
- `idx_memberships_user_active` on `hospital_memberships (user_id) WHERE status = 'active'`
- `idx_membership_roles_lookup` on `membership_roles (membership_id) WHERE is_active = TRUE`

### Scheduling & Clinical Workflows
- `idx_appointments_org_branch_start` on `appointments (organization_id, branch_id, scheduled_start)`
- `idx_appointments_doctor_start` on `appointments (doctor_branch_assignment_id, scheduled_start)`
- `idx_appointments_patient_start` on `appointments (hospital_patient_id, scheduled_start DESC)`
- `idx_care_team_patient_active` on `patient_care_team (hospital_patient_id, doctor_branch_assignment_id) WHERE status = 'active'`
- `idx_medical_records_patient_current` on `medical_records (organization_id, hospital_patient_id, recorded_at DESC) WHERE is_current = TRUE`
- `idx_prescriptions_patient` on `prescriptions (organization_id, hospital_patient_id, prescribed_at DESC)`
- `idx_lab_orders_patient_status` on `lab_orders (organization_id, hospital_patient_id, status)`
- `idx_consents_active_lookup` on `patient_consents (organization_id, hospital_patient_id, granted_to_membership_id) WHERE status = 'active'`

### IoT, AI & Audit Logs (High-Volume Tables)
- `idx_iot_readings_patient_metric_time` on `iot_readings (organization_id, hospital_patient_id, metric_type, recorded_at DESC)`
- `idx_iot_readings_device_time` on `iot_readings (iot_device_id, recorded_at DESC)`
- `idx_iot_summaries_patient_window` on `iot_measurement_summaries (organization_id, hospital_patient_id, metric_type, window_start DESC)`
- `idx_predictions_patient_time` on `predictions (organization_id, hospital_patient_id, generated_at DESC)`
- `idx_audit_logs_org_time` on `audit_logs (organization_id, created_at DESC)`
- `idx_audit_logs_patient_time` on `audit_logs (patient_id, created_at DESC) WHERE patient_id IS NOT NULL`
- `idx_notifications_user_unread` on `notifications (recipient_user_id, created_at DESC) WHERE is_read = FALSE`

---

## 3. PostgreSQL Extensions & Performance Notes

1. **`pgcrypto`** (enabled by default in Supabase) for `gen_random_uuid()`.
2. **`btree_gist`** required for `EXCLUDE USING gist (iot_device_id WITH =, tstzrange(assigned_at, COALESCE(unassigned_at, 'infinity')) WITH &&)` on `device_patient_assignments`.
3. **Time-Series Growth (`iot_readings` & `audit_logs`):** Start with standard B-tree composite indexes (`(organization_id, hospital_patient_id, recorded_at DESC)`). If volume exceeds ~10M rows/month, convert `iot_readings` and `audit_logs` to PostgreSQL native **range partitioning by month** on `recorded_at` / `created_at` with zero application-level query changes.
4. **Partial Indexes:** Heavily used (`WHERE is_current = TRUE`, `WHERE is_active = TRUE`, `WHERE is_read = FALSE`) to keep hot working-set indexes small in memory.
