# 09 — Database Testing Plan

All tests should run against an isolated test PostgreSQL instance (e.g., local Docker PostgreSQL or ephemeral test schema—never production Supabase) using `pytest` + `pytest-asyncio` + SQLAlchemy async sessions.

---

## 1. Foreign-Key & Composite Tenant Integrity Tests
- **Cross-Org Branch Rejection:** Attempt to insert `appointments` with `organization_id = Org_A` and `branch_id` belonging to `Org_B` → must raise `IntegrityError` (`ForeignKeyViolationError`).
- **Cross-Branch Doctor Rejection:** Attempt to assign an appointment at `Branch_2` to a `doctor_branch_assignments` row for `Branch_1` → must raise `IntegrityError`.
- **Cross-Org Patient-Device Rejection:** Attempt to insert `device_patient_assignments` pairing a device from `Org_A` with a `hospital_patient_id` from `Org_B` → must raise `IntegrityError`.

## 2. Tenant Isolation & RLS Tests
- **RLS Isolation:** Set `SET LOCAL app.current_org_id = Org_A` and query `hospital_patients`, `appointments`, `medical_records`, `iot_readings` → verify zero rows from `Org_B` are returned.
- **Unset Context Fail-Closed:** Execute queries without setting `app.current_org_id` and `app.is_platform_admin = 'false'` → verify zero tenant rows are returned.

## 3. Role & Permission Enforcement Tests
- **Platform vs. Org Role Separation:** Attempt to insert a `'platform'`-scoped `role_id` into `membership_roles`, or an `'organization'`-scoped `role_id` into `platform_user_roles` → must fail trigger/constraint check.
- **Hospital Admin Privilege Boundary:** Verify a `hospital_admin` in `Org_A` cannot create/modify `platform_user_roles` or `hospital_memberships` in `Org_B`.

## 4. Doctor Approval Workflow Tests
- **Pending Request = Zero Access:** Insert `doctor_hospital_requests` (`status = 'pending'`) → verify doctor has no `hospital_memberships`, no `doctor_branch_assignments`, and cannot read any patient or appointment rows.
- **Approval Atomicity:** Approve request → verify `hospital_memberships` (`active`), `membership_roles` (`doctor`), and `doctor_branch_assignments` (`active`) are created together.
- **Duplicate Pending Request Blocked:** Attempt a second `pending` request for the same `(doctor_user_id, organization_id)` → must raise `IntegrityError`.

## 5. Patient Access Restriction & Cross-Hospital Leakage Tests
- **No Hospital-Wide Doctor Access:** Doctor `D` in `Org_A` queries `medical_records` of Patient `P2` in `Org_A` (who has no `patient_care_team`, no `appointments`, and no `patient_consents` with `D`) → RLS must return `0` rows.
- **Consent Grant & Revocation:** Grant `patient_consents` to `D` → `D` can read `P2`; revoke consent (`status = 'revoked'`) → `D` immediately loses access (`0` rows).
- **Multi-Hospital Patient Isolation:** Patient `P` is registered at `Org_A` and `Org_B` with the same `patient_user_id`. Verify `Org_A` doctor cannot see `Org_B` records for `P`, while `P` can view both of their own registrations.

## 6. IoT Idempotency & Device Assignment History Tests
- **Duplicate IoT Reading Prevention:** Insert `iot_readings` with `(org_id, device_id, device_event_id = 'evt-001')` twice using `ON CONFLICT DO NOTHING` → verify row count remains `1`.
- **Overlapping Active Assignment Blocked:** Assign `device_1` to `patient_A` (`is_active = TRUE`), then attempt to assign `device_1` to `patient_B` (`is_active = TRUE`) → must raise `IntegrityError` (`uq_device_single_active`).
- **Historical Overlap Blocked:** Unassign `device_1` from `patient_A` at `T2`, then attempt to insert a historical assignment for `device_1` spanning `[T1, T3]` where `T1 < T2` → must raise `IntegrityError` (`excl_device_assignment_overlap`).

## 7. Clinical Versioning, AI Separation & Migration Tests
- **Append-Only Medical Records:** Update a note by creating `record_version = 2` with `previous_version_id = v1.id` and `v1.is_current = FALSE` → verify both versions remain queryable.
- **AI Prediction Separation:** Insert `predictions` row → verify `diagnoses` count is unchanged and `disclaimer_flag = TRUE` is enforced.
- **Migration Round-Trip:** Run `alembic upgrade head`, then `alembic downgrade base`, then `alembic upgrade head` on a clean test database → verify zero errors and clean schema teardown.
