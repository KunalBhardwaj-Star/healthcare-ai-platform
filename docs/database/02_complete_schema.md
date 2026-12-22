# 02 — Complete Database Schema Specification

This document specifies every table across Modules **A–I** (48 tables total).  
Conventions used throughout:
- **Primary Keys:** `UUID` (`gen_random_uuid()` or app-generated `uuid.uuid4`, except `users.id` which mirrors Supabase `auth.users.id`).
- **Timestamps:** `TIMESTAMPTZ` (UTC).
- **Clinical Measurements:** `NUMERIC` for exact precision.
- **Composite Foreign Keys:** Used across tenant-scoped tables so child rows cannot reference parents from a different `organization_id` (or `branch_id`).

---

## Module A: Identity and Authentication (8 Tables)

### 1. `users` *(Implemented in `app/models/user.py`)*
**Purpose:** Global user identity synchronized with Supabase `auth.users.id`. No password hash is stored here.

| Column | Type | Nullable | Default | Constraints / Notes |
|---|---|---|---|---|
| `id` | `UUID` | NO | — | **PK** (matches `auth.users.id`) |
| `full_name` | `VARCHAR(200)` | NO | — | |
| `email` | `VARCHAR(255)` | NO | — | **UNIQUE**, Indexed |
| `phone` | `VARCHAR(20)` | YES | `NULL` | |
| `profile_photo_url` | `TEXT` | YES | `NULL` | |
| `account_status` | `VARCHAR(20)` | NO | `'active'` | `CHECK (account_status IN ('active','suspended','deactivated'))` *(recommended)* |
| `email_verified` | `BOOLEAN` | NO | `FALSE` | |
| `created_at` | `TIMESTAMPTZ` | NO | `now()` | |
| `updated_at` | `TIMESTAMPTZ` | NO | `now()` | |

### 2. `patient_profiles` *(Implemented in `app/models/user.py`)*
**Purpose:** Global demographic/baseline profile for a user acting as a patient across any hospital.

| Column | Type | Nullable | Default | Constraints / Notes |
|---|---|---|---|---|
| `id` | `UUID` | NO | `gen_random_uuid()` | **PK** |
| `user_id` | `UUID` | NO | — | **FK** -> `users.id` (`ON DELETE CASCADE`), **UNIQUE** |
| `date_of_birth` | `DATE` | YES | `NULL` | |
| `gender` | `VARCHAR(30)` | YES | `NULL` | |
| `blood_group` | `VARCHAR(10)` | YES | `NULL` | `CHECK (blood_group IN ('A+','A-','B+','B-','AB+','AB-','O+','O-','unknown') OR blood_group IS NULL)` *(recommended)* |
| `created_at` | `TIMESTAMPTZ` | NO | `now()` | |

### 3. `doctor_profiles` *(Implemented in `app/models/user.py`)*
**Purpose:** Global medical license and credential profile for a doctor.

| Column | Type | Nullable | Default | Constraints / Notes |
|---|---|---|---|---|
| `id` | `UUID` | NO | `gen_random_uuid()` | **PK** |
| `user_id` | `UUID` | NO | — | **FK** -> `users.id` (`ON DELETE CASCADE`), **UNIQUE** |
| `medical_registration_number` | `VARCHAR(100)` | YES | `NULL` | **UNIQUE** with `registration_authority` |
| `registration_authority` | `VARCHAR(200)` | YES | `NULL` | |
| `qualification` | `TEXT` | YES | `NULL` | |
| `specialization` | `VARCHAR(150)` | YES | `NULL` | |
| `experience_years` | `INTEGER` | YES | `NULL` | `CHECK (experience_years IS NULL OR experience_years >= 0)` |
| `verification_status` | `VARCHAR(30)` | NO | `'pending'` | `CHECK (verification_status IN ('pending','verified','rejected','suspended'))` *(recommended)* |
| `verified_by` | `UUID` | YES | `NULL` | **FK** -> `users.id` *(recommended addition)* |
| `verified_at` | `TIMESTAMPTZ` | YES | `NULL` | *(recommended addition)* |
| `created_at` | `TIMESTAMPTZ` | NO | `now()` | *(recommended addition)* |
| `updated_at` | `TIMESTAMPTZ` | NO | `now()` | *(recommended addition)* |

### 4. `staff_profiles` *(Implemented in `app/models/user.py`)*
**Purpose:** Global professional qualification profile for non-doctor clinical/admin staff.

| Column | Type | Nullable | Default | Constraints / Notes |
|---|---|---|---|---|
| `id` | `UUID` | NO | `gen_random_uuid()` | **PK** |
| `user_id` | `UUID` | NO | — | **FK** -> `users.id` (`ON DELETE CASCADE`), **UNIQUE** |
| `qualification` | `TEXT` | YES | `NULL` | |
| `professional_designation` | `VARCHAR(150)` | YES | `NULL` | |
| `created_at` | `TIMESTAMPTZ` | NO | `now()` | |

### 5. `roles` *(Implemented in `app/models/authorization.py`)*
**Purpose:** Catalog of platform-level and organization-level RBAC roles.

| Column | Type | Nullable | Default | Constraints / Notes |
|---|---|---|---|---|
| `id` | `UUID` | NO | `gen_random_uuid()` | **PK** |
| `name` | `VARCHAR(80)` | NO | — | **UNIQUE** with `role_scope` |
| `role_scope` | `VARCHAR(20)` | NO | — | `CHECK (role_scope IN ('platform','organization'))` |
| `description` | `TEXT` | YES | `NULL` | |

### 6. `permissions` *(Implemented in `app/models/authorization.py`)*
**Purpose:** Granular permission catalog (e.g., `patient.read`, `appointment.manage`, `doctor_request.approve`).

| Column | Type | Nullable | Default | Constraints / Notes |
|---|---|---|---|---|
| `id` | `UUID` | NO | `gen_random_uuid()` | **PK** |
| `permission_code` | `VARCHAR(100)` | NO | — | **UNIQUE** |
| `description` | `TEXT` | YES | `NULL` | |

### 7. `role_permissions` *(Implemented in `app/models/authorization.py`)*
**Purpose:** Many-to-many mapping between `roles` and `permissions`.

| Column | Type | Nullable | Default | Constraints / Notes |
|---|---|---|---|---|
| `role_id` | `UUID` | NO | — | **PK**, **FK** -> `roles.id` (`ON DELETE CASCADE`) |
| `permission_id` | `UUID` | NO | — | **PK**, **FK** -> `permissions.id` (`ON DELETE CASCADE`) |

### 8. `platform_user_roles` *(New — Architectural Correction #16)*
**Purpose:** Assigns `platform`-scoped roles (e.g., `platform_super_admin`, `platform_support`) to users, strictly separated from hospital `membership_roles`.

| Column | Type | Nullable | Default | Constraints / Notes |
|---|---|---|---|---|
| `id` | `UUID` | NO | `gen_random_uuid()` | **PK** |
| `user_id` | `UUID` | NO | — | **FK** -> `users.id` (`ON DELETE CASCADE`) |
| `role_id` | `UUID` | NO | — | **FK** -> `roles.id` (`ON DELETE RESTRICT`); trigger enforces `role_scope = 'platform'` |
| `granted_by` | `UUID` | YES | `NULL` | **FK** -> `users.id` (`ON DELETE SET NULL`) |
| `status` | `VARCHAR(20)` | NO | `'active'` | `CHECK (status IN ('active','revoked'))` |
| `granted_at` | `TIMESTAMPTZ` | NO | `now()` | |
| `revoked_at` | `TIMESTAMPTZ` | YES | `NULL` | |

- **Indexes / Uniques:** Partial unique `uq_platform_user_active_role (user_id, role_id) WHERE status = 'active'`.

---

## Module B: Hospital Organization (6 Tables)

### 9. `hospital_organizations`
**Purpose:** Top-level tenant representing a hospital network or independent hospital.

| Column | Type | Nullable | Default | Constraints / Notes |
|---|---|---|---|---|
| `id` | `UUID` | NO | `gen_random_uuid()` | **PK** |
| `name` | `VARCHAR(255)` | NO | — | |
| `slug` | `VARCHAR(120)` | NO | — | **UNIQUE** |
| `registration_number` | `VARCHAR(100)` | YES | `NULL` | **UNIQUE** (when not null) |
| `organization_type` | `VARCHAR(50)` | NO | `'hospital'` | `CHECK (organization_type IN ('hospital','clinic_network','diagnostic_center','specialty_hospital'))` |
| `email` | `VARCHAR(255)` | YES | `NULL` | |
| `phone` | `VARCHAR(30)` | YES | `NULL` | |
| `website` | `TEXT` | YES | `NULL` | |
| `address_line1` | `TEXT` | YES | `NULL` | |
| `city` | `VARCHAR(100)` | YES | `NULL` | |
| `state` | `VARCHAR(100)` | YES | `NULL` | |
| `country` | `VARCHAR(100)` | YES | `NULL` | |
| `postal_code` | `VARCHAR(20)` | YES | `NULL` | |
| `status` | `VARCHAR(20)` | NO | `'active'` | `CHECK (status IN ('pending','active','suspended','inactive'))` |
| `created_by` | `UUID` | YES | `NULL` | **FK** -> `users.id` |
| `created_at` | `TIMESTAMPTZ` | NO | `now()` | |
| `updated_at` | `TIMESTAMPTZ` | NO | `now()` | |

### 10. `hospital_branches`
**Purpose:** Physical or virtual branch/facility belonging to a `hospital_organizations` tenant.

| Column | Type | Nullable | Default | Constraints / Notes |
|---|---|---|---|---|
| `id` | `UUID` | NO | `gen_random_uuid()` | **PK** |
| `organization_id` | `UUID` | NO | — | **FK** -> `hospital_organizations.id` (`ON DELETE RESTRICT`) |
| `branch_code` | `VARCHAR(50)` | NO | — | **UNIQUE** with `organization_id` |
| `name` | `VARCHAR(200)` | NO | — | |
| `is_headquarters` | `BOOLEAN` | NO | `FALSE` | |
| `email` | `VARCHAR(255)` | YES | `NULL` | |
| `phone` | `VARCHAR(30)` | YES | `NULL` | |
| `address_line1` | `TEXT` | YES | `NULL` | |
| `city` | `VARCHAR(100)` | YES | `NULL` | |
| `state` | `VARCHAR(100)` | YES | `NULL` | |
| `country` | `VARCHAR(100)` | YES | `NULL` | |
| `postal_code` | `VARCHAR(20)` | YES | `NULL` | |
| `timezone` | `VARCHAR(64)` | NO | `'UTC'` | |
| `status` | `VARCHAR(20)` | NO | `'active'` | `CHECK (status IN ('active','inactive','maintenance'))` |
| `created_at` | `TIMESTAMPTZ` | NO | `now()` | |
| `updated_at` | `TIMESTAMPTZ` | NO | `now()` | |

- **Unique Constraints:** `uq_branch_id_org (id, organization_id)` (composite FK target), `uq_branch_org_code (organization_id, branch_code)`.

### 11. `hospital_memberships`
**Purpose:** Single generic user-to-hospital membership table for doctors, staff, hospital admins, and managers (Correction #1).

| Column | Type | Nullable | Default | Constraints / Notes |
|---|---|---|---|---|
| `id` | `UUID` | NO | `gen_random_uuid()` | **PK** |
| `user_id` | `UUID` | NO | — | **FK** -> `users.id` (`ON DELETE CASCADE`) |
| `organization_id` | `UUID` | NO | — | **FK** -> `hospital_organizations.id` (`ON DELETE RESTRICT`) |
| `membership_type` | `VARCHAR(30)` | NO | — | `CHECK (membership_type IN ('doctor','staff','admin','manager','other'))` |
| `status` | `VARCHAR(20)` | NO | `'pending'` | `CHECK (status IN ('pending','active','suspended','revoked'))` |
| `employee_code` | `VARCHAR(60)` | YES | `NULL` | |
| `joined_at` | `TIMESTAMPTZ` | YES | `NULL` | |
| `ended_at` | `TIMESTAMPTZ` | YES | `NULL` | |
| `invited_by` | `UUID` | YES | `NULL` | **FK** -> `users.id` |
| `approved_by` | `UUID` | YES | `NULL` | **FK** -> `users.id` |
| `created_at` | `TIMESTAMPTZ` | NO | `now()` | |
| `updated_at` | `TIMESTAMPTZ` | NO | `now()` | |

- **Unique Constraints:** `uq_membership_user_org (user_id, organization_id)`, `uq_membership_id_org (id, organization_id)` (composite FK target).

### 12. `membership_roles`
**Purpose:** Assigns `organization`-scoped RBAC roles to a `hospital_memberships` row.

| Column | Type | Nullable | Default | Constraints / Notes |
|---|---|---|---|---|
| `id` | `UUID` | NO | `gen_random_uuid()` | **PK** |
| `organization_id` | `UUID` | NO | — | Part of composite FK |
| `membership_id` | `UUID` | NO | — | **Composite FK** `(membership_id, organization_id)` -> `hospital_memberships(id, organization_id)` |
| `role_id` | `UUID` | NO | — | **FK** -> `roles.id` (`ON DELETE RESTRICT`); trigger enforces `role_scope = 'organization'` |
| `assigned_by` | `UUID` | YES | `NULL` | **FK** -> `users.id` |
| `is_active` | `BOOLEAN` | NO | `TRUE` | |
| `assigned_at` | `TIMESTAMPTZ` | NO | `now()` | |
| `revoked_at` | `TIMESTAMPTZ` | YES | `NULL` | |

- **Indexes / Uniques:** Partial unique `uq_membership_active_role (membership_id, role_id) WHERE is_active = TRUE`.

### 13. `departments`
**Purpose:** Clinical or operational departments within a specific `hospital_branches` facility.

| Column | Type | Nullable | Default | Constraints / Notes |
|---|---|---|---|---|
| `id` | `UUID` | NO | `gen_random_uuid()` | **PK** |
| `organization_id` | `UUID` | NO | — | Part of composite FK |
| `branch_id` | `UUID` | NO | — | **Composite FK** `(branch_id, organization_id)` -> `hospital_branches(id, organization_id)` |
| `department_code` | `VARCHAR(50)` | NO | — | **UNIQUE** with `branch_id` |
| `name` | `VARCHAR(150)` | NO | — | |
| `department_type` | `VARCHAR(50)` | NO | `'clinical'` | `CHECK (department_type IN ('clinical','diagnostic','administrative','emergency','support'))` |
| `is_active` | `BOOLEAN` | NO | `TRUE` | |
| `created_at` | `TIMESTAMPTZ` | NO | `now()` | |
| `updated_at` | `TIMESTAMPTZ` | NO | `now()` | |

- **Unique Constraints:** `uq_dept_id_org (id, organization_id)`, `uq_dept_id_branch_org (id, branch_id, organization_id)`, `uq_dept_branch_code (branch_id, department_code)`.

### 14. `management_assignments`
**Purpose:** Defines administrative/management authority over an organization, branch, or department.

| Column | Type | Nullable | Default | Constraints / Notes |
|---|---|---|---|---|
| `id` | `UUID` | NO | `gen_random_uuid()` | **PK** |
| `organization_id` | `UUID` | NO | — | Part of composite FKs |
| `membership_id` | `UUID` | NO | — | **Composite FK** `(membership_id, organization_id)` -> `hospital_memberships(id, organization_id)` |
| `branch_id` | `UUID` | YES | `NULL` | **Composite FK** `(branch_id, organization_id)` -> `hospital_branches(id, organization_id)` |
| `department_id` | `UUID` | YES | `NULL` | **Composite FK** `(department_id, branch_id, organization_id)` -> `departments(id, branch_id, organization_id)` |
| `management_scope` | `VARCHAR(20)` | NO | — | `CHECK (management_scope IN ('organization','branch','department'))` |
| `title` | `VARCHAR(120)` | YES | `NULL` | |
| `effective_from` | `DATE` | NO | `CURRENT_DATE` | |
| `effective_to` | `DATE` | YES | `NULL` | `CHECK (effective_to IS NULL OR effective_to >= effective_from)` |
| `is_active` | `BOOLEAN` | NO | `TRUE` | |
| `assigned_by` | `UUID` | YES | `NULL` | **FK** -> `users.id` |
| `created_at` | `TIMESTAMPTZ` | NO | `now()` | |

---

## Module C: Doctor Management (5 Tables)

### 15. `doctor_hospital_requests`
**Purpose:** Tracks doctor requests to join a hospital. Approval triggers membership & branch assignment creation (Correction #2).

| Column | Type | Nullable | Default | Constraints / Notes |
|---|---|---|---|---|
| `id` | `UUID` | NO | `gen_random_uuid()` | **PK** |
| `doctor_user_id` | `UUID` | NO | — | **FK** -> `doctor_profiles.user_id` (`ON DELETE CASCADE`) |
| `organization_id` | `UUID` | NO | — | **FK** -> `hospital_organizations.id` |
| `requested_branch_id` | `UUID` | YES | `NULL` | **Composite FK** `(requested_branch_id, organization_id)` -> `hospital_branches(id, organization_id)` |
| `requested_department_id` | `UUID` | YES | `NULL` | **Composite FK** `(requested_department_id, requested_branch_id, organization_id)` -> `departments(id, branch_id, organization_id)` |
| `request_message` | `TEXT` | YES | `NULL` | |
| `status` | `VARCHAR(20)` | NO | `'pending'` | `CHECK (status IN ('pending','approved','rejected','withdrawn'))` |
| `reviewed_by_membership_id` | `UUID` | YES | `NULL` | **Composite FK** `(reviewed_by_membership_id, organization_id)` -> `hospital_memberships(id, organization_id)` |
| `review_notes` | `TEXT` | YES | `NULL` | |
| `reviewed_at` | `TIMESTAMPTZ` | YES | `NULL` | |
| `created_at` | `TIMESTAMPTZ` | NO | `now()` | |
| `updated_at` | `TIMESTAMPTZ` | NO | `now()` | |

- **Indexes:** Partial unique `uq_doc_req_pending (doctor_user_id, organization_id) WHERE status = 'pending'`.

### 16. `doctor_branch_assignments`
**Purpose:** Authorizes a doctor's `hospital_memberships` record to practice at a specific `hospital_branches` location.

| Column | Type | Nullable | Default | Constraints / Notes |
|---|---|---|---|---|
| `id` | `UUID` | NO | `gen_random_uuid()` | **PK** |
| `organization_id` | `UUID` | NO | — | Part of composite FKs |
| `membership_id` | `UUID` | NO | — | **Composite FK** `(membership_id, organization_id)` -> `hospital_memberships(id, organization_id)` |
| `branch_id` | `UUID` | NO | — | **Composite FK** `(branch_id, organization_id)` -> `hospital_branches(id, organization_id)` |
| `is_primary_branch` | `BOOLEAN` | NO | `FALSE` | |
| `consultation_fee` | `NUMERIC(10,2)` | YES | `NULL` | `CHECK (consultation_fee IS NULL OR consultation_fee >= 0)` |
| `status` | `VARCHAR(20)` | NO | `'active'` | `CHECK (status IN ('active','inactive','suspended'))` |
| `assigned_from` | `DATE` | NO | `CURRENT_DATE` | |
| `assigned_to` | `DATE` | YES | `NULL` | `CHECK (assigned_to IS NULL OR assigned_to >= assigned_from)` |
| `assigned_by_membership_id` | `UUID` | YES | `NULL` | **Composite FK** `(assigned_by_membership_id, organization_id)` -> `hospital_memberships(id, organization_id)` |
| `created_at` | `TIMESTAMPTZ` | NO | `now()` | |
| `updated_at` | `TIMESTAMPTZ` | NO | `now()` | |

- **Unique Constraints:** `uq_doc_branch_id_org_branch (id, organization_id, branch_id)`, `uq_doc_branch_id_org (id, organization_id)`, `uq_doc_branch_unique (membership_id, branch_id)`.

### 17. `doctor_departments`
**Purpose:** Links a doctor's branch assignment to departments within that same branch and organization (Correction #3).

| Column | Type | Nullable | Default | Constraints / Notes |
|---|---|---|---|---|
| `id` | `UUID` | NO | `gen_random_uuid()` | **PK** |
| `organization_id` | `UUID` | NO | — | Part of composite FKs |
| `branch_id` | `UUID` | NO | — | Part of composite FKs |
| `doctor_branch_assignment_id` | `UUID` | NO | — | **Composite FK** `(doctor_branch_assignment_id, organization_id, branch_id)` -> `doctor_branch_assignments(id, organization_id, branch_id)` |
| `department_id` | `UUID` | NO | — | **Composite FK** `(department_id, branch_id, organization_id)` -> `departments(id, branch_id, organization_id)` |
| `is_primary_department` | `BOOLEAN` | NO | `FALSE` | |
| `is_active` | `BOOLEAN` | NO | `TRUE` | |
| `assigned_at` | `TIMESTAMPTZ` | NO | `now()` | |
| `removed_at` | `TIMESTAMPTZ` | YES | `NULL` | |

- **Unique Constraints:** `uq_doc_dept_active (doctor_branch_assignment_id, department_id) WHERE is_active = TRUE`.

### 18. `doctor_schedules`
**Purpose:** Weekly recurring consultation availability for a doctor at a specific branch.

| Column | Type | Nullable | Default | Constraints / Notes |
|---|---|---|---|---|
| `id` | `UUID` | NO | `gen_random_uuid()` | **PK** |
| `organization_id` | `UUID` | NO | — | Part of composite FK |
| `branch_id` | `UUID` | NO | — | Part of composite FK |
| `doctor_branch_assignment_id` | `UUID` | NO | — | **Composite FK** `(doctor_branch_assignment_id, organization_id, branch_id)` -> `doctor_branch_assignments(id, organization_id, branch_id)` |
| `day_of_week` | `SMALLINT` | NO | — | `CHECK (day_of_week BETWEEN 0 AND 6)` |
| `start_time` | `TIME` | NO | — | |
| `end_time` | `TIME` | NO | — | `CHECK (end_time > start_time)` |
| `slot_duration_minutes` | `SMALLINT` | NO | `15` | `CHECK (slot_duration_minutes > 0)` |
| `max_patients_per_slot` | `SMALLINT` | NO | `1` | `CHECK (max_patients_per_slot > 0)` |
| `is_active` | `BOOLEAN` | NO | `TRUE` | |
| `effective_from` | `DATE` | NO | `CURRENT_DATE` | |
| `effective_to` | `DATE` | YES | `NULL` | |
| `created_at` | `TIMESTAMPTZ` | NO | `now()` | |
| `updated_at` | `TIMESTAMPTZ` | NO | `now()` | |

### 19. `doctor_leaves`
**Purpose:** Tracks planned or emergency doctor absences across an organization or specific branch.

| Column | Type | Nullable | Default | Constraints / Notes |
|---|---|---|---|---|
| `id` | `UUID` | NO | `gen_random_uuid()` | **PK** |
| `organization_id` | `UUID` | NO | — | Part of composite FKs |
| `membership_id` | `UUID` | NO | — | **Composite FK** `(membership_id, organization_id)` -> `hospital_memberships(id, organization_id)` |
| `branch_id` | `UUID` | YES | `NULL` | **Composite FK** `(branch_id, organization_id)` -> `hospital_branches(id, organization_id)` |
| `leave_type` | `VARCHAR(30)` | NO | — | `CHECK (leave_type IN ('annual','sick','conference','emergency','other'))` |
| `start_datetime` | `TIMESTAMPTZ` | NO | — | |
| `end_datetime` | `TIMESTAMPTZ` | NO | — | `CHECK (end_datetime > start_datetime)` |
| `reason` | `TEXT` | YES | `NULL` | |
| `status` | `VARCHAR(20)` | NO | `'pending'` | `CHECK (status IN ('pending','approved','rejected','cancelled'))` |
| `approved_by_membership_id` | `UUID` | YES | `NULL` | **Composite FK** `(approved_by_membership_id, organization_id)` -> `hospital_memberships(id, organization_id)` |
| `created_at` | `TIMESTAMPTZ` | NO | `now()` | |
| `updated_at` | `TIMESTAMPTZ` | NO | `now()` | |

---

## Module D: Staff Management (3 Tables)

### 20. `staff_branch_assignments`
**Purpose:** Assigns a staff `hospital_memberships` record to a branch and optional department.

| Column | Type | Nullable | Default | Constraints / Notes |
|---|---|---|---|---|
| `id` | `UUID` | NO | `gen_random_uuid()` | **PK** |
| `organization_id` | `UUID` | NO | — | Part of composite FKs |
| `membership_id` | `UUID` | NO | — | **Composite FK** `(membership_id, organization_id)` -> `hospital_memberships(id, organization_id)` |
| `branch_id` | `UUID` | NO | — | **Composite FK** `(branch_id, organization_id)` -> `hospital_branches(id, organization_id)` |
| `department_id` | `UUID` | YES | `NULL` | **Composite FK** `(department_id, branch_id, organization_id)` -> `departments(id, branch_id, organization_id)` |
| `is_primary_branch` | `BOOLEAN` | NO | `FALSE` | |
| `status` | `VARCHAR(20)` | NO | `'active'` | `CHECK (status IN ('active','inactive','suspended'))` |
| `assigned_from` | `DATE` | NO | `CURRENT_DATE` | |
| `assigned_to` | `DATE` | YES | `NULL` | `CHECK (assigned_to IS NULL OR assigned_to >= assigned_from)` |
| `assigned_by_membership_id` | `UUID` | YES | `NULL` | **Composite FK** `(assigned_by_membership_id, organization_id)` -> `hospital_memberships(id, organization_id)` |
| `created_at` | `TIMESTAMPTZ` | NO | `now()` | |
| `updated_at` | `TIMESTAMPTZ` | NO | `now()` | |

- **Unique Constraints:** `uq_staff_branch_id_org_branch (id, organization_id, branch_id)`, `uq_staff_branch_unique (membership_id, branch_id)`.

### 21. `staff_schedules`
**Purpose:** Recurring shift schedules for assigned staff members.

| Column | Type | Nullable | Default | Constraints / Notes |
|---|---|---|---|---|
| `id` | `UUID` | NO | `gen_random_uuid()` | **PK** |
| `organization_id` | `UUID` | NO | — | Part of composite FK |
| `branch_id` | `UUID` | NO | — | Part of composite FK |
| `staff_branch_assignment_id` | `UUID` | NO | — | **Composite FK** `(staff_branch_assignment_id, organization_id, branch_id)` -> `staff_branch_assignments(id, organization_id, branch_id)` |
| `shift_name` | `VARCHAR(60)` | YES | `NULL` | |
| `day_of_week` | `SMALLINT` | NO | — | `CHECK (day_of_week BETWEEN 0 AND 6)` |
| `start_time` | `TIME` | NO | — | |
| `end_time` | `TIME` | NO | — | |
| `is_active` | `BOOLEAN` | NO | `TRUE` | |
| `effective_from` | `DATE` | NO | `CURRENT_DATE` | |
| `effective_to` | `DATE` | YES | `NULL` | |
| `created_at` | `TIMESTAMPTZ` | NO | `now()` | |
| `updated_at` | `TIMESTAMPTZ` | NO | `now()` | |

### 22. `staff_attendance`
**Purpose:** Daily check-in/check-out attendance records for branch staff.

| Column | Type | Nullable | Default | Constraints / Notes |
|---|---|---|---|---|
| `id` | `UUID` | NO | `gen_random_uuid()` | **PK** |
| `organization_id` | `UUID` | NO | — | Part of composite FKs |
| `branch_id` | `UUID` | NO | — | Part of composite FK |
| `staff_branch_assignment_id` | `UUID` | NO | — | **Composite FK** `(staff_branch_assignment_id, organization_id, branch_id)` -> `staff_branch_assignments(id, organization_id, branch_id)` |
| `attendance_date` | `DATE` | NO | — | **UNIQUE** with `staff_branch_assignment_id` |
| `check_in_at` | `TIMESTAMPTZ` | YES | `NULL` | |
| `check_out_at` | `TIMESTAMPTZ` | YES | `NULL` | `CHECK (check_out_at IS NULL OR check_in_at IS NULL OR check_out_at >= check_in_at)` |
| `status` | `VARCHAR(20)` | NO | `'present'` | `CHECK (status IN ('present','absent','late','on_leave','half_day'))` |
| `recorded_by_membership_id` | `UUID` | YES | `NULL` | **Composite FK** `(recorded_by_membership_id, organization_id)` -> `hospital_memberships(id, organization_id)` |
| `notes` | `TEXT` | YES | `NULL` | |
| `created_at` | `TIMESTAMPTZ` | NO | `now()` | |
| `updated_at` | `TIMESTAMPTZ` | NO | `now()` | |

---

## Module E: Patient Management (5 Tables)

### 23. `hospital_patients`
**Purpose:** Organization-specific patient registration linking a global `patient_profiles` user to a specific hospital.

| Column | Type | Nullable | Default | Constraints / Notes |
|---|---|---|---|---|
| `id` | `UUID` | NO | `gen_random_uuid()` | **PK** |
| `organization_id` | `UUID` | NO | — | **FK** -> `hospital_organizations.id` |
| `patient_user_id` | `UUID` | NO | — | **FK** -> `patient_profiles.user_id` |
| `primary_branch_id` | `UUID` | YES | `NULL` | **Composite FK** `(primary_branch_id, organization_id)` -> `hospital_branches(id, organization_id)` |
| `hospital_mrn` | `VARCHAR(60)` | NO | — | Medical Record Number; **UNIQUE** with `organization_id` |
| `registration_status` | `VARCHAR(20)` | NO | `'active'` | `CHECK (registration_status IN ('active','inactive','deceased','transferred'))` |
| `registered_at` | `TIMESTAMPTZ` | NO | `now()` | |
| `registered_by_membership_id` | `UUID` | YES | `NULL` | **Composite FK** `(registered_by_membership_id, organization_id)` -> `hospital_memberships(id, organization_id)` |
| `created_at` | `TIMESTAMPTZ` | NO | `now()` | |
| `updated_at` | `TIMESTAMPTZ` | NO | `now()` | |

- **Unique Constraints:** `uq_hosp_patient_id_org (id, organization_id)`, `uq_hosp_patient_org_user (organization_id, patient_user_id)`, `uq_hosp_patient_org_mrn (organization_id, hospital_mrn)`.

### 24. `patient_contacts`
**Purpose:** Emergency and next-of-kin contacts for a hospital-registered patient.

| Column | Type | Nullable | Default | Constraints / Notes |
|---|---|---|---|---|
| `id` | `UUID` | NO | `gen_random_uuid()` | **PK** |
| `organization_id` | `UUID` | NO | — | Part of composite FK |
| `hospital_patient_id` | `UUID` | NO | — | **Composite FK** `(hospital_patient_id, organization_id)` -> `hospital_patients(id, organization_id)` |
| `contact_name` | `VARCHAR(200)` | NO | — | |
| `relationship` | `VARCHAR(50)` | NO | — | |
| `phone` | `VARCHAR(30)` | NO | — | |
| `email` | `VARCHAR(255)` | YES | `NULL` | |
| `is_emergency_contact` | `BOOLEAN` | NO | `TRUE` | |
| `is_primary` | `BOOLEAN` | NO | `FALSE` | |
| `created_at` | `TIMESTAMPTZ` | NO | `now()` | |
| `updated_at` | `TIMESTAMPTZ` | NO | `now()` | |

### 25. `patient_allergies`
**Purpose:** Recorded allergies and adverse reactions for a hospital patient.

| Column | Type | Nullable | Default | Constraints / Notes |
|---|---|---|---|---|
| `id` | `UUID` | NO | `gen_random_uuid()` | **PK** |
| `organization_id` | `UUID` | NO | — | Part of composite FKs |
| `hospital_patient_id` | `UUID` | NO | — | **Composite FK** `(hospital_patient_id, organization_id)` -> `hospital_patients(id, organization_id)` |
| `allergen` | `VARCHAR(200)` | NO | — | |
| `allergen_type` | `VARCHAR(40)` | NO | `'medication'` | `CHECK (allergen_type IN ('medication','food','environmental','biologic','other'))` |
| `reaction` | `TEXT` | YES | `NULL` | |
| `severity` | `VARCHAR(20)` | NO | `'moderate'` | `CHECK (severity IN ('mild','moderate','severe','life_threatening'))` |
| `status` | `VARCHAR(20)` | NO | `'active'` | `CHECK (status IN ('active','resolved','entered_in_error'))` |
| `recorded_by_membership_id` | `UUID` | YES | `NULL` | **Composite FK** `(recorded_by_membership_id, organization_id)` -> `hospital_memberships(id, organization_id)` |
| `recorded_at` | `TIMESTAMPTZ` | NO | `now()` | |
| `updated_at` | `TIMESTAMPTZ` | NO | `now()` | |

### 26. `patient_conditions`
**Purpose:** Chronic or historical medical conditions tracked at the hospital level.

| Column | Type | Nullable | Default | Constraints / Notes |
|---|---|---|---|---|
| `id` | `UUID` | NO | `gen_random_uuid()` | **PK** |
| `organization_id` | `UUID` | NO | — | Part of composite FKs |
| `hospital_patient_id` | `UUID` | NO | — | **Composite FK** `(hospital_patient_id, organization_id)` -> `hospital_patients(id, organization_id)` |
| `condition_name` | `VARCHAR(255)` | NO | — | |
| `icd10_code` | `VARCHAR(20)` | YES | `NULL` | |
| `clinical_status` | `VARCHAR(20)` | NO | `'active'` | `CHECK (clinical_status IN ('active','recurrence','relapse','inactive','remission','resolved'))` |
| `onset_date` | `DATE` | YES | `NULL` | |
| `resolved_date` | `DATE` | YES | `NULL` | `CHECK (resolved_date IS NULL OR onset_date IS NULL OR resolved_date >= onset_date)` |
| `notes` | `TEXT` | YES | `NULL` | |
| `recorded_by_membership_id` | `UUID` | YES | `NULL` | **Composite FK** `(recorded_by_membership_id, organization_id)` -> `hospital_memberships(id, organization_id)` |
| `recorded_at` | `TIMESTAMPTZ` | NO | `now()` | |
| `updated_at` | `TIMESTAMPTZ` | NO | `now()` | |

### 27. `patient_consents`
**Purpose:** Explicit, auditable patient consent grants for clinical access, AI analysis, IoT monitoring, and sharing (Correction #6).

| Column | Type | Nullable | Default | Constraints / Notes |
|---|---|---|---|---|
| `id` | `UUID` | NO | `gen_random_uuid()` | **PK** |
| `organization_id` | `UUID` | NO | — | Part of composite FKs |
| `hospital_patient_id` | `UUID` | NO | — | **Composite FK** `(hospital_patient_id, organization_id)` -> `hospital_patients(id, organization_id)` |
| `granted_to_membership_id` | `UUID` | YES | `NULL` | **Composite FK** `(granted_to_membership_id, organization_id)` -> `hospital_memberships(id, organization_id)` |
| `granted_to_role` | `VARCHAR(50)` | YES | `NULL` | e.g., `'care_team'`, `'ai_pipeline'` when not targeting a single user |
| `purpose` | `VARCHAR(40)` | NO | — | `CHECK (purpose IN ('treatment','ai_analysis','iot_monitoring','research','data_sharing'))` |
| `scope` | `VARCHAR(40)` | NO | — | `CHECK (scope IN ('full_record','appointments_only','clinical_summary','iot_data','lab_reports'))` |
| `status` | `VARCHAR(20)` | NO | `'active'` | `CHECK (status IN ('active','revoked','expired'))` |
| `effective_from` | `TIMESTAMPTZ` | NO | `now()` | |
| `effective_to` | `TIMESTAMPTZ` | YES | `NULL` | `CHECK (effective_to IS NULL OR effective_to > effective_from)` |
| `revoked_at` | `TIMESTAMPTZ` | YES | `NULL` | |
| `revoked_reason` | `TEXT` | YES | `NULL` | |
| `granted_by_user_id` | `UUID` | NO | — | **FK** -> `users.id` |
| `created_at` | `TIMESTAMPTZ` | NO | `now()` | |
| `updated_at` | `TIMESTAMPTZ` | NO | `now()` | |

---

## Module F: Appointments and Clinical Records (10 Tables)

### 28. `appointment_requests`
**Purpose:** Patient-initiated or referral-initiated appointment requests prior to scheduling.

| Column | Type | Nullable | Default | Constraints / Notes |
|---|---|---|---|---|
| `id` | `UUID` | NO | `gen_random_uuid()` | **PK** |
| `organization_id` | `UUID` | NO | — | Part of composite FKs |
| `branch_id` | `UUID` | NO | — | **Composite FK** `(branch_id, organization_id)` -> `hospital_branches(id, organization_id)` |
| `hospital_patient_id` | `UUID` | NO | — | **Composite FK** `(hospital_patient_id, organization_id)` -> `hospital_patients(id, organization_id)` |
| `preferred_doctor_membership_id` | `UUID` | YES | `NULL` | **Composite FK** `(preferred_doctor_membership_id, organization_id)` -> `hospital_memberships(id, organization_id)` |
| `department_id` | `UUID` | YES | `NULL` | **Composite FK** `(department_id, branch_id, organization_id)` -> `departments(id, branch_id, organization_id)` |
| `requested_date` | `DATE` | NO | — | |
| `preferred_time_slot` | `VARCHAR(40)` | YES | `NULL` | |
| `reason` | `TEXT` | YES | `NULL` | |
| `urgency` | `VARCHAR(20)` | NO | `'routine'` | `CHECK (urgency IN ('routine','urgent','emergency'))` |
| `status` | `VARCHAR(20)` | NO | `'pending'` | `CHECK (status IN ('pending','approved','rejected','cancelled','converted'))` |
| `reviewed_by_membership_id` | `UUID` | YES | `NULL` | **Composite FK** `(reviewed_by_membership_id, organization_id)` |
| `reviewed_at` | `TIMESTAMPTZ` | YES | `NULL` | |
| `rejection_reason` | `TEXT` | YES | `NULL` | |
| `created_at` | `TIMESTAMPTZ` | NO | `now()` | |
| `updated_at` | `TIMESTAMPTZ` | NO | `now()` | |

- **Unique Constraints:** `uq_appt_req_id_org (id, organization_id)`.

### 29. `appointments`
**Purpose:** Confirmed clinical appointments linking patient, branch, department, and an authorized `doctor_branch_assignments` record (Corrections #3, #4).

| Column | Type | Nullable | Default | Constraints / Notes |
|---|---|---|---|---|
| `id` | `UUID` | NO | `gen_random_uuid()` | **PK** |
| `organization_id` | `UUID` | NO | — | Part of composite FKs |
| `branch_id` | `UUID` | NO | — | **Composite FK** `(branch_id, organization_id)` -> `hospital_branches(id, organization_id)` |
| `department_id` | `UUID` | YES | `NULL` | **Composite FK** `(department_id, branch_id, organization_id)` -> `departments(id, branch_id, organization_id)` |
| `hospital_patient_id` | `UUID` | NO | — | **Composite FK** `(hospital_patient_id, organization_id)` -> `hospital_patients(id, organization_id)` |
| `doctor_branch_assignment_id` | `UUID` | NO | — | **Composite FK** `(doctor_branch_assignment_id, organization_id, branch_id)` -> `doctor_branch_assignments(id, organization_id, branch_id)` |
| `appointment_request_id` | `UUID` | YES | `NULL` | **Composite FK** `(appointment_request_id, organization_id)` -> `appointment_requests(id, organization_id)` |
| `scheduled_start` | `TIMESTAMPTZ` | NO | — | |
| `scheduled_end` | `TIMESTAMPTZ` | NO | — | `CHECK (scheduled_end > scheduled_start)` |
| `appointment_type` | `VARCHAR(30)` | NO | `'in_person'` | `CHECK (appointment_type IN ('in_person','telehealth','follow_up','emergency'))` |
| `status` | `VARCHAR(20)` | NO | `'scheduled'` | `CHECK (status IN ('scheduled','confirmed','checked_in','in_progress','completed','cancelled','no_show'))` |
| `chief_complaint` | `TEXT` | YES | `NULL` | |
| `created_by_user_id` | `UUID` | NO | — | **FK** -> `users.id` |
| `created_at` | `TIMESTAMPTZ` | NO | `now()` | |
| `updated_at` | `TIMESTAMPTZ` | NO | `now()` | |

- **Unique Constraints:** `uq_appt_id_org (id, organization_id)`.

### 30. `appointment_status_history`
**Purpose:** Strictly append-only audit trail of appointment state transitions.

| Column | Type | Nullable | Default | Constraints / Notes |
|---|---|---|---|---|
| `id` | `UUID` | NO | `gen_random_uuid()` | **PK** |
| `organization_id` | `UUID` | NO | — | Part of composite FK |
| `appointment_id` | `UUID` | NO | — | **Composite FK** `(appointment_id, organization_id)` -> `appointments(id, organization_id)` |
| `from_status` | `VARCHAR(20)` | YES | `NULL` | |
| `to_status` | `VARCHAR(20)` | NO | — | |
| `changed_by_user_id` | `UUID` | NO | — | **FK** -> `users.id` |
| `change_reason` | `TEXT` | YES | `NULL` | |
| `changed_at` | `TIMESTAMPTZ` | NO | `now()` | |

### 31. `patient_care_team` *(New — Architectural Correction #5)*
**Purpose:** Explicit care-relationship table governing which doctors have authorized clinical access to a patient's records beyond single appointments (e.g., primary care, specialist referral, IoT monitoring).

| Column | Type | Nullable | Default | Constraints / Notes |
|---|---|---|---|---|
| `id` | `UUID` | NO | `gen_random_uuid()` | **PK** |
| `organization_id` | `UUID` | NO | — | Part of composite FKs |
| `branch_id` | `UUID` | NO | — | Part of composite FK |
| `hospital_patient_id` | `UUID` | NO | — | **Composite FK** `(hospital_patient_id, organization_id)` -> `hospital_patients(id, organization_id)` |
| `doctor_branch_assignment_id` | `UUID` | NO | — | **Composite FK** `(doctor_branch_assignment_id, organization_id, branch_id)` -> `doctor_branch_assignments(id, organization_id, branch_id)` |
| `care_role` | `VARCHAR(40)` | NO | — | `CHECK (care_role IN ('primary_physician','consulting_specialist','attending_doctor','iot_reviewer'))` |
| `status` | `VARCHAR(20)` | NO | `'active'` | `CHECK (status IN ('active','ended'))` |
| `assigned_from` | `TIMESTAMPTZ` | NO | `now()` | |
| `assigned_to` | `TIMESTAMPTZ` | YES | `NULL` | |
| `assigned_by_membership_id` | `UUID` | YES | `NULL` | **Composite FK** `(assigned_by_membership_id, organization_id)` |
| `source_appointment_id` | `UUID` | YES | `NULL` | **Composite FK** `(source_appointment_id, organization_id)` -> `appointments(id, organization_id)` |
| `created_at` | `TIMESTAMPTZ` | NO | `now()` | |
| `updated_at` | `TIMESTAMPTZ` | NO | `now()` | |

- **Indexes:** Partial unique `uq_care_team_active (hospital_patient_id, doctor_branch_assignment_id, care_role) WHERE status = 'active'`.

### 32. `medical_records`
**Purpose:** Append-only, versioned clinical encounters and notes (Correction #14). Edits create a new row with incremented `record_version` and `previous_version_id`.

| Column | Type | Nullable | Default | Constraints / Notes |
|---|---|---|---|---|
| `id` | `UUID` | NO | `gen_random_uuid()` | **PK** |
| `organization_id` | `UUID` | NO | — | Part of composite FKs |
| `branch_id` | `UUID` | NO | — | **Composite FK** `(branch_id, organization_id)` -> `hospital_branches(id, organization_id)` |
| `hospital_patient_id` | `UUID` | NO | — | **Composite FK** `(hospital_patient_id, organization_id)` -> `hospital_patients(id, organization_id)` |
| `appointment_id` | `UUID` | YES | `NULL` | **Composite FK** `(appointment_id, organization_id)` -> `appointments(id, organization_id)` |
| `author_membership_id` | `UUID` | NO | — | **Composite FK** `(author_membership_id, organization_id)` -> `hospital_memberships(id, organization_id)` |
| `record_type` | `VARCHAR(40)` | NO | — | `CHECK (record_type IN ('consultation_note','progress_note','discharge_summary','vitals_entry','clinical_assessment'))` |
| `record_version` | `INTEGER` | NO | `1` | `CHECK (record_version >= 1)` |
| `previous_version_id` | `UUID` | YES | `NULL` | **FK** -> `medical_records.id` |
| `is_current` | `BOOLEAN` | NO | `TRUE` | |
| `chief_complaint` | `TEXT` | YES | `NULL` | |
| `clinical_notes` | `TEXT` | YES | `NULL` | |
| `vitals` | `JSONB` | YES | `NULL` | Structured vitals snapshot (BP, HR, temp, SpO2, weight) |
| `recorded_at` | `TIMESTAMPTZ` | NO | `now()` | |
| `superseded_at` | `TIMESTAMPTZ` | YES | `NULL` | |
| `superseded_by_membership_id` | `UUID` | YES | `NULL` | **Composite FK** `(superseded_by_membership_id, organization_id)` |
| `created_at` | `TIMESTAMPTZ` | NO | `now()` | |

- **Unique Constraints:** `uq_med_rec_id_org (id, organization_id)`.

### 33. `diagnoses`
**Purpose:** Clinician-confirmed or working diagnoses linked to a `medical_records` entry. Strictly separate from `predictions` (Correction #13).

| Column | Type | Nullable | Default | Constraints / Notes |
|---|---|---|---|---|
| `id` | `UUID` | NO | `gen_random_uuid()` | **PK** |
| `organization_id` | `UUID` | NO | — | Part of composite FKs |
| `hospital_patient_id` | `UUID` | NO | — | **Composite FK** `(hospital_patient_id, organization_id)` -> `hospital_patients(id, organization_id)` |
| `medical_record_id` | `UUID` | NO | — | **Composite FK** `(medical_record_id, organization_id)` -> `medical_records(id, organization_id)` |
| `diagnosed_by_membership_id` | `UUID` | NO | — | **Composite FK** `(diagnosed_by_membership_id, organization_id)` -> `hospital_memberships(id, organization_id)` |
| `icd10_code` | `VARCHAR(20)` | YES | `NULL` | |
| `diagnosis_name` | `VARCHAR(255)` | NO | — | |
| `diagnosis_type` | `VARCHAR(20)` | NO | `'primary'` | `CHECK (diagnosis_type IN ('primary','secondary','differential','provisional'))` |
| `certainty` | `VARCHAR(20)` | NO | `'confirmed'` | `CHECK (certainty IN ('confirmed','working','ruled_out'))` |
| `clinical_notes` | `TEXT` | YES | `NULL` | |
| `ai_prediction_id` | `UUID` | YES | `NULL` | **Composite FK** `(ai_prediction_id, organization_id)` -> `predictions(id, organization_id)` (manual clinician reference only) |
| `diagnosed_at` | `TIMESTAMPTZ` | NO | `now()` | |
| `created_at` | `TIMESTAMPTZ` | NO | `now()` | |

### 34. `prescriptions`
**Purpose:** Medication prescription header issued by an authorized doctor.

| Column | Type | Nullable | Default | Constraints / Notes |
|---|---|---|---|---|
| `id` | `UUID` | NO | `gen_random_uuid()` | **PK** |
| `organization_id` | `UUID` | NO | — | Part of composite FKs |
| `branch_id` | `UUID` | NO | — | **Composite FK** `(branch_id, organization_id)` -> `hospital_branches(id, organization_id)` |
| `hospital_patient_id` | `UUID` | NO | — | **Composite FK** `(hospital_patient_id, organization_id)` -> `hospital_patients(id, organization_id)` |
| `medical_record_id` | `UUID` | YES | `NULL` | **Composite FK** `(medical_record_id, organization_id)` -> `medical_records(id, organization_id)` |
| `prescribed_by_membership_id` | `UUID` | NO | — | **Composite FK** `(prescribed_by_membership_id, organization_id)` -> `hospital_memberships(id, organization_id)` |
| `prescription_number` | `VARCHAR(60)` | NO | — | **UNIQUE** with `organization_id` |
| `status` | `VARCHAR(20)` | NO | `'active'` | `CHECK (status IN ('draft','active','dispensed','completed','cancelled'))` |
| `valid_until` | `DATE` | YES | `NULL` | |
| `notes` | `TEXT` | YES | `NULL` | |
| `prescribed_at` | `TIMESTAMPTZ` | NO | `now()` | |
| `created_at` | `TIMESTAMPTZ` | NO | `now()` | |
| `updated_at` | `TIMESTAMPTZ` | NO | `now()` | |

- **Unique Constraints:** `uq_rx_id_org (id, organization_id)`, `uq_rx_org_number (organization_id, prescription_number)`.

### 35. `prescription_items`
**Purpose:** Individual medication line items belonging to a `prescriptions` header.

| Column | Type | Nullable | Default | Constraints / Notes |
|---|---|---|---|---|
| `id` | `UUID` | NO | `gen_random_uuid()` | **PK** |
| `organization_id` | `UUID` | NO | — | Part of composite FK |
| `prescription_id` | `UUID` | NO | — | **Composite FK** `(prescription_id, organization_id)` -> `prescriptions(id, organization_id)` (`ON DELETE CASCADE`) |
| `medication_name` | `VARCHAR(200)` | NO | — | |
| `generic_name` | `VARCHAR(200)` | YES | `NULL` | |
| `dosage` | `VARCHAR(80)` | NO | — | |
| `frequency` | `VARCHAR(100)` | NO | — | |
| `route` | `VARCHAR(50)` | YES | `NULL` | e.g., `oral`, `IV`, `topical` |
| `duration_days` | `INTEGER` | YES | `NULL` | `CHECK (duration_days IS NULL OR duration_days > 0)` |
| `quantity` | `NUMERIC(10,2)` | YES | `NULL` | `CHECK (quantity IS NULL OR quantity > 0)` |
| `instructions` | `TEXT` | YES | `NULL` | |
| `created_at` | `TIMESTAMPTZ` | NO | `now()` | |

### 36. `lab_orders`
**Purpose:** Diagnostic laboratory test orders placed for a patient.

| Column | Type | Nullable | Default | Constraints / Notes |
|---|---|---|---|---|
| `id` | `UUID` | NO | `gen_random_uuid()` | **PK** |
| `organization_id` | `UUID` | NO | — | Part of composite FKs |
| `branch_id` | `UUID` | NO | — | **Composite FK** `(branch_id, organization_id)` -> `hospital_branches(id, organization_id)` |
| `hospital_patient_id` | `UUID` | NO | — | **Composite FK** `(hospital_patient_id, organization_id)` -> `hospital_patients(id, organization_id)` |
| `medical_record_id` | `UUID` | YES | `NULL` | **Composite FK** `(medical_record_id, organization_id)` -> `medical_records(id, organization_id)` |
| `ordered_by_membership_id` | `UUID` | NO | — | **Composite FK** `(ordered_by_membership_id, organization_id)` -> `hospital_memberships(id, organization_id)` |
| `order_number` | `VARCHAR(60)` | NO | — | **UNIQUE** with `organization_id` |
| `test_name` | `VARCHAR(200)` | NO | — | |
| `test_code` | `VARCHAR(50)` | YES | `NULL` | LOINC or internal lab code |
| `priority` | `VARCHAR(20)` | NO | `'routine'` | `CHECK (priority IN ('routine','urgent','stat'))` |
| `status` | `VARCHAR(20)` | NO | `'ordered'` | `CHECK (status IN ('ordered','sample_collected','in_progress','completed','cancelled'))` |
| `clinical_indication` | `TEXT` | YES | `NULL` | |
| `ordered_at` | `TIMESTAMPTZ` | NO | `now()` | |
| `created_at` | `TIMESTAMPTZ` | NO | `now()` | |
| `updated_at` | `TIMESTAMPTZ` | NO | `now()` | |

- **Unique Constraints:** `uq_lab_order_id_org (id, organization_id)`, `uq_lab_order_org_number (organization_id, order_number)`.

### 37. `lab_reports`
**Purpose:** Versioned laboratory test results and Supabase Storage file references for a `lab_orders` row.

| Column | Type | Nullable | Default | Constraints / Notes |
|---|---|---|---|---|
| `id` | `UUID` | NO | `gen_random_uuid()` | **PK** |
| `organization_id` | `UUID` | NO | — | Part of composite FKs |
| `lab_order_id` | `UUID` | NO | — | **Composite FK** `(lab_order_id, organization_id)` -> `lab_orders(id, organization_id)` |
| `hospital_patient_id` | `UUID` | NO | — | **Composite FK** `(hospital_patient_id, organization_id)` -> `hospital_patients(id, organization_id)` |
| `uploaded_by_membership_id` | `UUID` | NO | — | **Composite FK** `(uploaded_by_membership_id, organization_id)` -> `hospital_memberships(id, organization_id)` |
| `verified_by_membership_id` | `UUID` | YES | `NULL` | **Composite FK** `(verified_by_membership_id, organization_id)` |
| `report_version` | `INTEGER` | NO | `1` | `CHECK (report_version >= 1)` |
| `previous_version_id` | `UUID` | YES | `NULL` | **FK** -> `lab_reports.id` |
| `is_current` | `BOOLEAN` | NO | `TRUE` | |
| `result_summary` | `TEXT` | YES | `NULL` | |
| `structured_results` | `JSONB` | YES | `NULL` | Array/map of analytes, values, units, reference ranges |
| `abnormal_flag` | `BOOLEAN` | NO | `FALSE` | |
| `file_metadata_id` | `UUID` | YES | `NULL` | **FK** -> `file_metadata.id` |
| `reported_at` | `TIMESTAMPTZ` | NO | `now()` | |
| `verified_at` | `TIMESTAMPTZ` | YES | `NULL` | |
| `created_at` | `TIMESTAMPTZ` | NO | `now()` | |

---

## Module G: IoT and Device Management (4 Tables)

### 38. `iot_devices`
**Purpose:** Inventory of medical IoT devices registered to a hospital organization (Correction #8).

| Column | Type | Nullable | Default | Constraints / Notes |
|---|---|---|---|---|
| `id` | `UUID` | NO | `gen_random_uuid()` | **PK** |
| `organization_id` | `UUID` | NO | — | **FK** -> `hospital_organizations.id` |
| `branch_id` | `UUID` | YES | `NULL` | **Composite FK** `(branch_id, organization_id)` -> `hospital_branches(id, organization_id)` |
| `device_identifier` | `VARCHAR(120)` | NO | — | Serial/MAC; **UNIQUE** with `organization_id` |
| `device_type` | `VARCHAR(40)` | NO | — | `CHECK (device_type IN ('pulse_oximeter','ecg_monitor','bp_monitor','glucometer','thermometer','wearable_multi','other'))` |
| `manufacturer` | `VARCHAR(120)` | YES | `NULL` | |
| `model_name` | `VARCHAR(120)` | YES | `NULL` | |
| `firmware_version` | `VARCHAR(60)` | YES | `NULL` | |
| `status` | `VARCHAR(20)` | NO | `'active'` | `CHECK (status IN ('active','inactive','maintenance','retired'))` |
| `last_seen_at` | `TIMESTAMPTZ` | YES | `NULL` | |
| `registered_by_membership_id` | `UUID` | YES | `NULL` | **Composite FK** `(registered_by_membership_id, organization_id)` |
| `created_at` | `TIMESTAMPTZ` | NO | `now()` | |
| `updated_at` | `TIMESTAMPTZ` | NO | `now()` | |

- **Unique Constraints:** `uq_iot_device_id_org (id, organization_id)`, `uq_iot_device_org_ident (organization_id, device_identifier)`.

### 39. `device_patient_assignments`
**Purpose:** Temporal, non-overlapping assignment history linking IoT devices to patients (Correction #11).

| Column | Type | Nullable | Default | Constraints / Notes |
|---|---|---|---|---|
| `id` | `UUID` | NO | `gen_random_uuid()` | **PK** |
| `organization_id` | `UUID` | NO | — | Part of composite FKs |
| `iot_device_id` | `UUID` | NO | — | **Composite FK** `(iot_device_id, organization_id)` -> `iot_devices(id, organization_id)` |
| `hospital_patient_id` | `UUID` | NO | — | **Composite FK** `(hospital_patient_id, organization_id)` -> `hospital_patients(id, organization_id)` |
| `assigned_by_membership_id` | `UUID` | YES | `NULL` | **Composite FK** `(assigned_by_membership_id, organization_id)` |
| `assigned_at` | `TIMESTAMPTZ` | NO | `now()` | |
| `unassigned_at` | `TIMESTAMPTZ` | YES | `NULL` | `CHECK (unassigned_at IS NULL OR unassigned_at > assigned_at)` |
| `is_active` | `BOOLEAN` | NO | `TRUE` | `CHECK ((is_active = TRUE AND unassigned_at IS NULL) OR (is_active = FALSE AND unassigned_at IS NOT NULL))` |
| `assignment_notes` | `TEXT` | YES | `NULL` | |
| `created_at` | `TIMESTAMPTZ` | NO | `now()` | |

- **Constraints:** Partial unique `uq_device_single_active (iot_device_id) WHERE is_active = TRUE`; GiST exclusion `excl_device_assignment_overlap EXCLUDE USING gist (iot_device_id WITH =, tstzrange(assigned_at, COALESCE(unassigned_at, 'infinity')) WITH &&)`.

### 40. `iot_readings`
**Purpose:** Durable, idempotent time-series physiological readings ingested from IoT devices / Redis workers (Corrections #9, #10).

| Column | Type | Nullable | Default | Constraints / Notes |
|---|---|---|---|---|
| `id` | `UUID` | NO | `gen_random_uuid()` | **PK** |
| `organization_id` | `UUID` | NO | — | Part of composite FKs |
| `iot_device_id` | `UUID` | NO | — | **Composite FK** `(iot_device_id, organization_id)` -> `iot_devices(id, organization_id)` |
| `hospital_patient_id` | `UUID` | NO | — | **Composite FK** `(hospital_patient_id, organization_id)` -> `hospital_patients(id, organization_id)` |
| `device_event_id` | `VARCHAR(128)` | NO | — | Idempotency key from device/edge |
| `sequence_number` | `BIGINT` | YES | `NULL` | Monotonic per-device counter |
| `metric_type` | `VARCHAR(40)` | NO | — | e.g., `heart_rate`, `spo2`, `systolic_bp`, `diastolic_bp`, `blood_glucose`, `body_temp` |
| `metric_value` | `NUMERIC(12,4)` | NO | — | Exact clinical measurement |
| `unit` | `VARCHAR(20)` | NO | — | e.g., `bpm`, `%`, `mmHg`, `mg/dL`, `C` |
| `quality_score` | `NUMERIC(5,2)` | YES | `NULL` | `CHECK (quality_score IS NULL OR (quality_score >= 0 AND quality_score <= 100))` |
| `raw_payload` | `JSONB` | YES | `NULL` | |
| `recorded_at` | `TIMESTAMPTZ` | NO | — | Device measurement timestamp |
| `ingested_at` | `TIMESTAMPTZ` | NO | `now()` | Server persistence timestamp |

- **Unique Constraints:** `uq_iot_reading_idempotent (organization_id, iot_device_id, device_event_id)`.

### 41. `iot_measurement_summaries`
**Purpose:** Pre-aggregated windowed statistics (hourly/daily/weekly) for fast dashboards and AI feature input.

| Column | Type | Nullable | Default | Constraints / Notes |
|---|---|---|---|---|
| `id` | `UUID` | NO | `gen_random_uuid()` | **PK** |
| `organization_id` | `UUID` | NO | — | Part of composite FKs |
| `hospital_patient_id` | `UUID` | NO | — | **Composite FK** `(hospital_patient_id, organization_id)` -> `hospital_patients(id, organization_id)` |
| `iot_device_id` | `UUID` | YES | `NULL` | **Composite FK** `(iot_device_id, organization_id)` -> `iot_devices(id, organization_id)` |
| `metric_type` | `VARCHAR(40)` | NO | — | |
| `window_type` | `VARCHAR(20)` | NO | — | `CHECK (window_type IN ('hourly','daily','weekly'))` |
| `window_start` | `TIMESTAMPTZ` | NO | — | |
| `window_end` | `TIMESTAMPTZ` | NO | — | `CHECK (window_end > window_start)` |
| `sample_count` | `INTEGER` | NO | — | `CHECK (sample_count >= 0)` |
| `min_value` | `NUMERIC(12,4)` | YES | `NULL` | |
| `max_value` | `NUMERIC(12,4)` | YES | `NULL` | |
| `avg_value` | `NUMERIC(12,4)` | YES | `NULL` | |
| `std_dev` | `NUMERIC(12,4)` | YES | `NULL` | |
| `anomaly_count` | `INTEGER` | NO | `0` | `CHECK (anomaly_count >= 0)` |
| `computed_at` | `TIMESTAMPTZ` | NO | `now()` | |

- **Unique Constraints:** `uq_iot_summary_window (organization_id, hospital_patient_id, metric_type, window_type, window_start)`.

---

## Module H: AI / ML Management (4 Tables)

### 42. `ai_models`
**Purpose:** Platform-wide registry of AI/ML clinical decision-support models.

| Column | Type | Nullable | Default | Constraints / Notes |
|---|---|---|---|---|
| `id` | `UUID` | NO | `gen_random_uuid()` | **PK** |
| `model_code` | `VARCHAR(80)` | NO | — | **UNIQUE** |
| `name` | `VARCHAR(200)` | NO | — | |
| `clinical_domain` | `VARCHAR(80)` | NO | — | e.g., `cardiology`, `diabetes`, `sepsis_triage` |
| `task_type` | `VARCHAR(40)` | NO | — | `CHECK (task_type IN ('risk_scoring','anomaly_detection','triage','readmission_prediction'))` |
| `description` | `TEXT` | YES | `NULL` | |
| `is_active` | `BOOLEAN` | NO | `TRUE` | |
| `created_at` | `TIMESTAMPTZ` | NO | `now()` | |
| `updated_at` | `TIMESTAMPTZ` | NO | `now()` | |

### 43. `model_versions`
**Purpose:** Immutable versioned artifacts (PyTorch/ONNX) and validation metrics for an `ai_models` entry.

| Column | Type | Nullable | Default | Constraints / Notes |
|---|---|---|---|---|
| `id` | `UUID` | NO | `gen_random_uuid()` | **PK** |
| `ai_model_id` | `UUID` | NO | — | **FK** -> `ai_models.id` (`ON DELETE RESTRICT`) |
| `version_tag` | `VARCHAR(50)` | NO | — | **UNIQUE** with `ai_model_id` |
| `framework` | `VARCHAR(30)` | NO | `'pytorch'` | `CHECK (framework IN ('pytorch','onnx','scikit_learn','other'))` |
| `artifact_uri` | `TEXT` | NO | — | Storage URI / model registry path |
| `training_dataset_summary` | `TEXT` | YES | `NULL` | |
| `metrics` | `JSONB` | YES | `NULL` | AUROC, F1, sensitivity, specificity |
| `status` | `VARCHAR(20)` | NO | `'staging'` | `CHECK (status IN ('staging','validated','production','deprecated','retired'))` |
| `approved_by_user_id` | `UUID` | YES | `NULL` | **FK** -> `users.id` |
| `deployed_at` | `TIMESTAMPTZ` | YES | `NULL` | |
| `created_at` | `TIMESTAMPTZ` | NO | `now()` | |

### 44. `predictions`
**Purpose:** Immutable AI risk assessments with full input provenance. Never auto-promotes to `diagnoses` (Correction #13).

| Column | Type | Nullable | Default | Constraints / Notes |
|---|---|---|---|---|
| `id` | `UUID` | NO | `gen_random_uuid()` | **PK** |
| `organization_id` | `UUID` | NO | — | Part of composite FKs |
| `hospital_patient_id` | `UUID` | NO | — | **Composite FK** `(hospital_patient_id, organization_id)` -> `hospital_patients(id, organization_id)` |
| `model_version_id` | `UUID` | NO | — | **FK** -> `model_versions.id` (`ON DELETE RESTRICT`) |
| `medical_record_id` | `UUID` | YES | `NULL` | **Composite FK** `(medical_record_id, organization_id)` -> `medical_records(id, organization_id)` |
| `iot_summary_id` | `UUID` | YES | `NULL` | **FK** -> `iot_measurement_summaries.id` |
| `prediction_type` | `VARCHAR(60)` | NO | — | |
| `result_payload` | `JSONB` | NO | — | Scores, feature attributions, risk factors |
| `risk_level` | `VARCHAR(20)` | NO | — | `CHECK (risk_level IN ('low','moderate','high','critical'))` |
| `confidence_score` | `NUMERIC(5,4)` | NO | — | `CHECK (confidence_score >= 0 AND confidence_score <= 1)` |
| `input_provenance` | `JSONB` | NO | — | Source IDs, feature hash, time window |
| `disclaimer_flag` | `BOOLEAN` | NO | `TRUE` | `CHECK (disclaimer_flag = TRUE)` (advisory only) |
| `generated_at` | `TIMESTAMPTZ` | NO | `now()` | |
| `created_at` | `TIMESTAMPTZ` | NO | `now()` | |

- **Unique Constraints:** `uq_prediction_id_org (id, organization_id)`.

### 45. `prediction_feedback`
**Purpose:** Clinician review and clinical utility feedback on AI `predictions`.

| Column | Type | Nullable | Default | Constraints / Notes |
|---|---|---|---|---|
| `id` | `UUID` | NO | `gen_random_uuid()` | **PK** |
| `organization_id` | `UUID` | NO | — | Part of composite FKs |
| `prediction_id` | `UUID` | NO | — | **Composite FK** `(prediction_id, organization_id)` -> `predictions(id, organization_id)` |
| `reviewer_membership_id` | `UUID` | NO | — | **Composite FK** `(reviewer_membership_id, organization_id)` -> `hospital_memberships(id, organization_id)` |
| `review_status` | `VARCHAR(30)` | NO | — | `CHECK (review_status IN ('acknowledged','clinically_useful','false_positive','false_negative','disagreed'))` |
| `clinical_comment` | `TEXT` | YES | `NULL` | |
| `reviewed_at` | `TIMESTAMPTZ` | NO | `now()` | |
| `created_at` | `TIMESTAMPTZ` | NO | `now()` | |

---

## Module I: Documents and Security (3 Tables)

### 46. `file_metadata`
**Purpose:** Metadata and secure object references for files stored in Supabase Storage (Correction #12).

| Column | Type | Nullable | Default | Constraints / Notes |
|---|---|---|---|---|
| `id` | `UUID` | NO | `gen_random_uuid()` | **PK** |
| `organization_id` | `UUID` | NO | — | **FK** -> `hospital_organizations.id` |
| `hospital_patient_id` | `UUID` | YES | `NULL` | **Composite FK** `(hospital_patient_id, organization_id)` -> `hospital_patients(id, organization_id)` |
| `uploaded_by_user_id` | `UUID` | NO | — | **FK** -> `users.id` |
| `storage_bucket` | `VARCHAR(100)` | NO | — | |
| `storage_path` | `TEXT` | NO | — | **UNIQUE** with `storage_bucket` |
| `original_filename` | `VARCHAR(255)` | NO | — | |
| `mime_type` | `VARCHAR(120)` | NO | — | |
| `file_size_bytes` | `BIGINT` | NO | — | `CHECK (file_size_bytes > 0)` |
| `checksum_sha256` | `CHAR(64)` | YES | `NULL` | |
| `document_category` | `VARCHAR(40)` | NO | — | `CHECK (document_category IN ('lab_report','imaging','prescription_scan','consent_form','doctor_credential','other'))` |
| `entity_type` | `VARCHAR(60)` | YES | `NULL` | Optional polymorphic link |
| `entity_id` | `UUID` | YES | `NULL` | |
| `is_deleted` | `BOOLEAN` | NO | `FALSE` | Soft-delete flag |
| `deleted_at` | `TIMESTAMPTZ` | YES | `NULL` | |
| `created_at` | `TIMESTAMPTZ` | NO | `now()` | |

### 47. `notifications`
**Purpose:** In-app notification inbox for users across platform and hospital events.

| Column | Type | Nullable | Default | Constraints / Notes |
|---|---|---|---|---|
| `id` | `UUID` | NO | `gen_random_uuid()` | **PK** |
| `organization_id` | `UUID` | YES | `NULL` | **FK** -> `hospital_organizations.id` (NULL for platform-wide) |
| `recipient_user_id` | `UUID` | NO | — | **FK** -> `users.id` (`ON DELETE CASCADE`) |
| `notification_type` | `VARCHAR(60)` | NO | — | e.g., `doctor_request_approved`, `appointment_confirmed`, `iot_alert` |
| `title` | `VARCHAR(200)` | NO | — | |
| `body` | `TEXT` | NO | — | |
| `related_entity_type` | `VARCHAR(60)` | YES | `NULL` | |
| `related_entity_id` | `UUID` | YES | `NULL` | |
| `is_read` | `BOOLEAN` | NO | `FALSE` | |
| `read_at` | `TIMESTAMPTZ` | YES | `NULL` | |
| `created_at` | `TIMESTAMPTZ` | NO | `now()` | |

### 48. `audit_logs`
**Purpose:** Immutable, sanitized security and clinical access audit trail (Correction #7). Never stores raw clinical PHI payloads.

| Column | Type | Nullable | Default | Constraints / Notes |
|---|---|---|---|---|
| `id` | `UUID` | NO | `gen_random_uuid()` | **PK** |
| `organization_id` | `UUID` | YES | `NULL` | **FK** -> `hospital_organizations.id` (NULL for platform events) |
| `actor_user_id` | `UUID` | NO | — | **FK** -> `users.id` |
| `actor_membership_id` | `UUID` | YES | `NULL` | **FK** -> `hospital_memberships.id` |
| `actor_role` | `VARCHAR(80)` | YES | `NULL` | Snapshot of role at event time |
| `action` | `VARCHAR(20)` | NO | — | `CHECK (action IN ('READ','CREATE','UPDATE','DELETE','APPROVE','REJECT','REVOKE','EXPORT','LOGIN'))` |
| `resource_type` | `VARCHAR(60)` | NO | — | e.g., `medical_records`, `lab_reports`, `patient_consents` |
| `resource_id` | `UUID` | YES | `NULL` | |
| `patient_id` | `UUID` | YES | `NULL` | **FK** -> `hospital_patients.id` (if patient-related) |
| `access_reason` | `VARCHAR(120)` | YES | `NULL` | e.g., `active_care_team`, `scheduled_appointment`, `patient_self_view` |
| `ip_address` | `INET` | YES | `NULL` | |
| `user_agent` | `TEXT` | YES | `NULL` | |
| `request_id` | `VARCHAR(100)` | YES | `NULL` | Correlation ID from FastAPI |
| `metadata` | `JSONB` | YES | `NULL` | Sanitized context only (changed field names, HTTP status)—NO PHI text |
| `created_at` | `TIMESTAMPTZ` | NO | `now()` | |
