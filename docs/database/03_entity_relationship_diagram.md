# 03 — Entity Relationship Diagrams

Because the Healthcare AI Platform spans **48 tables across 9 modules**, this document provides:
1. A **Cross-Module Relationship Overview** showing how modules connect.
2. **Logical Module ER Diagrams** using Mermaid `erDiagram` syntax for readability.

---

## 1. Cross-Module Relationship Overview

```mermaid
flowchart LR
    A["Module A: Identity & RBAC (8)"] --> B["Module B: Hospital Org (6)"]
    A --> C["Module C: Doctor Mgmt (5)"]
    A --> E["Module E: Patient Mgmt (5)"]
    B --> C
    B --> D["Module D: Staff Mgmt (3)"]
    B --> E
    C --> F["Module F: Clinical & Appts (10)"]
    E --> F
    E --> G["Module G: IoT & Devices (4)"]
    F --> H["Module H: AI / ML (4)"]
    G --> H
    F --> I["Module I: Docs & Security (3)"]
    H --> I
```

---

## 2. Module A & B: Identity, RBAC, and Hospital Organization

```mermaid
erDiagram
    users ||--o| patient_profiles : "has global"
    users ||--o| doctor_profiles : "has global"
    users ||--o| staff_profiles : "has global"
    users ||--o{ platform_user_roles : "assigned"
    roles ||--o{ platform_user_roles : "platform scope"
    roles ||--o{ role_permissions : "grants"
    permissions ||--o{ role_permissions : "included in"

    users ||--o{ hospital_memberships : "member of"
    hospital_organizations ||--o{ hospital_memberships : "contains"
    hospital_organizations ||--o{ hospital_branches : "operates"
    hospital_branches ||--o{ departments : "contains"

    hospital_memberships ||--o{ membership_roles : "holds"
    roles ||--o{ membership_roles : "org scope"

    hospital_memberships ||--o{ management_assignments : "manages"
    hospital_branches ||--o{ management_assignments : "scoped to"
    departments ||--o{ management_assignments : "scoped to"
```

---

## 3. Module C & D: Doctor and Staff Management

```mermaid
erDiagram
    doctor_profiles ||--o{ doctor_hospital_requests : "submits"
    hospital_organizations ||--o{ doctor_hospital_requests : "receives"
    hospital_branches ||--o{ doctor_hospital_requests : "requested branch"
    departments ||--o{ doctor_hospital_requests : "requested dept"

    hospital_memberships ||--o{ doctor_branch_assignments : "assigned as doctor"
    hospital_branches ||--o{ doctor_branch_assignments : "hosts doctor"
    doctor_branch_assignments ||--o{ doctor_departments : "practices in"
    departments ||--o{ doctor_departments : "includes"
    doctor_branch_assignments ||--o{ doctor_schedules : "has weekly"
    hospital_memberships ||--o{ doctor_leaves : "requests"

    hospital_memberships ||--o{ staff_branch_assignments : "assigned as staff"
    hospital_branches ||--o{ staff_branch_assignments : "hosts staff"
    departments ||--o{ staff_branch_assignments : "optional dept"
    staff_branch_assignments ||--o{ staff_schedules : "has shifts"
    staff_branch_assignments ||--o{ staff_attendance : "logs daily"
```

---

## 4. Module E & F: Patient Management, Appointments & Clinical Records

```mermaid
erDiagram
    patient_profiles ||--o{ hospital_patients : "registers at"
    hospital_organizations ||--o{ hospital_patients : "registers"
    hospital_branches ||--o{ hospital_patients : "primary branch"

    hospital_patients ||--o{ patient_contacts : "has"
    hospital_patients ||--o{ patient_allergies : "has"
    hospital_patients ||--o{ patient_conditions : "has"
    hospital_patients ||--o{ patient_consents : "grants"
    hospital_memberships ||--o{ patient_consents : "granted to"

    hospital_patients ||--o{ appointment_requests : "submits"
    appointment_requests ||--o| appointments : "converts to"
    hospital_patients ||--o{ appointments : "attends"
    doctor_branch_assignments ||--o{ appointments : "conducts"
    appointments ||--o{ appointment_status_history : "tracks"

    hospital_patients ||--o{ patient_care_team : "cared for by"
    doctor_branch_assignments ||--o{ patient_care_team : "assigned to"

    hospital_patients ||--o{ medical_records : "owns"
    appointments ||--o{ medical_records : "generates"
    medical_records ||--o| medical_records : "previous_version"
    medical_records ||--o{ diagnoses : "contains"

    medical_records ||--o{ prescriptions : "authorizes"
    prescriptions ||--o{ prescription_items : "contains"
    medical_records ||--o{ lab_orders : "orders"
    lab_orders ||--o{ lab_reports : "produces"
    lab_reports ||--o| lab_reports : "previous_version"
```

---

## 5. Module G, H & I: IoT Devices, AI/ML, Documents & Security

```mermaid
erDiagram
    hospital_organizations ||--o{ iot_devices : "owns"
    hospital_branches ||--o{ iot_devices : "located at"
    iot_devices ||--o{ device_patient_assignments : "assigned via"
    hospital_patients ||--o{ device_patient_assignments : "uses"
    iot_devices ||--o{ iot_readings : "emits"
    hospital_patients ||--o{ iot_readings : "measured for"
    hospital_patients ||--o{ iot_measurement_summaries : "aggregated into"

    ai_models ||--o{ model_versions : "versioned as"
    model_versions ||--o{ predictions : "generates"
    hospital_patients ||--o{ predictions : "assessed for"
    medical_records ||--o{ predictions : "context for"
    iot_measurement_summaries ||--o{ predictions : "features for"
    predictions ||--o{ prediction_feedback : "reviewed via"
    predictions ||--o{ diagnoses : "optional reference"

    hospital_organizations ||--o{ file_metadata : "stores"
    file_metadata ||--o{ lab_reports : "attached to"
    users ||--o{ notifications : "receives"
    users ||--o{ audit_logs : "performs"
    hospital_patients ||--o{ audit_logs : "subject of"
```
