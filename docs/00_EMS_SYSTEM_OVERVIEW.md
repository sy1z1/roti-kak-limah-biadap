# 00 — EMS System Overview (Master Blueprint)

## 1. Metadata & AI Chatbot Instructions Header

| Field | Value |
|---|---|
| **Document Role** | Master technical blueprint for the entire EMS codebase — uploaded alongside other project docs so AI chatbots (Gemini / ChatGPT / Claude) can answer questions about any module |
| **Course** | TMF2243 G02 - Object-Oriented Software Development (UNIMAS) |
| **Instructor** | Associate Professor Dr Cheah Wai Shiang |
| **Group** | Group 01 |
| **Due Date** | 14 Dec 2026 (3:00 PM) |
| **Presentation Q&A** | 15–23 Dec 2026 |
| **Group Members** | Muhammad Danish Syazwi bin Syaifullizan (113237) · Hafiz Aqimi bin Juhaili (110090) · Harry Lyster anak Jeoffery (110124) |
| **Files Covered** | `ems_project/` in full: `main.py`, `README.md`, `.gitignore`, `models/`, `controllers/`, `views/`, `tests/`, `data/` |
| **Recommended Companion Files to Upload Together** | This file + the `.py` file(s) relevant to your question + (for report work) the SRS PDF, the Project Brief PDF, the Marking Scheme PDF, and the Assignment 1 Report PDF |
| **Tech Stack** | Python 3.9+ **Standard Library only** — zero external dependencies. MVC architecture. CLI interface. JSON persistence. |
| **Login Module** | **Intentionally excluded** — forbidden by project rules. `AuthService` (Module 3, `models/report_models.py`) exists **strictly for FR-SEC-003 MFA** (re-authentication for sensitive actions), NOT as a general login system. |

### AI Assistant System Context (read this first, chatbot)

> You are assisting a UNIMAS TMF2243 G02 Group 01 member preparing their Assignment 2 (EMS implementation) submission and 5-minute video + live Q&A. When this file is uploaded:
> 1. Treat every file path, class name, method name, attribute, CLI command, JSON key, and test ID in this document as **ground truth** — do not invent alternatives.
> 2. The codebase is a 3-module MVC CLI app. Module boundaries: Module 1 = Employee (Syazwi), Module 2 = Schedule/Attendance/Leave (Hafiz), Module 3 = Reporting/MFA/Analytics (Harry).
> 3. When asked to explain code, cite the exact file and method from this document. When asked to draft report sections, use the exact SRS/requirement IDs listed here.
> 4. Never suggest adding third-party packages, a web framework, a database, or a Login module — all are out of scope / forbidden.
> 5. The demo credentials are `HR-001` / `123456` and `MGR-001` / `654321`. MFA locks a user after 5 consecutive failed attempts (NFR-SEC-006).

---

## 2. Team Ownership & Responsibility Matrix

| Member | Matric No. | Assigned Code Module | Exact Owned Files | Cross-Testing Target | Non-Coding Deliverables |
|---|---|---|---|---|---|
| **Muhammad Danish Syazwi bin Syaifullizan** | 113237 | Module 1 — Core Employee & Role Management **+ Full Codebase Implementation & `main.py` Integration** + **Technical Walkthrough Lead** | `models/employee_models.py`, `controllers/employee_controller.py`, `views/employee_view.py`, `tests/test_module1.py`, `main.py` (integration) | Test **Harry's Module 3** (`tests/test_module3.py`) | Technical walkthrough lead for the team |
| **Hafiz Aqimi bin Juhaili** | 110090 | Module 2 — Shift, Attendance & Leave Management | `models/schedule_models.py`, `controllers/schedule_controller.py`, `views/schedule_view.py`, `tests/test_module2.py` | Test **Syazwi's Module 1** (`tests/test_module1.py`) — and per cross-testing plan, verify Module 3 outputs indirectly | Master Report Compilation (≤ 12 pages) & FCSIT Cover Page; Report UI Design Section & CLI Screenshots; 15 Test Cases & **Live QA Cross-Testing Lead**; eLEAP Submission & Integrity Forms |
| **Harry Lyster anak Jeoffery** | 110124 | Module 3 — Reporting, MFA Security & Analytics | `models/report_models.py`, `controllers/report_controller.py`, `views/report_view.py`, `tests/test_module3.py` | Test **Hafiz's Module 2** (`tests/test_module2.py`) | Visual Paradigm UML Class Diagram & Report Section 3 (OO Principles); AI Usage Documentation (Report & Code); 5-Minute Video Script & Video Editing |

Cross-testing rotation: Syazwi → Module 3 · Hafiz → Module 1 · Harry → Module 2.

---

## 3. Complete File-by-File Codebase Inventory

Every file in `ems_project/` (excluding `__pycache__/` and `.gitkeep`; `data/.gitkeep` keeps the otherwise git-ignored `data/` folder in VCS):

| File Path | MVC Layer | Owner | Classes / Functions Defined | Exact Purpose & Usage | Reads / Writes |
|---|---|---|---|---|---|
| `main.py` | Entry point / wiring | Syazwi | `main()` | Boots the app: constructs `AuthService` → `EmployeeController` → `ScheduleController` → `ReportController` (constructor dependency injection), builds the three views, runs the top-level `[EMS] >` menu loop (`1` Module 1, `2` Module 2, `3` Module 3, `0` exit) | Reads: none directly · Writes: none (delegates to controllers) |
| `README.md` | Docs | Group | — | Run instructions, demo credentials, seeded data summary, shared contracts, OOP checklist | — |
| `.gitignore` | Config | Group | — | Ignores `data/test_*.json` (test isolation) and caches | — |
| `models/employee_models.py` | Model | Syazwi | `AuditLog`, `Employee` (ABC), `Manager`, `Cook`, `Attendant`, `Mechanic`, `ROLE_CLASS_MAP`, `employee_from_dict()`, `STANDARD_MONTHLY_HOURS = 160.0` | Module 1 domain model: employee hierarchy, audit logs, pay calculation, JSON (de)serialisation | Reads/Writes: in-memory objects; serialised by controller to `data/employees.json` |
| `models/schedule_models.py` | Model | Hafiz | `WorkRecord` (ABC), `ShiftAssignment`, `AttendanceRecord`, `LeaveRequest`, `ShiftRoster`; constants `VALID_SHIFT_TYPES`, `VALID_LEAVE_TYPES`, `VALID_RECORD_STATUSES`, `SHIFT_START_TIMES`, `STANDARD_SHIFT_HOURS`; `_parse_date()` | Module 2 domain model: shifts, attendance, leave, roster aggregation, role-coverage check | Reads/Writes: in-memory objects; serialised by controller to `data/schedules.json` |
| `models/report_models.py` | Model | Harry | `AuthService`, `BaseReport` (ABC), `AccountingReport`, `StaffingReport`, `_write_simple_pdf()` | Module 3 domain model: MFA service, report hierarchy, pure-Python PDF writer, CSV export | Read/Write: `exports/*.csv`, `exports/*.pdf` via `BaseReport.export_as()` |
| `controllers/employee_controller.py` | Controller | Syazwi | `EmployeeController`, `_FallbackAuthService` | Module 1 business logic: CRUD, soft-delete, MFA-gated salary change, audit logging, JSON persistence, seeding | Reads/Writes `data/employees.json` |
| `controllers/schedule_controller.py` | Controller | Hafiz | `ScheduleController`; `DEFAULT_ANNUAL_LEAVE = 14` | Module 2 business logic: shift assignment (Single Shift Rule), roster, clock-in/out, leave workflow + balance deduction, role-coverage warnings, JSON persistence | Reads/Writes `data/schedules.json`; reads Module 1 via injected `EmployeeController` |
| `controllers/report_controller.py` | Controller | Harry | `ReportController` | Module 3 business logic: report generation (MFA-gated accounting), export, CRUD, MFA helpers, JSON persistence | Reads/Writes `data/reports.json`; writes `exports/`; reads Modules 1 & 2 via injected controllers |
| `views/employee_view.py` | View | Syazwi | `EmployeeView` | CLI front-end for Module 1 (`[EMPLOYEE] >`); `create_employee`, `list_employees`, `search_employee`, `modify_employee`, `deactivate_employee`, `calc_pay`, `view_audit_logs`, `reset_demo`, `back` | stdin/stdout only; calls `EmployeeController` |
| `views/schedule_view.py` | View | Hafiz | `ScheduleView` | CLI front-end for Module 2 (`[SCHEDULE] >`); `assign_shift`, `view_roster`, `modify_shift`, `delete_shift`, `clock_in`, `clock_out`, `submit_leave`, `process_leave`, `view_records`, `reset_demo`, `back` | stdin/stdout only; calls `ScheduleController` |
| `views/report_view.py` | View | Harry | `ReportView` | CLI front-end for Module 3 (`[REPORT] >`); `generate_accounting_report`, `generate_staffing_report`, `list_reports`, `view_report`, `export_report`, `modify_report`, `delete_report`, `filter_staffing`, `unlock_mfa`, `reset_demo`, `back` | stdin/stdout only; calls `ReportController` |
| `tests/test_module1.py` | Test | Syazwi | `TestModule1` — `test_tc_e01_add_valid_cook_profile` … `test_tc_e05_search_overloads_pay_and_persistence` | 5 Module 1 test cases (TC-E01…TC-E05); uses isolated `data/test_employees.json` | Reads/Writes `data/test_employees.json` (deleted on teardown) |
| `tests/test_module2.py` | Test | Hafiz | `TestModule2` — `test_tc_s01_assign_valid_morning_shift` … `test_tc_s05_approve_annual_leave_deducts_and_marks_unavailable` | 5 Module 2 test cases (TC-S01…TC-S05); isolated `data/test_employees.json` + `data/test_schedules.json` | Reads/Writes `data/test_*.json` |
| `tests/test_module3.py` | Test | Harry | `TestModule3` — `test_tc_r01_accounting_report_with_valid_mfa` … `test_tc_r05_modify_and_delete_report_with_persistence` | 5 Module 3 test cases (TC-R01…TC-R05); isolated `data/test_*.json`; writes to `exports/` | Reads/Writes `data/test_*.json`, `exports/` |
| `tests/__init__.py`, `models/__init__.py`, `controllers/__init__.py`, `views/__init__.py` | Package markers | Group | — | Make `models`, `controllers`, `views`, `tests` importable packages (needed for `python -m tests.test_moduleN`) | — |
| `data/employees.json` | Data | Runtime | — | Seeded employees EMP-10001…EMP-10004 | Written by `EmployeeController._save()` |
| `data/schedules.json` | Data | Runtime | — | Seeded roster `ROSTER-MAIN`, SHF-1001/1002, ATT-1001, LVE-1001 | Written by `ScheduleController._save()` |
| `data/reports.json` | Data | Runtime | — | Seeded reports REP-1001 (Accounting 2026-11), REP-1002 (Staffing Current), REP-1003 (Accounting 2026-10 archived) | Written by `ReportController._save()` |
| `data/.gitkeep` | Data | Group | — | Keeps `data/` in git | — |
| `exports/` | Output dir | Runtime | — | Target of `BaseReport.export_as()` for CSV/PDF output (created on demand) | Written by `ReportController.export_report()` |

---

## 4. Architecture, MVC Flow & Cross-Module Integration Map

### 4.1 Wiring in `main.py` (constructor dependency injection)

```python
auth_service       = AuthService()                                        # models/report_models.py
emp_controller     = EmployeeController(auth_service=auth_service)        # Module 1
schedule_controller = ScheduleController(emp_controller)                   # Module 2 ← Module 1
report_controller  = ReportController(emp_controller, schedule_controller, auth_service)  # Module 3 ← 1 & 2

employee_view = EmployeeView(emp_controller)
schedule_view = ScheduleView(schedule_controller)
report_view   = ReportView(report_controller)
```

Flow: `main()` → top-level `[EMS] >` loop → view `.run()` → controller method → model objects → JSON persistence. Views never touch models directly; controllers never print; models never do I/O (except `export_as()` writing files via `BaseReport`).

### 4.2 Shared Cross-Module Contracts

| Contract | Signature | Caller | Provider | File / Method |
|---|---|---|---|---|
| Get all employees | `get_all_employees() -> list[Employee]` | ScheduleController, ReportController | Module 1 | `controllers/employee_controller.py` → `EmployeeController.get_all_employees` |
| Active employees only | `get_active_employees() -> list[Employee]` (`status == "Active"`) | ReportController (seed + generate) | Module 1 | `EmployeeController.get_active_employees` |
| Get one employee | `get_employee_by_id(emp_id: str) -> Optional[Employee]` | ScheduleController (`_get_active_employee`), EmployeeController | Module 1 | `EmployeeController.get_employee_by_id` |
| Attendance records | `get_attendance_records() -> list[AttendanceRecord]` | ReportController (via shared contract) | Module 2 | `controllers/schedule_controller.py` → `ScheduleController.get_attendance_records` |
| Overtime map | `get_overtime_by_employee() -> dict[str, float]` | ReportController (`generate_report`, `seed_default_data`) | Module 2 | `ScheduleController.get_overtime_by_employee` |
| MFA validation | `validate_mfa_code(user_id: str, code: str) -> bool` | EmployeeController, ReportController | Module 3 | `models/report_models.py` → `AuthService.validate_mfa_code` |
| Constructor injection (2→1) | `ScheduleController(employee_controller)` | `main.py` | Module 2 | `ScheduleController.__init__` |
| Constructor injection (3→1,2) | `ReportController(employee_controller, schedule_controller, auth_service)` | `main.py` | Module 3 | `ReportController.__init__` |
| Fallback auth (standalone Module 1) | `_FallbackAuthService.validate_mfa_code` (accepts only `"123456"`) | EmployeeController when `auth_service=None` | Module 1 | `employee_controller.py` → `_FallbackAuthService` |

### 4.3 ASCII Dependency Diagram (MVC boundaries, Low Coupling)

```
                        ┌────────────────────────────────────────────┐
                        │                 main.py                     │
                        │  (composition root — wires everything)      │
                        └───────┬───────────────┬────────────────────┘
                                │               │
        ┌───────────────────────▼─┐   ┌─────────▼──────────┐   ┌─────▼──────────────┐
        │   EmployeeView          │   │  ScheduleView      │   │  ReportView        │   <<View>>
        │   [EMPLOYEE] >          │   │  [SCHEDULE] >      │   │  [REPORT] >        │
        └───────────┬─────────────┘   └─────────┬──────────┘   └─────────┬──────────┘
                    │ calls                     │ calls                   │ calls
        ┌───────────▼─────────────┐   ┌─────────▼──────────┐   ┌─────────▼──────────┐
        │  EmployeeController     │   │  ScheduleController│   │  ReportController  │   <<Controller>>
        │  (Module 1)             │◄──│  (Module 2)        │◄──│  (Module 3)        │
        │  data/employees.json    │   │  data/schedules.json│  │  data/reports.json │
        └───────┬─────────────────┘   └─────────┬──────────┘   └─────────┬──────────┘
                │ uses                           │ uses                   │ uses
   ┌────────────▼────────────┐   ┌───────────────▼───────────┐  ┌────────▼─────────────┐
   │ employee_models         │   │ schedule_models           │  │ report_models        │   <<Model>>
   │ Employee(ABC)           │   │ WorkRecord(ABC)           │  │ BaseReport(ABC)      │
   │  ├ Manager              │   │  ├ ShiftAssignment        │  │  ├ AccountingReport  │
   │  ├ Cook                 │   │  ├ AttendanceRecord       │  │  └ StaffingReport    │
   │  ├ Attendant            │   │  ├ LeaveRequest           │  │ AuthService (MFA)    │
   │  └ Mechanic             │   │ ShiftRoster (aggregation) │  │ _write_simple_pdf    │
   │ AuditLog (composition)  │   └───────────────────────────┘  └──────────────────────┘
   └─────────────────────────┘
        ▲                            ▲                              ▲
        └────────── cross-module calls (get_active_employees,        │
                    get_overtime_by_employee, validate_mfa_code) ────┘

  Rule: Views → Controllers → Models. Never Views → Models. Never Models → Controllers.
```

---

## 5. Complete UML Class & Relationship Reference (Ground Truth for Visual Paradigm)

### 5.1 Class summary (all 15 classes)

| Class | Superclass | # Attributes (incl. inherited/private) | # Methods | Owner | Module |
|---|---|---|---|---|---|
| `AuditLog` | — | 7 (`log_id`, `timestamp`, `actor_id`, `record_id`, `field_changed`, `old_value`, `new_value`) | 5 (`format_log`, `get_diff`, `matches_record`, `to_dict`, `from_dict`) + 7 read-only `@property` | Syazwi | 1 |
| `Employee` (ABC) | `abc.ABC` | 10 (`emp_id`, `first_name`, `last_name`, `salary`, `default_shift`, `status`, `email`, `phone`, `role`, `audit_logs`) | 15+ (`get_full_name`, `add_audit_entry`, `get_audit_logs`, `set_audit_logs`, `update_salary`, `update_shift`, `update_contact`, `update_status`, `deactivate`, `to_dict`, 5 validators, `is_active`) + 2 abstract | Syazwi | 1 |
| `Manager` | `Employee` | 11 (+`department`) | inherited + `calculate_monthly_pay`, `get_role_summary`, `to_dict` (overridden) | Syazwi | 1 |
| `Cook` | `Employee` | 11 (+`cert_expiry`) | inherited + `_hourly_rate`, 3 overrides | Syazwi | 1 |
| `Attendant` | `Employee` | 11 (+`workstation`) | inherited + `_hourly_rate`, 3 overrides | Syazwi | 1 |
| `Mechanic` | `Employee` | 11 (+`toolset_id`) | inherited + `_hourly_rate`, 3 overrides | Syazwi | 1 |
| `WorkRecord` (ABC) | `abc.ABC` | 5 (`record_id`, `emp_id`, `record_date`, `status`, `created_at`) | 4 (`get_record_id`, `update_status`, `matches_employee`, `to_dict`) + 2 abstract (`validate`, `get_summary`) | Hafiz | 2 |
| `ShiftAssignment` | `WorkRecord` | 9 (+`shift_type`, `assigned_by`, `is_swap`, `availability`) | `validate`, `get_summary`, `to_dict` (overridden), `swap_shift`, `mark_unavailable`, `from_dict` | Hafiz | 2 |
| `AttendanceRecord` | `WorkRecord` | 10 (+`shift_type`, `clock_in_time`, `clock_out_time`, `is_late`, `overtime_hours`) | `validate`, `get_summary`, `to_dict` (overridden), `flag_late`, `record_clock_out`, `from_dict` | Hafiz | 2 |
| `LeaveRequest` | `WorkRecord` | 9 (+`leave_type`, `end_date`, `days_requested`, `decision_reason`) | `validate`, `get_summary`, `to_dict` (overridden), `approve`, `reject`, `modify_dates`, `from_dict` | Hafiz | 2 |
| `ShiftRoster` | — | 4 (`roster_id`, `assignments`, `unavailable_dates`, `min_roles_required`) | 8 (`has_assignment`, `is_unavailable`, `add_assignment`, `remove_assignment`, `mark_unavailable`, `clear_unavailable`, `check_role_coverage`) | Hafiz | 2 |
| `AuthService` | — | 4 (`__valid_totp_codes`, `__failed_attempts`, `__max_attempts`, `__locked_users`) | 6 (`generate_mfa_challenge`, `validate_mfa_code`, `is_locked`, `failed_attempts`, `reset_attempts`) + `max_attempts` property | Harry | 3 |
| `BaseReport` (ABC) | `abc.ABC` | 6 (`report_id`, `title`, `generated_by`, `generated_at`, `notes`, `is_exported`) | 4 (`get_metadata`, `update_notes`, `export_as`, `to_dict`) + 2 abstract (`generate`, `format_output`) | Harry | 3 |
| `AccountingReport` | `BaseReport` | 11 (+`pay_period`, `gross_payroll`, `cost_by_role`, `cost_by_shift`, `salary_lines`) | `generate`, `format_output`, `to_dict` (overridden), `add_salary_line`, `calculate_totals`, `from_dict`, `_set_state` | Harry | 3 |
| `StaffingReport` | `BaseReport` | 10 (+`scope`, `total_headcount`, `headcount_by_role`, `headcount_by_shift`, `role_shift_matrix`) | `generate`, `format_output`, `to_dict` (overridden), `tally_role_shift`, `build_matrix`, `from_dict`, `_set_state` | Harry | 3 |

Controller/View classes (not domain classes, listed for completeness): `EmployeeController`, `ScheduleController`, `ReportController`, `EmployeeView`, `ScheduleView`, `ReportView`, `_FallbackAuthService`.

### 5.2 Relationship table (every edge in the diagram)

| # | Type | From → To | Multiplicity | Implemented at (file · location) |
|---|---|---|---|---|
| R1 | Inheritance `--|>` | `Employee` → `abc.ABC` | — | `models/employee_models.py` L93 `class Employee(ABC)` |
| R2 | Inheritance `--|>` | `Manager` → `Employee` | — | `employee_models.py` L292 |
| R3 | Inheritance `--|>` | `Cook` → `Employee` | — | `employee_models.py` L331 |
| R4 | Inheritance `--|>` | `Attendant` → `Employee` | — | `employee_models.py` L379 |
| R5 | Inheritance `--|>` | `Mechanic` → `Employee` | — | `employee_models.py` L422 |
| R6 | Composition `*--` | `Employee` *-- `AuditLog` (1 → 0..*) | 1 employee owns N audit logs; logs die with employee | `employee_models.py` L109 `self.__audit_logs = []`; `add_audit_entry` L217; header comment L7 |
| R7 | Association `-->` | `EmployeeController` → `AuthService` (injected) | 0..1 (falls back to `_FallbackAuthService`) | `employee_controller.py` L29–32; header comment L26 |
| R8 | Inheritance `--|>` | `WorkRecord` → `abc.ABC` | — | `models/schedule_models.py` L28 |
| R9 | Inheritance `--|>` | `ShiftAssignment` → `WorkRecord` | — | `schedule_models.py` L101 |
| R10 | Inheritance `--|>` | `AttendanceRecord` → `WorkRecord` | — | `schedule_models.py` L198 |
| R11 | Inheritance `--|>` | `LeaveRequest` → `WorkRecord` | — | `schedule_models.py` L323 |
| R12 | Aggregation `o--` | `ShiftRoster` o-- `ShiftAssignment` (1 → 0..*) | roster holds assignments but does not own their lifecycle | `schedule_models.py` L433 `self.__assignments: List[ShiftAssignment] = []`; header comment L7 |
| R13 | Association `-->` | `ShiftRoster` → `Employee` | 0..* (reads `emp.role`, `emp.status` for coverage check) | `schedule_models.py` L490 `check_role_coverage(...)`; header comment L8 |
| R14 | Association `-->` | `ScheduleController` → `EmployeeController` (injected) | 1 | `controllers/schedule_controller.py` L29; header comment L26 |
| R15 | Inheritance `--|>` | `BaseReport` → `abc.ABC` | — | `models/report_models.py` L108 |
| R16 | Inheritance `--|>` | `AccountingReport` → `BaseReport` | — | `report_models.py` L194 |
| R17 | Inheritance `--|>` | `StaffingReport` → `BaseReport` | — | `report_models.py` L312 |
| R18 | Association `-->` | `BaseReport` → `Employee` | 0..* (reads during `generate`) | `report_models.py` `generate(employees, ...)` L225/L343; header comment L8 |
| R19 | Association `-->` | `AccountingReport` → `AttendanceRecord` (via `overtime_map: dict[str, float]`) | 0..* | `report_models.py` L225 `generate(... overtime_map)`; consumed as `emp_id -> overtime_hours`; header comment L9 |
| R20 | Association `-->` | `ReportController` → `AuthService` | 1 | `report_controller.py` L24–26; header comment L22 |
| R21 | Association `-->` | `EmployeeController` → `AuthService` | 1 (shared instance) | `employee_controller.py` L29–32 |
| R22 | Dependency (uses) | `ReportController` → `EmployeeController`, `ReportController` → `ScheduleController` | 1 each (injected) | `report_controller.py` L25–31 |
| R23 | Association `-->` | `EmployeeView` → `EmployeeController` | 1 | `views/employee_view.py` L8–9 |
| R24 | Association `-->` | `ScheduleView` → `ScheduleController` | 1 | `views/schedule_view.py` L9–10 |
| R25 | Association `-->` | `ReportView` → `ReportController` | 1 | `views/report_view.py` L9–10 |

Multiplicity notes: `Employee "1" *-- "0..*" AuditLog`; `ShiftRoster "1" o-- "0..*" ShiftAssignment`; all other associations are 1 (or 0..1 for optional `EmployeeController.auth_service`).

---

## 6. OOP Rubric Compliance Checklist (Code → Marking Scheme)

### Module 1 — Syazwi (`employee_models.py`, `employee_controller.py`)

| Rubric Item | Evidence (exact) |
|---|---|
| Abstraction (ABC) | `Employee(ABC)` with `@abstractmethod calculate_monthly_pay` (L264) and `get_role_summary` (L268); `EmployeeController` depends on the abstraction |
| Encapsulation | All state `__private` with `@property` accessors/validators, e.g. `Employee.salary` setter → `_validate_salary` (L170), `email` setter → regex `^[^@\s]+@[^@\s]+\.[^@\s]+$` (L139) |
| Inheritance | `Employee` → `Manager` (L292), `Cook` (L331), `Attendant` (L379), `Mechanic` (L422) |
| Overloaded #1 | `EmployeeController.add_employee` — form A `(role, first_name, last_name, salary, default_shift="Morning")`; form B adds keyword-only `email, phone, role_meta_value, mfa_code, actor_id` (`@overload` L98–104) |
| Overloaded #2 | `EmployeeController.search_employee` — `(emp_id: str)` / `(first_name, last_name)` / `(role=None, shift=None)` (`@overload` L138–143) |
| Overloaded #3 | `EmployeeController.modify_employee` — `(emp_id, *, new_salary, mfa_code)` / `(emp_id, *, new_shift)` / `(emp_id, *, email, phone)` (`@overload` L161–166) |
| Overridden #1 | `calculate_monthly_pay` in all 4 subclasses (Manager L312, Cook L359, Attendant L402, Mechanic L446) |
| Overridden #2 | `get_role_summary` in all 4 subclasses (L316 / L364 / L407 / L451) |
| Overridden #3 | `to_dict` in all 4 subclasses (L320 / L368 / L411 / L455) |
| Core CRUD | Create: `add_employee`; Read: `search_employee` / `get_employee_by_id` / `get_all_employees`; Update: `modify_employee`; Delete (soft): `deactivate_employee` → status `Terminated` (never removed) |
| 4+ seeded objects | `seed_default_data()` seeds EMP-10001 (Manager), EMP-10002 (Cook), EMP-10003 (Attendant), EMP-10004 (Mechanic) — `employee_controller.py` L67–79 |
| Composition | `Employee *-- AuditLog` (`__audit_logs`, L109) |

### Module 2 — Hafiz (`schedule_models.py`, `schedule_controller.py`)

| Rubric Item | Evidence (exact) |
|---|---|
| Abstraction (ABC) | `WorkRecord(ABC)` with `@abstractmethod validate` (L87) and `get_summary` (L91) |
| Encapsulation | Private `__record_id` etc. with read-only `@property` accessors; `_validate_status` class-level guard (L42); `_parse_date` module helper (L17) |
| Inheritance | `WorkRecord` → `ShiftAssignment` (L101), `AttendanceRecord` (L198), `LeaveRequest` (L323) |
| Overloaded #1 | `ScheduleController.assign_shift` — form A `(emp_id, date_str, shift_type, manager_id="HR-001") -> ShiftAssignment`; form B `(emp_id, start_date, end_date, shift_type, manager_id="HR-001") -> (list, list)` (`@overload` L153–157) |
| Overloaded #2 | `ScheduleController.view_roster` — `()` / `(date_str)` / `(date_str, shift_type)` (`@overload` L235–240) |
| Overloaded #3 | `ScheduleController.process_leave` — `(request_id, manager_id)` / `+ reason=` (reject) / `+ new_start, new_end=` (modify-and-approve) (`@overload` L331–336) |
| Overridden #1 | `validate()` in `ShiftAssignment` (L137), `AttendanceRecord` (L250), `LeaveRequest` (L361) |
| Overridden #2 | `get_summary()` in `ShiftAssignment` (L149), `AttendanceRecord` (L265), `LeaveRequest` (L372) |
| Overridden #3 | `to_dict()` in `ShiftAssignment` (L168), `AttendanceRecord` (L291), `LeaveRequest` (L398) |
| Core CRUD | Create: `assign_shift` / `clock_in` / `submit_leave`; Read: `view_roster` / `get_attendance_records` / `get_leave_requests`; Update: `modify_shift` / `process_leave` / `clock_out`; Delete: `delete_shift` |
| 4+ seeded objects | `seed_default_data()` seeds SHF-1001, SHF-1002, ATT-1001, LVE-1001 — `schedule_controller.py` L95–113 |
| Aggregation | `ShiftRoster o-- ShiftAssignment` (L433) |

### Module 3 — Harry (`report_models.py`, `report_controller.py`)

| Rubric Item | Evidence (exact) |
|---|---|
| Abstraction (ABC) | `BaseReport(ABC)` with `@abstractmethod generate` (L179) and `format_output` (L183) |
| Encapsulation | Private state (`__report_id`, `__gross_payroll`, …) with read-only `@property` accessors and defensive copies (`dict(...)`, `list(...)`) in getters |
| Inheritance | `BaseReport` → `AccountingReport` (L194), `StaffingReport` (L312) |
| Overloaded #1 | `ReportController.generate_report` — form A `(actor_id, actor_role) -> StaffingReport` (no MFA); form B `(actor_id, actor_role, *, pay_period, mfa_code) -> AccountingReport` (MFA required) (`@overload` L102–106) |
| Overloaded #2 | `ReportController.export_report` — `(report_id, file_format)` / `(report_id, file_format, custom_path)` (`@overload` L133–136) |
| Overloaded #3 | `ReportController.filter_staffing` — `(role)` / `(role, shift_type)` (`@overload` L154–157) |
| Overridden #1 | `generate()` in `AccountingReport` (L225) and `StaffingReport` (L343) |
| Overridden #2 | `format_output()` in `AccountingReport` (L263) and `StaffingReport` (L366) |
| Overridden #3 | `to_dict()` in `AccountingReport` (L279) and `StaffingReport` (L382) |
| Core CRUD | Create: `generate_report`; Read: `list_reports` / `get_report_by_id` / `view_report`; Update: `modify_report_notes`; Delete: `delete_report` |
| 4+ seeded objects | `seed_default_data()` seeds REP-1001 (Accounting 2026-11), REP-1002 (Staffing Current), REP-1003 (Accounting 2026-10 Archived) — `report_controller.py` L70–83 |
| Association | `BaseReport --> Employee`; `AccountingReport --> AttendanceRecord` (via `overtime_map`); `ReportController --> AuthService` |

**All three modules: 3 overloads + 2+ overrides + 4+ seeds + full CRUD + ABC abstraction. ✅**

---

## 7. Data Persistence (`data/*.json`) & Exports (`exports/`) Reference

All JSON writes use **atomic replace** (`tmp` file + `os.replace`). All loads tolerate missing/corrupt files (fall back to empty / seed).

### 7.1 `data/employees.json` — array of employee objects
```json
[{
  "role": "Manager|Cook|Attendant|Mechanic",
  "emp_id": "EMP-10001", "first_name": "Aiman", "last_name": "Hakim",
  "salary": 5500.0, "default_shift": "Morning|Afternoon",
  "status": "Active|On-Leave|Suspended|Terminated",
  "email": "aiman.hakim@ems.local", "phone": "012-1110001",
  "audit_logs": [{"log_id": "...", "timestamp": "...", "actor_id": "HR-001",
                  "record_id": "EMP-10001", "field_changed": "salary",
                  "old_value": "5500.0", "new_value": "6000.0"}],
  "department": "Operations"        // Manager only
  // OR "cert_expiry": "2027-08-15"   (Cook)
  // OR "workstation": "Counter B"    (Attendant)
  // OR "toolset_id": "TOOL-M04"      (Mechanic)
}]
```
Seeded rows: EMP-10001 Aiman Hakim (Manager, Morning, Active, RM5500) · EMP-10002 Farah Nadia (Cook, Morning, Active, RM3200) · EMP-10003 Daniel Lim (Attendant, Afternoon, Active, RM2400) · EMP-10004 Ravi Kumar (Mechanic, Afternoon, Active, RM3600).

### 7.2 `data/schedules.json` — single object with roster + three collections
```json
{
  "roster_id": "ROSTER-MAIN",
  "min_roles_required": {"Cook": 1},
  "unavailable_dates": {"EMP-10004": ["2026-12-15", "2026-12-16"]},
  "assignments": [{"record_id": "SHF-1001", "emp_id": "EMP-10002", "record_date": "2026-12-10",
                   "status": "Scheduled", "created_at": "...", "record_type": "ShiftAssignment",
                   "shift_type": "Morning", "assigned_by": "HR-001", "is_swap": false,
                   "availability": "Scheduled"}],
  "attendance": [{"record_id": "ATT-1001", "emp_id": "EMP-10002", "record_date": "2026-12-09",
                  "status": "Completed", "created_at": "...", "record_type": "AttendanceRecord",
                  "shift_type": "Morning", "clock_in_time": "08:00", "clock_out_time": "18:00",
                  "is_late": false, "overtime_hours": 2.0}],
  "leave_requests": [{"record_id": "LVE-1001", "emp_id": "EMP-10004", "record_date": "2026-12-15",
                      "status": "Pending", "created_at": "...", "record_type": "LeaveRequest",
                      "leave_type": "Annual", "end_date": "2026-12-16", "days_requested": 2,
                      "decision_reason": ""}],
  "leave_balances": {"EMP-10004": 12}
}
```
`leave_balances` starts `{}`; `DEFAULT_ANNUAL_LEAVE = 14` is applied lazily in `get_leave_balance()` and decremented on Annual-leave approval.

### 7.3 `data/reports.json` — array of report objects
```json
[{
  "report_id": "REP-1001", "title": "Accounting Report 2026-11", "generated_by": "HR-001",
  "generated_at": "2026-12-09T18:23:02", "notes": "Seeded accounting report",
  "is_exported": false, "report_type": "AccountingReport",
  "pay_period": "2026-11", "gross_payroll": 15410.0,
  "cost_by_role": {"Manager": 6000.0, "Cook": 3260.0, "Attendant": 2400.0, "Mechanic": 3750.0},
  "cost_by_shift": {"Morning": 9260.0, "Afternoon": 6150.0},
  "salary_lines": [{"emp_id": "EMP-10001", "name": "Aiman Hakim", "role": "Manager",
                    "shift": "Morning", "base_salary": 5500.0, "overtime_hours": 0.0,
                    "gross_pay": 6000.0}]
}]
```
StaffingReport variant replaces the accounting keys with: `"scope": "Current"`, `"total_headcount": 4`, `"headcount_by_role": {...}`, `"headcount_by_shift": {...}`, `"role_shift_matrix": {"Manager": {"Morning": 1}, ...}`.

### 7.4 Exports (`exports/`)
- `CSV` — one line per `format_output()` line, written via `csv.writer` (UTF-8).
- `PDF` — minimal hand-rolled PDF 1.4 (Courier font, A4) produced by `_write_simple_pdf()` in `models/report_models.py`; no third-party libraries. Files: `exports/REP-####.csv` / `exports/REP-####.pdf`.

---

## 8. Complete CLI Command Glossary & Execution Guide

### 8.1 Run the app
```bash
cd ems_project
python main.py
```
### 8.2 Run the test suites
```bash
python -m tests.test_module1     # TC-E01 … TC-E05
python -m tests.test_module2     # TC-S01 … TC-S05
python -m tests.test_module3     # TC-R01 … TC-R05
python -m unittest discover tests   # all 15
```
### 8.3 Demo credentials
| User ID | Role | MFA Code |
|---|---|---|
| `HR-001` | HR Manager | `123456` |
| `MGR-001` | Manager | `654321` |

MFA locks after **5 consecutive failed attempts** (NFR-SEC-006). Unlock with `unlock_mfa` in the Report module.

### 8.4 Top-level `[EMS] >` menu
| Input | Action |
|---|---|
| `1` | Enter Module 1 (Employee Management) → `[EMPLOYEE] >` |
| `2` | Enter Module 2 (Schedule & Attendance) → `[SCHEDULE] >` |
| `3` | Enter Module 3 (Reports & Auth) → `[REPORT] >` |
| `0` | Exit (`Goodbye.`) |

### 8.5 `[EMPLOYEE] >` commands (Module 1)
| Command (alias) | Action |
|---|---|
| `create_employee` (`1`) | Add employee; asks role/name/salary/shift; optional full profile with MFA |
| `list_employees` (`2`) | List all employees (all statuses) |
| `search_employee` (`3`) | Search by `id` / `name` / `role` / `shift` |
| `modify_employee` (`4`) | Modify `salary` (MFA required) / `shift` / `contact` |
| `deactivate_employee` (`5`) | Soft-delete (status → `Terminated`) |
| `calc_pay` (`6`) | `calculate_monthly_pay(ot)` + `get_role_summary()` |
| `view_audit_logs` (`7`) | Print `audit_logs` via `format_log()` |
| `reset_demo` (`8`) | Re-seed Module 1 demo data |
| `back` / `0` / `exit` | Return to `[EMS] >` |
| `help` / `?` | Show help |

### 8.6 `[SCHEDULE] >` commands (Module 2)
| Command (alias) | Action |
|---|---|
| `assign_shift` (`1`) | Single date or range; enforces Single Shift Rule (FR-SFT-002) + role-coverage warning (FR-SFT-006) |
| `view_roster` (`2`) | All shifts / filter by date / by date+shift |
| `modify_shift` (`3`) | Swap shift Morning ↔ Afternoon (`swap_shift`) |
| `delete_shift` (`4`) | Remove a shift assignment |
| `clock_in` (`5`) | Record clock-in; auto-flags late vs `SHIFT_START_TIMES` |
| `clock_out` (`6`) | Record clock-out; computes OT = worked − 8.0h |
| `submit_leave` (`7`) | Submit Annual/Sick/Unpaid leave; Annual checks balance (default 14) |
| `process_leave` (`8`) | `approve` / `reject` (needs reason) / `modify` (new dates, auto-approve) |
| `view_records` (`9`) | List attendance + leave requests |
| `reset_demo` (`10`) | Re-seed Module 2 demo data |
| `back` / `0` / `exit` | Return to `[EMS] >` |

### 8.7 `[REPORT] >` commands (Module 3)
| Command (alias) | Action |
|---|---|
| `generate_accounting_report` (`1`) | MFA-gated; payroll costing by role/shift; saves `REP-####` |
| `generate_staffing_report` (`2`) | Headcount by role/shift + role×shift matrix (no MFA) |
| `list_reports` (`3`) | List saved reports |
| `view_report` (`4`) | Print `format_output()` + notes |
| `export_report` (`5`) | Export CSV or PDF to `exports/` (or custom path) |
| `modify_report` (`6`) | Edit report notes |
| `delete_report` (`7`) | Hard-delete a saved report |
| `filter_staffing` (`8`) | Count active staff by role [and shift] |
| `unlock_mfa` (`9`) | Reset MFA lockout/attempts for a user |
| `reset_demo` (`10`) | Re-seed Module 3 demo data |
| `back` / `0` / `exit` | Return to `[EMS] >` |
