# 01 — Healthcare AI Platform Database Architecture

## 1. Executive Summary

This document defines the complete PostgreSQL database architecture for the **multi-hospital Healthcare AI Platform**. The system is designed for a shared, multi-tenant PostgreSQL database (hosted on **Supabase**) accessed via **FastAPI** and **SQLAlchemy 2.0 (async)**, with schema evolution managed by **Alembic**, real-time IoT buffering via **Redis**, binary/document storage in **Supabase Storage**, and **PyTorch**-based AI/ML risk assessment pipelines.

The architecture enforces strict **hospital (organization) isolation**, **care-relationship-scoped clinical access**, **explicit patient consent**, **append-only clinical history**, **idempotent IoT ingestion**, and **Row-Level Security (RLS)**—while remaining clean, modular, and maintainable for a three-member student engineering team.

---

## 2. Technology Stack & Component Responsibilities

| Layer | Technology | Database / Data Responsibility |
|---|---|---|
| **Primary RDBMS** | PostgreSQL (Supabase) | System of record for identity, organizations, clinical records, consent, IoT readings/summaries, AI predictions, file metadata, and audit logs. Enforces integrity via composite FKs, constraints, and RLS. |
| **Authentication** | Supabase Auth (`auth.users`) | Manages credentials, password hashing, JWT issuance, MFA, and email verification. `public.users.id` mirrors `auth.users.id` (no duplicate password storage). |
| **ORM & Migrations** | SQLAlchemy 2.0 (async + `asyncpg`) & Alembic | Typed ORM models in `backend/app/models/` and dependency-ordered migrations in `backend/alembic/`. |
| **Cache & Stream Buffer** | Redis | **Temporary** buffering for high-frequency IoT telemetry, rate limiting, and session/RBAC caching. **Never** used as permanent medical storage. |
| **Object Storage** | Supabase Storage | Stores binary files (lab report PDFs, medical imaging, consent scans, doctor credentials). PostgreSQL stores only metadata and storage paths in `file_metadata`. |
| **AI / ML Engine** | Python + PyTorch | Consumes authorized patient clinical data + IoT summaries; writes immutable `predictions` linked to `model_versions` and `input_provenance`. Never auto-creates `diagnoses`. |

---

## 3. Alignment with Existing Project Structure

An inspection of `E:\healthcare-ai-platform\healthcare-ai-platform\backend` shows:

1. **Database & Alembic Foundation (Already Configured):**
   - `app/core/config.py`: Loads `DATABASE_URL` via `pydantic-settings`.
   - `app/db/base.py`: Defines `Base(DeclarativeBase)`.
   - `app/db/session.py`: Configures `create_async_engine`, `AsyncSessionLocal`, and `get_db()`.
   - `alembic/env.py`: Configured for async migrations against `Base.metadata`.
   - *Note for implementation:* `app/main.py` currently has a stale import `from app.database.session import check_database_connection` (pointing to the removed `app/database/` folder). This will be updated when backend routes are wired.
2. **Implemented Starter Models:**
   - `app/models/user.py`: Implements `User` (`users`), `PatientProfile` (`patient_profiles`), `DoctorProfile` (`doctor_profiles`), and `StaffProfile` (`staff_profiles`).
   - `app/models/authorization.py`: Implements `Role` (`roles` with `role_scope IN ('platform', 'organization')`), `Permission` (`permissions`), and `RolePermission` (`role_permissions`).
3. **Empty Placeholder Files Ready for Implementation:**
   - `app/models/hospital.py`, `membership.py`, `patient.py`, `appointment.py`, `iot.py`, `ai.py` (and `role.py`, which is currently empty and redundant with `authorization.py`).

---

## 4. Core Architectural Principles & Corrections

The design incorporates all 16 required architectural safeguards:

1. **Single Generic Membership Model:** `hospital_memberships` is the single user-to-hospital membership table for doctors, staff, admins, and managers. There is no duplicate `staff_memberships` table; `staff_profiles` holds only global professional credentials.
2. **Approval-Gated Doctor Onboarding:** Submitting a `doctor_hospital_requests` row grants **zero** access. Only an authorized hospital admin/manager approving the request creates/activates `hospital_memberships`, assigns the organization `doctor` role in `membership_roles`, and creates `doctor_branch_assignments`.
3. **Composite Foreign Keys for Tenant Integrity:** Parent tables expose `UNIQUE (id, organization_id)` (and `UNIQUE (id, organization_id, branch_id)` where branch-scoped) so child tables reference both the entity ID and `organization_id` (and `branch_id`). This makes cross-organization or cross-branch mismatches **physically impossible** at the database level.
4. **Branch-Scoped Doctor Assignments:** `appointments.doctor_branch_assignment_id` references `doctor_branch_assignments(id, organization_id, branch_id)`, guaranteeing a doctor is actively assigned to that exact branch before taking appointments there.
5. **Care-Relationship Patient Access (No Hospital-Wide Wildcard):** Doctors cannot read every patient in their hospital. Access requires an active `patient_care_team` link, an assigned `appointments` record, or an active `patient_consents` grant (plus hospital-scoped RBAC permissions).
6. **Structured Patient Consent:** `patient_consents` tracks `purpose`, `scope`, `status`, `effective_from`, `effective_to`, `revoked_at`, `revoked_reason`, and `granted_by_user_id`.
7. **Sanitized Audit Logging:** `audit_logs` records who accessed/modified which patient resource, when, why, and from where—without copying raw clinical notes or sensitive PHI payloads.
8. **Organization-Scoped Device Uniqueness:** `iot_devices` enforces `UNIQUE (organization_id, device_identifier)` so device serials/MACs are unique per hospital without global collisions.
9. **Idempotent IoT Ingestion:** `iot_readings` enforces `UNIQUE (organization_id, iot_device_id, device_event_id)` (and tracks `sequence_number`) so retries from edge gateways or Redis workers never create duplicate readings.
10. **Redis as Ephemeral Buffer Only:** Raw/sampled readings are persisted durably in `iot_readings`, and windowed aggregations are stored in `iot_measurement_summaries`.
11. **Temporal Device Assignment Consistency:** `device_patient_assignments` prevents overlapping assignments for the same device via a partial unique index (`WHERE is_active = TRUE`) and a PostgreSQL `EXCLUDE USING gist` constraint on `tstzrange(assigned_at, COALESCE(unassigned_at, 'infinity'))`.
12. **Metadata-Only File References:** `file_metadata` stores Supabase Storage bucket/path, MIME type, size, and SHA-256 checksum—never binary blobs.
13. **AI Provenance & Clinical Separation:** `predictions` records `model_version_id`, `input_provenance`, `generated_at`, `result_payload`, `confidence_score`, and `disclaimer_flag = TRUE`. Predictions never auto-write to `diagnoses`; clinicians review them via `prediction_feedback`.
14. **Append-Only / Versioned Clinical History:** `medical_records` and `lab_reports` use `record_version`/`report_version`, `previous_version_id`, and `is_current` so edits create new immutable versions instead of overwriting history. `appointment_status_history`, `diagnoses`, and `audit_logs` are strictly append-only.
15. **Row-Level Security (RLS) with Trusted Session Context:** FastAPI validates the Supabase JWT, resolves the user's authorized `organization_id` and `membership_id` from the database, and sets PostgreSQL transaction-local settings (`SET LOCAL app.current_user_id`, `app.current_org_id`, `app.current_role_scope`). Never trusts client-supplied `organization_id`.
16. **Platform vs. Organization Role Separation:** `roles.role_scope` separates `'platform'` and `'organization'` roles. Platform roles are assigned only in `platform_user_roles`; organization roles are assigned only in `membership_roles`. Hospital admins cannot grant platform-level roles.

---

## 5. Module Overview (48 Tables Total)

| Module | Name | Tables | Purpose |
|---|---|---|---|
| **A** | Identity & Authentication | 8 | Global users (Supabase Auth mirror), global role profiles, RBAC roles/permissions, and `platform_user_roles`. |
| **B** | Hospital Organization | 6 | Multi-tenant hospital orgs, branches, unified `hospital_memberships`, org role assignments, departments, and management scopes. |
| **C** | Doctor Management | 5 | Doctor join requests/approvals, branch assignments, department links, weekly schedules, and leave requests. |
| **D** | Staff Management | 3 | Staff branch/department assignments, shift schedules, and daily attendance tracking. |
| **E** | Patient Management | 5 | Org-specific patient registrations (`hospital_patients`), emergency contacts, allergies, chronic conditions, and consents. |
| **F** | Appointments & Clinical Records | 10 | Appointment requests, appointments, status history, `patient_care_team`, versioned medical records, diagnoses, prescriptions, and labs. |
| **G** | IoT & Device Management | 4 | Registered devices, non-overlapping patient-device assignments, idempotent readings, and windowed measurement summaries. |
| **H** | AI / ML Management | 4 | AI model registry, versioned PyTorch/ONNX artifacts, provenance-tracked predictions, and clinician feedback. |
| **I** | Documents & Security | 3 | Supabase Storage file metadata, user notifications, and sanitized append-only audit logs. |

---

## 6. Data Ownership & Tenancy Boundaries

- **Global User-Owned Data:** `users`, `patient_profiles`, `doctor_profiles`, `staff_profiles`, `platform_user_roles` (not tied to a single hospital).
- **Global Platform-Managed Catalogs:** `roles`, `permissions`, `role_permissions`, `ai_models`, `model_versions`.
- **Organization-Owned (Tenant-Isolated) Data:** Every table in Modules B–G, `predictions`, `prediction_feedback`, `file_metadata`, `audit_logs`, and org-scoped `notifications` carry `organization_id` and are protected by composite foreign keys and PostgreSQL RLS.

---

## 7. Assumptions & Open Questions for Confirmation

Before implementing models and migrations, please confirm these 5 minor assumptions:

1. **Multi-hospital visibility for patients:** Should a patient logged into the portal see all their `hospital_patients` registrations across hospitals in one unified view, or switch hospital context? *(Current design supports both via `patient_user_id` RLS.)*
2. **IoT `iot_readings` partitioning:** At student/MVP scale, a standard indexed table is sufficient; if high-frequency telemetry (e.g., 1 Hz ECG/SpO2) is expected in production, should we plan monthly range partitioning on `recorded_at`?
3. **Lab report workflow:** Can external/walk-in lab reports exist without a `lab_orders` row, or must every `lab_reports` row belong to a `lab_orders` row? *(Currently `lab_order_id` is required `NOT NULL`.)*
4. **Telehealth / Video links:** Do `appointments` need a `meeting_url` or `telehealth_session_id` column now, or will that be added in a later feature phase?
5. **Doctor profile timestamps:** The existing `backend/app/models/user.py` omits `created_at` / `updated_at` on `DoctorProfile`. Should we add `created_at`, `updated_at`, `verified_by`, and `verified_at` to `doctor_profiles` in the next migration?
