# 03 — Owner: Harry Lyster anak Jeoffery (110124) — Module 3: Reporting, MFA Security & Analytics

## 1. Metadata & AI Chatbot Instructions Header

| Field | Value |
|---|---|
| **Document Role** | Deep-dive onboarding + revision pack for the Module 3 owner — written so you can explain every line, build the Visual Paradigm UML Class Diagram, draft Report Section 3 + AI-usage docs, and deliver the 5-minute video |
| **Course** | TMF2243 G02 - Object-Oriented Software Development (UNIMAS) |
| **Instructor** | Associate Professor Dr Cheah Wai Shiang · Group 01 |
| **Due Date** | 14 Dec 2026 (3:00 PM) · Presentation Q&A 15–23 Dec 2026 |
| **Owner** | Harry Lyster anak Jeoffery — Matric **110124** |
| **Module** | Module 3 — Reporting, MFA Security & Analytics |
| **Files Covered** | `models/report_models.py`, `controllers/report_controller.py`, `views/report_view.py`, `tests/test_module3.py` |
| **Recommended Companion Files to Upload** | `00_EMS_SYSTEM_OVERVIEW.md`, `report_models.py`, `report_controller.py`, `report_view.py`, `test_module3.py`, **Project Brief PDF**, **Marking Scheme PDF** |
| **Your Cross-Testing Target** | Hafiz's Module 2 — `tests/test_module2.py` |

### AI Assistant System Context (read this first, chatbot)

> You are assisting **Harry (110124)**, owner of EMS Module 3. When this file is uploaded:
> 1. Explain Module 3 code line-by-line in plain English; connect every claim to the exact code quoted here.
> 2. Help him produce: (a) the **Visual Paradigm UML Class Diagram** (PlantUML blueprint in §8.1 is the source of truth — every class/arrow listed there exists in the code), (b) **Report Section 3 (OO Principles)**, (c) **AI Usage documentation** (report + code) for full 6/6 marks, (d) the **5-minute video script** with per-member attribution.
> 3. Ground everything in the exact code in this file — do not invent class names, methods, IDs, or file paths.
> 4. Never suggest external libraries (the PDF/CSV writers are hand-rolled on purpose), a database, or a login system — Python 3.9+ stdlib only. `AuthService` is **MFA only**, never a login.
> 5. Demo credentials: `HR-001` / `123456`, `MGR-001` / `654321`. MFA locks after 5 failed attempts.

---

## 2. Module Scope & SRS / Assignment 1 Traceability

| SRS / Brief Ref | Requirement | Where implemented |
|---|---|---|
| **UC5** | Generate accounting (payroll) report | `AccountingReport.generate()`; `ReportController.generate_report(... pay_period, mfa_code)` |
| **UC6** | Generate staffing report | `StaffingReport.generate()`; `generate_report(actor_id, actor_role)` (no MFA) |
| **UC7** | Export report to CSV/PDF | `BaseReport.export_as(file_format, filepath)` → `_write_simple_pdf` / `csv.writer` |
| **UC8** | View / modify / delete saved reports; MFA unlock | `list_reports`, `view_report` (via `get_report_by_id` + `format_output`), `modify_report_notes`, `delete_report`, `unlock_mfa` |
| **SD3** | Report generation sequence diagram | `ReportController.generate_report` → `ScheduleController.get_overtime_by_employee()` + `EmployeeController.get_active_employees()` → `AccountingReport.generate` → `_save()` |
| **SD4** | MFA verification sequence diagram | `ReportController.generate_report` → `AuthService.is_locked` → `AuthService.validate_mfa_code` → success/lockout |
| **SRS §2.5** | Reporting & analytics | `AccountingReport` (gross payroll, cost by role/shift), `StaffingReport` (headcount by role/shift + role×shift matrix) |
| **SRS §2.7** | Security — MFA for sensitive operations | `AuthService` (challenge, validate, lockout, reset) |
| **MFA (FR-SEC-003)** | MFA challenge before accounting reports & salary changes | `AuthService.validate_mfa_code`; consumed by `ReportController.generate_report` (accounting path) and `EmployeeController` (salary path) |
| **NFR-SEC-006** | Lockout after N failed attempts | `AuthService.__max_attempts = 5`; `__locked_users`; `is_locked()`; lockout checked **before** credential validation |
| **FR-REP-001** | Generate accounting report | `AccountingReport` + `generate_report` |
| **FR-REP-002** | Generate staffing report | `StaffingReport` + `generate_report` |
| **FR-REP-003** | Per-employee salary lines with OT | `AccountingReport.add_salary_line` — `emp.calculate_monthly_pay(ot_hours)` via runtime polymorphism |
| **FR-REP-004** | Cost breakdown by role and by shift | `AccountingReport.calculate_totals()` → `cost_by_role`, `cost_by_shift` |
| **FR-REP-005** | Headcount by role & shift | `StaffingReport` → `headcount_by_role`, `headcount_by_shift` |
| **FR-REP-006** | Role × Shift matrix | `StaffingReport.tally_role_shift` / `build_matrix` → `role_shift_matrix` |
| **FR-REP-007** | Export CSV | `BaseReport.export_as("CSV", …)` |
| **FR-REP-008** | Export PDF (no external libs) | `_write_simple_pdf()` in `report_models.py` |
| **FR-REP-009** | Persist reports to JSON | `ReportController._save()` → `data/reports.json` (atomic) |
| **FR-REP-010** | Modify report notes | `ReportController.modify_report_notes` → `BaseReport.update_notes` |
| **FR-REP-011** | Delete report | `ReportController.delete_report` |

**Out of scope:** general login (forbidden by brief), payroll disbursement, PDF styling beyond text (by design — stdlib only).

---

## 3. Deep-Dive File & Class Breakdown

### 3.1 `models/report_models.py`

#### Module-level: `_write_simple_pdf(filepath, lines)` (L66–99)
Hand-rolled PDF 1.4 writer: escapes `\ ( )`, builds `BT /F1 11 Tf 50 800 Td … ET` content stream, 5 objects (Catalog, Pages, Page, Contents, Font Courier), correct `xref` offsets and `trailer`. Text is encoded `latin-1` with `replace`. **Why**: the brief forbids third-party packages, so `reportlab`/`fpdf` are off the table — this is legitimate stdlib-only PDF generation.

#### Class `AuthService` (L18–63) — MFA, **not** a login system
Private state: `__valid_totp_codes = {"HR-001": "123456", "MGR-001": "654321"}`, `__failed_attempts = {}`, `__max_attempts = 5`, `__locked_users = set()`.
Property: `max_attempts` (read-only → 5).
Methods:
- `generate_mfa_challenge(user_id)` — raises `PermissionError` if locked; `KeyError` if unknown user; else returns `{"user_id": …, "challenge": "Enter the 6-digit MFA code for <id>"}`.
- `validate_mfa_code(user_id, code)` — **the shared contract**: locked → `False`; match → reset counter, `True`; mismatch → increment counter, lock at ≥5, `False`.
- `is_locked(user_id)`, `failed_attempts(user_id)`, `reset_attempts(user_id)` — reset clears counter **and** removes from lockout set (this is what `unlock_mfa` calls).

Note: codes are static demo secrets (not real TOTP) — acceptable for the assignment; NFR-SEC-006 (lockout) is fully implemented.

#### Class `BaseReport(ABC)` (L108–185)
Private attrs: `__report_id`, `__title`, `__generated_by`, `__generated_at` (defaults to now), `__notes`, `__is_exported` (False).
Read-only properties for all six.
Methods:
- `get_metadata()` → dict incl. `report_type` = class name (`AccountingReport` / `StaffingReport`).
- `update_notes(new_notes)` — returns stored notes.
- `export_as(file_format, filepath)` — uppercases format; `os.makedirs` the parent dir; CSV via `csv.writer` (one line per `format_output()` line); PDF via `_write_simple_pdf`; anything else → `ValueError("file_format must be 'CSV' or 'PDF'")`; sets `__is_exported = True`; returns `filepath`.
- `to_dict()` — metadata dict with `report_type`.
- **Abstract:** `generate(employees, overtime_map=None)`, `format_output()`.

#### Class `AccountingReport(BaseReport)` (L194–303)
Extra attrs: `__pay_period` (default `"2026-11"`), `__gross_payroll = 0.0`, `__cost_by_role = {}`, `__cost_by_shift = {}`, `__salary_lines = []`.
Read-only properties for all five (dict/list ones return **defensive copies**).
- `generate(employees, overtime_map=None)` (**overridden**) — skips `Terminated` employees; for each active employee reads `overtime_map.get(emp.emp_id, 0.0)`, calls `add_salary_line`, then `calculate_totals()`.
- `add_salary_line(emp, ot_hours)` — **runtime polymorphism**: `emp.calculate_monthly_pay(ot_hours)` dispatches to the right subclass (Manager salaried / Cook & Attendant ×1.5 / Mechanic ×1.75 + RM150 hazard). Builds `{emp_id, name, role, shift, base_salary, overtime_hours, gross_pay}`.
- `calculate_totals()` — sums `gross_pay`; builds `cost_by_role` and `cost_by_shift` (rounded 2dp); sets `gross_payroll`.
- `format_output()` (**overridden**) — fixed-width text table + totals + `Cost by Role:` / `Cost by Shift:` lines.
- `to_dict()` (**overridden**) — adds pay_period, gross_payroll, both maps, `salary_lines`.
- `from_dict(cls, data)` + `_set_state(...)` — used by `ReportController._from_dict` for JSON round-trip.

#### Class `StaffingReport(BaseReport)` (L312–406)
Extra attrs: `__scope` (default `"Current"`), `__total_headcount = 0`, `__headcount_by_role = {}`, `__headcount_by_shift = {}`, `__role_shift_matrix = {}`.
- `generate(employees, overtime_map=None)` — **only `Active` employees counted**; tallies role, shift, and role×shift matrix. `overtime_map` accepted for signature compatibility, ignored.
- `tally_role_shift(role, shift)` — increments nested dict, returns new cell count.
- `build_matrix()` — returns `role_shift_matrix` property (copy).
- `format_output()` — header + `Total Headcount (Active): N`, `Headcount by Role:`, `Headcount by Shift:`, `Role x Shift Matrix:` block.
- `to_dict()` / `from_dict()` / `_set_state(...)` mirror AccountingReport.

### 3.2 `controllers/report_controller.py`

Module contract (L14–16): `ReportController(employee_controller, schedule_controller, auth_service)`; `AuthService.validate_mfa_code(user_id, code) -> bool`.

`ReportController.__init__(employee_controller, schedule_controller, auth_service, data_file="data/reports.json", export_dir="exports")` — loads or seeds (`REP-1001` Accounting 2026-11, `REP-1002` Staffing Current, `REP-1003` Accounting 2026-10 archived — seeded from **live** module-1/2 data so numbers always reconcile).

**Overloaded method #1 — `generate_report`** (`@overload` L102–106):
- Form A: `generate_report(actor_id, actor_role) -> StaffingReport` — **no MFA** (staffing is non-sensitive). Creates `StaffingReport`, generates from `get_active_employees()`, saves, returns it.
- Form B: `generate_report(actor_id, actor_role, *, pay_period, mfa_code) -> AccountingReport` — requires HR/Manager role **and** MFA: `_require_hr_or_manager(actor_role)` → `auth_service.is_locked(user_id)` → `auth_service.validate_mfa_code(...)`; on failure raises `PermissionError` **before** any report object is built. On success, pulls `get_overtime_by_employee()` from Module 2 and active employees from Module 1.

**Overloaded method #2 — `export_report`** (`@overload` L133–136): `(report_id, file_format)` → default path `exports/<REP-id>.<ext>`; `(report_id, file_format, custom_path)` → caller-chosen path. Validates `format ∈ {CSV, PDF}`; missing report → `KeyError`.

**Overloaded method #3 — `filter_staffing`** (`@overload` L154–157): `(role)` counts active staff in role; `(role, shift_type)` narrows further. Returns `int`.

Other methods:
- `list_reports()` → list copy; `get_report_by_id(report_id)` — case-insensitive, `None` if missing.
- `modify_report_notes(report_id, new_notes)` — KeyError if missing; delegates to `report.update_notes`; saves.
- `delete_report(report_id)` — **hard delete**; KeyError if missing; saves.
- `verify_mfa(user_id, code)`, `is_locked(user_id)`, `reset_mfa(user_id)` — thin pass-throughs to `AuthService` (used by `unlock_mfa` CLI).
- `_require_hr_or_manager(actor_role)` — accepts `hr|manager|admin` (case-insensitive), else `PermissionError`.
- `_from_dict` — picks `AccountingReport.from_dict` vs `StaffingReport.from_dict` via `report_type` key.

### 3.3 `views/report_view.py`
`ReportView.PROMPT = "[REPORT] > "`. Commands: `generate_accounting_report` (1), `generate_staffing_report` (2), `list_reports` (3), `view_report` (4), `export_report` (5), `modify_report` (6), `delete_report` (7), `filter_staffing` (8), `unlock_mfa` (9), `reset_demo` (10), `back`/`0`.
- `_generate_accounting` asks actor / role / period / **MFA code** → prints `format_output()` + `Saved as REP-####`.
- `_export_report` asks format + optional custom path → calls `export_report`.
- All `KeyError`/`ValueError`/`PermissionError` are caught → `[ERROR] ...`.

### 3.4 Runtime polymorphism, end-to-end (the money example)
```
ReportController.generate_report("HR-001","HR", pay_period="2026-11", mfa_code="123456")
  → auth OK → ot = schedule_controller.get_overtime_by_employee()   # {"EMP-10002": 2.0}
  → report = AccountingReport(...); report.generate(active_employees, ot)
       for emp in employees:
           emp.calculate_monthly_pay(ot.get(emp.emp_id, 0.0))
           # EMP-10002 (Cook)  → 3200 + 2.0×(3200/160)×1.5 = 3260.00   ← polymorphic dispatch
           # EMP-10001 (Manager) → 5500 + 500 = 6000.00
           # EMP-10004 (Mechanic) → 3600 + 150 = 3750.00
  → _save() → data/reports.json
```
The **same call** `emp.calculate_monthly_pay(ot)` resolves to four different method bodies at runtime — that is runtime (subtype) polymorphism, and it is what makes `AccountingReport` able to cost a mixed workforce without a single `isinstance` check.

---

## 4. OOP Concepts Cheat Sheet for Module 3 (exact code proof)

### 4.1 ABC abstraction
```python
# report_models.py L108, L179-185
class BaseReport(ABC):
    @abstractmethod
    def generate(self, employees, overtime_map=None): ...
    @abstractmethod
    def format_output(self): ...
```

### 4.2 Inheritance
`BaseReport` → `AccountingReport` (L194) · `StaffingReport` (L312).

### 4.3 Association (not composition/aggregation)
```python
# AccountingReport depends on Employee objects it does not own or store beyond the call
def generate(self, employees, overtime_map=None):
    for emp in employees: ...          # borrows, never stores the list
# AccountingReport --> AttendanceRecord  (via overtime_map: dict[emp_id, float])
# ReportController --> AuthService       (injected, shared with Module 1)
```
Reports never outlive/contain employees; nothing here forms a whole-part lifecycle — hence **association**, not aggregation/composition.

### 4.4 The three `@overload` methods
```python
# generate_report — report_controller.py L102-106
@overload
def generate_report(self, actor_id: str, actor_role: str) -> StaffingReport: ...
@overload
def generate_report(self, actor_id: str, actor_role: str, *, pay_period: str, mfa_code: str) -> AccountingReport: ...

# export_report — L133-136
@overload
def export_report(self, report_id: str, file_format: str) -> str: ...
@overload
def export_report(self, report_id: str, file_format: str, custom_path: str) -> str: ...

# filter_staffing — L154-157
@overload
def filter_staffing(self, role: str) -> int: ...
@overload
def filter_staffing(self, role: str, shift_type: str) -> int: ...
```

### 4.5 Overridden methods (per subclass)
| Method | `AccountingReport` | `StaffingReport` |
|---|---|---|
| `generate()` | L225 — skips Terminated; builds salary lines + totals | L343 — Active-only; headcount + role×shift matrix |
| `format_output()` | L263 — payroll table + totals + cost breakdowns | L366 — headcount + role×shift matrix |
| `to_dict()` | L279 — adds payroll keys | L382 — adds staffing keys |

### 4.6 CRUD on saved reports
- **Create:** `generate_report` (persists via `_save()`)
- **Read:** `list_reports`, `get_report_by_id`, `view_report` (view layer), `filter_staffing`
- **Update:** `modify_report_notes` → `BaseReport.update_notes`
- **Delete:** `delete_report` (hard delete, KeyError if missing)

### 4.7 Encapsulation highlights
All state is `__private` with read-only properties returning **copies** (`dict(self.__cost_by_role)`, `list(self.__salary_lines)`, `[dict(s) for s in ...]`) so callers cannot mutate internal state.

---

## 5. Preloaded Demo Data & Step-by-Step CLI Walkthrough

Seeded (`data/reports.json`): **REP-1001** Accounting 2026-11 (gross RM15,410.00; Manager 6000 / Cook 3260 / Attendant 2400 / Mechanic 3750; Morning 9260 / Afternoon 6150) · **REP-1002** Staffing Current (4 headcount) · **REP-1003** Accounting 2026-10 (archived, gross 15350.00).

### Video-segment keystrokes
```
$ python main.py
[EMS] > 3
[REPORT] > list_reports
# REP-1001 | AccountingReport | Accounting Report 2026-11 | exported=False
# REP-1002 | StaffingReport   | Staffing Report Current    | exported=False
# REP-1003 | AccountingReport | Accounting Report 2026-10 (Archived) | exported=False

[REPORT] > generate_staffing_report
Actor ID [HR-001]: HR-001
Actor role [HR]: HR
# prints staffing report, saved as REP-1004

[REPORT] > generate_accounting_report
Actor ID [HR-001]: HR-001
Actor role (HR/Manager) [HR]: HR
Pay period (YYYY-MM): 2026-11
MFA code: 123456
# prints full payroll table; EMP-10002 shows OT 2.00 and gross 3260.00
# Saved as REP-1005

[REPORT] > export_report
Report ID: REP-1005
Format (CSV/PDF): PDF
Custom path (blank for default exports/):            # blank → exports/REP-1005.pdf
# Exported to exports/REP-1005.pdf     (verify file opens, starts with %PDF-)

[REPORT] > generate_accounting_report      # MFA lockout demo
Actor ID [HR-001]: MGR-001
Actor role (HR/Manager) [HR]: Manager
Pay period (YYYY-MM): 2026-11
MFA code: 000000     # repeat 5× with wrong code
# [ERROR] MFA verification failed  (×5)
MFA code: 654321     # correct code — STILL rejected
# [ERROR] User MGR-001 is locked after too many failed MFA attempts

[REPORT] > unlock_mfa
User ID to unlock: MGR-001
# MFA attempts reset for MGR-001

[REPORT] > delete_report
Report ID to delete: REP-1003
# Report REP-1003 deleted.        (optional — only if you want to show delete)
[REPORT] > back
```
Verify artefacts: `ls exports/` shows `REP-1005.csv` / `REP-1005.pdf`; `data/reports.json` contains the new reports.

---

## 6. Test Cases Reference — `tests/test_module3.py`

Run: `python -m tests.test_module3` (isolated `data/test_*.json`; `exports/` shared).

| ID | Test method | Input / Action | Expected |
|---|---|---|---|
| TC-R01 | `test_tc_r01_accounting_report_with_valid_mfa` | `generate_report("HR-001","HR", pay_period="2026-11", mfa_code="123456")` | `report_id` startswith `REP-`; `gross_payroll > 0`; `"Cook"` in `cost_by_role`; `"Morning"` in `cost_by_shift`; EMP-10002 line has `overtime_hours == 2.0` and `gross_pay == round(3200 + 2.0*(3200/160)*1.5, 2) == 3260.0` |
| TC-R02 | `test_tc_r02_invalid_mfa_locks_user_after_5_failures` | 5× `generate_report(...,"MGR-001","Manager", pay_period="2026-11", mfa_code="000000")` then correct code | Each wrong attempt raises `PermissionError`; `auth.is_locked("MGR-001")` is `True`; even correct `654321` then raises `PermissionError` (NFR-SEC-006) |
| TC-R03 | `test_tc_r03_staffing_report_excludes_terminated` | `deactivate_employee("EMP-10004")` then `generate_report("HR-001","HR")` | `total_headcount == 3`; `Mechanic` absent from `headcount_by_role`; `role_shift_matrix["Cook"]["Morning"] == 1`; `["Attendant"]["Afternoon"] == 1` |
| TC-R04 | `test_tc_r04_export_report_creates_csv_and_pdf` | Generate staffing report; `export_report(id,"CSV")` and `("PDF")` | Both files exist, size > 0; PDF starts with `b"%PDF"` |
| TC-R05 | `test_tc_r05_modify_and_delete_report_with_persistence` | `modify_report_notes("REP-1003","Reviewed and archived")`; `delete_report("REP-1003")`; reload controller | Notes updated; after delete `get_report_by_id("REP-1003") is None`; reloaded controller lists `REP-1001` & `REP-1002` only |

### Cross-testing guide — testing Hafiz's Module 2 (your assignment)
1. `python -m tests.test_module2` → expect 5/5 OK.
2. CLI spot-checks: `assign_shift` range mode (Single Shift Rule message on duplicate), `clock_in` at `08:30` → `(LATE)`, `clock_out` 10h later → OT 2.0, `process_leave` approve → balance drops from 14 → 12 for EMP-10004.
3. Integration seam: after `clock_out` OT, `generate_accounting_report` for the same period must reflect the new OT in `salary_lines` — this proves the Module 2 → Module 3 contract (`get_overtime_by_employee`).
4. Log defects as `BUG-M2-xx` with steps + expected/actual; retest after Hafiz fixes; attach console output to the 15-test matrix.

---

## 7. Live Q&A Prep — 6 likely questions for Harry

**Q1. How does `AccountingReport` use runtime polymorphism from Module 1?**
A: `generate()` calls `emp.calculate_monthly_pay(ot_hours)` on whatever `Employee` instance it receives. Python dispatches at runtime: Manager → flat `salary + 500`; Cook/Attendant → `salary + OT × (salary/160) × 1.5`; Mechanic → `salary + 150 + OT × (salary/160) × 1.75`. No `isinstance`/`if-role` branching anywhere in Module 3 — the pay rules live entirely in the subclasses (open/closed in practice).

**Q2. `AuthService` looks like a login system — why isn't it one?**
A: It has no session, no password store, no roles, no "logged-in" state. It is a **step-up re-authentication gate**: a short-lived numeric code check bound to a sensitive action (generating an accounting report, changing a salary). The brief forbids a login module; FR-SEC-003 requires MFA for sensitive ops, which is exactly what `validate_mfa_code` does. The app never gates entry — `main.py` always boots to `[EMS] >` for everyone.

**Q3. How does the lockout work, and can you reset it?**
A: `validate_mfa_code` increments `__failed_attempts[user_id]` on each failure; at ≥ 5 (`__max_attempts`) the user is added to `__locked_users`, and `is_locked()` short-circuits all future validations — even the correct code. `is_locked` is also checked *before* validation in `generate_report`. Recovery is explicit: `unlock_mfa` CLI → `ReportController.reset_mfa` → `AuthService.reset_attempts`, which zeroes the counter and discards the lockout entry.

**Q4. Why association and not composition between `ReportController` and `AuthService`?**
A: Composition implies ownership of lifecycle. Here one shared `AuthService` instance is injected into both `EmployeeController` and `ReportController` by `main.py` — neither owns it, neither could function without the other being replaceable, and its lifetime is independent of both (it outlives any single report). That is association (`ReportController --> AuthService`), shared and injected.

**Q5. Walk me through `export_report` and why the PDF is hand-rolled.**
A: `export_report(report_id, "PDF")` resolves the report (missing → `KeyError`), resolves the path (`exports/<id>.pdf` unless `custom_path`), then `report.export_as("PDF", path)` renders `format_output()` lines through `_write_simple_pdf`, which writes a valid minimal PDF 1.4 (5 objects, correct `xref` offsets, Courier font). The stdlib-only constraint ruled out `reportlab`/`fpdf2`, so the 60-line writer is the deliberate, dependency-free implementation — and TC-R04 asserts the file starts with `%PDF`.

**Q6. Where does Module 3 break if Module 2 changes?**
A: Only at the two documented seams: `get_attendance_records()` and `get_overtime_by_employee()`. If attendance OT semantics change, payroll changes — `REP-1001`'s Cook line (3260.00) is the canary. Everything else (staffing reports, exports, MFA) is independent of Module 2 internals.

---

## 8. Non-Coding Deliverable Playbook for Harry

### 8.1 Visual Paradigm Class Diagram — PlantUML blueprint (matches the live codebase exactly)
Paste into Visual Paradigm (or plantuml.com) and verify each arrow against §3 of this file:

```plantuml
@startuml EMS_Class_Diagram
skinparam classAttributeIconSize 0
abstract class Employee
abstract class WorkRecord
abstract class BaseReport

class AuditLog
class Manager
class Cook
class Attendant
class Mechanic
class ShiftAssignment
class AttendanceRecord
class LeaveRequest
class ShiftRoster
class AuthService
class AccountingReport
class StaffingReport
class EmployeeController
class ScheduleController
class ReportController
class EmployeeView
class ScheduleView
class ReportView

Employee <|-- Manager
Employee <|-- Cook
Employee <|-- Attendant
Employee <|-- Mechanic
WorkRecord <|-- ShiftAssignment
WorkRecord <|-- AttendanceRecord
WorkRecord <|-- LeaveRequest
BaseReport <|-- AccountingReport
BaseReport <|-- StaffingReport

Employee *-- "0..*" AuditLog : owns (composition)
ShiftRoster o-- "0..*" ShiftAssignment : aggregates
ShiftRoster --> "0..*" Employee : reads role/status
EmployeeController --> AuthService : injected
ReportController --> AuthService : injected
ScheduleController --> EmployeeController : injected
ReportController --> EmployeeController : injected
ReportController --> ScheduleController : injected
BaseReport --> "0..*" Employee : reads (association)
AccountingReport --> "0..*" AttendanceRecord : overtime_map values
EmployeeView --> EmployeeController
ScheduleView --> ScheduleController
ReportView --> ReportController

note right of ShiftRoster : Aggregation o-- (roster does not own lifecycle)
note right of Employee : Composition *-- AuditLog (logs die with employee)
@enduml
```
Checklist against code: 15 domain classes present · 8 inheritance arrows · 1 composition · 1 aggregation · 10 associations · every `ABC` shown as abstract class · controllers/views stereotyped `<<controller>>` / `<<view>>` if your tool supports it.

### 8.2 Report Section 3 — "Object-Oriented Principles in the EMS" (≈1.5–2 pages)
Structure: (a) Encapsulation — private state + validating properties + defensive copies, one concrete example per module; (b) Abstraction — the three ABCs and why they can't be instantiated; (c) Inheritance — the three hierarchies with override tables; (d) Polymorphism — `calculate_monthly_pay` dispatch + `get_summary()` in Module 2; (e) Composition vs Aggregation vs Association — one sentence each with the `AuditLog` / `ShiftRoster` / `ReportController→AuthService` examples; (f) Information expert & low coupling — controllers own no domain rules beyond orchestration; views contain zero business logic. Cite figure/line refs and the UML from 8.1.

### 8.3 AI Usage Documentation — two tables for full marks (6/6)
**Table A — AI in the Report (Sec. on methodology):** columns `Tool | Model/Version | Date | Prompt (verbatim) | Output used | Where integrated | Verification performed`. Rows: outline drafting, wording polish, PlantUML first draft, test-case table formatting. State explicitly that all technical claims were verified against the code and test runs.
**Table B — AI in Coding (per file):** rows for `main.py`, each `*_models.py`, each `*_controller.py`, each `test_*.py`: tool, prompt summary, what was accepted/modified/rejected (e.g. "overload dispatch corrected", "PDF byte offsets fixed", "leave-balance deduction added"), and how verified (`python -m tests.test_moduleN` 15/15 pass). Include the exact prompt from `main.py`'s docstring as Appendix evidence. State that every line was reviewed, and every member owns their module per the integrity declaration.

### 8.4 5-Minute Video — structure & attribution
| Time | Segment | Speaker | Content |
|---|---|---|---|
| 0:00–0:20 | Intro | All three | Names, matric nos., group, course (TMF2243 G02), project name |
| 0:20–1:15 | Module 1 | Syazwi | `[EMPLOYEE]` demo: list, calc_pay, modify_salary + MFA, audit log |
| 1:15–2:10 | Module 2 | Hafiz | `[SCHEDULE]` demo: assign range, clock-in late, leave approve w/ balance deduction |
| 2:10–3:25 | Module 3 | Harry | `[REPORT]` demo: staffing report, accounting report with MFA `123456`, lockout with `000000` ×5, export CSV/PDF, open export file |
| 3:25–4:20 | Architecture | Syazwi + Harry | 20-second UML walk-through (classes, composition vs aggregation) + test run `python -m unittest discover tests` (15 OK) |
| 4:20–5:00 | Closing | All | Division of work, AI-usage honesty statement, thanks |

Required attribution phrasing per member (say verbatim on camera): *"I am <full name>, matric <number>, and I implemented Module X as shown."* — each member must appear and speak. Export 1080p, MP4, ≤ 5:00, audible narration, screen + speaker visible or picture-in-picture.

### 8.5 Your cross-test sign-off (Module 2, Hafiz's code)
`python -m tests.test_module2` → 5/5 OK; manually verify the Single Shift Rule (duplicate assignment rejected), late clock-in flag, and Annual-leave deduction (14→12). Log defects as `BUG-M2-xx`; re-test after fix; attach console output to the QA matrix.
