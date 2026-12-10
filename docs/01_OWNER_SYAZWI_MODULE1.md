# 01 — Owner: Muhammad Danish Syazwi bin Syaifullizan (113237) — Module 1: Core Employee & Role Management

## 1. Metadata & AI Chatbot Instructions Header

| Field | Value |
|---|---|
| **Document Role** | Deep-dive onboarding + revision pack for the Module 1 owner (also the full-codebase implementer and Module 3 cross-tester) |
| **Course** | TMF2243 G02 - Object-Oriented Software Development (UNIMAS) |
| **Instructor** | Associate Professor Dr Cheah Wai Shiang · Group 01 |
| **Due Date** | 14 Dec 2026 (3:00 PM) · Presentation Q&A 15–23 Dec 2026 |
| **Owner** | Muhammad Danish Syazwi bin Syaifullizan — Matric **113237** |
| **Module** | Module 1 — Core Employee & Role Management (+ full codebase implementation & `main.py` integration + Technical Walkthrough Lead) |
| **Files Covered** | `models/employee_models.py`, `controllers/employee_controller.py`, `views/employee_view.py`, `tests/test_module1.py`, `main.py` |
| **Recommended Companion Files to Upload** | `00_EMS_SYSTEM_OVERVIEW.md`, `employee_models.py`, `employee_controller.py`, `employee_view.py`, `test_module1.py`, `main.py` (+ SRS PDF / Marking Scheme PDF when drafting report sections) |
| **Your Cross-Testing Target** | Harry's Module 3 — `tests/test_module3.py` |

### AI Assistant System Context (read this first, chatbot)

> You are assisting **Syazwi (113237)**, owner of EMS Module 1. When this file is uploaded:
> 1. Ground every answer in the exact code quoted here — do not invent method names, attributes, or file paths.
> 2. Module 1 = Employee domain: `Employee` ABC + 4 role subclasses, `AuditLog`, `EmployeeController` (CRUD + soft-delete + MFA-gated salary change), `EmployeeView` CLI.
> 3. If asked to draft Syazwi's report sections or video script, keep his voice: he is the **Technical Walkthrough Lead** and implemented the full codebase integration (`main.py`).
> 4. Never suggest external libraries, a database, or a login system — Python 3.9+ stdlib only.
> 5. Demo credentials: `HR-001` / `123456`, `MGR-001` / `654321`.

---

## 2. Module Scope & SRS / Assignment 1 Traceability

| SRS / Brief Ref | Requirement | Where implemented |
|---|---|---|
| UC1 | Manage employee records (add / search / modify / deactivate) | `EmployeeController.add_employee`, `search_employee`, `modify_employee`, `deactivate_employee`; `EmployeeView` commands `create_employee`, `search_employee`, `modify_employee`, `deactivate_employee` |
| SRS §2.1 | Employee Management — employee lifecycle, roles, salary, contact, status | All of Module 1 |
| SRS §2.4 | Role-based behaviour / role-specific pay rules | `Manager` / `Cook` / `Attendant` / `Mechanic` — per-role `calculate_monthly_pay`, `get_role_summary`, role meta (`department`, `cert_expiry`, `workstation`, `toolset_id`) |
| FR-EMP-001 | Add employee with validated fields | `add_employee` + `_validate_name/_validate_salary/_validate_shift/_validate_status/_validate_email` |
| FR-EMP-002 | Search employees by ID / name / role / shift | `search_employee` (3 `@overload` forms) |
| FR-EMP-003 | Modify employee details (salary, shift, contact) | `modify_employee` (3 `@overload` forms) |
| FR-EMP-004 | Soft-delete (terminate) employee; audit retained | `deactivate_employee` → `Employee.deactivate()` sets `status="Terminated"`; record retained |
| FR-EMP-005 | Payroll calculation per role | `calculate_monthly_pay` overrides (salaried Manager vs OT-hourly Cook/Attendant/Mechanic) |
| FR-EMP-006 | Audit trail of changes | `AuditLog` + `Employee.add_audit_entry` / `get_audit_logs` / `update_salary` / `update_shift` / `update_contact` / `update_status` / `deactivate` |
| FR-EMP-007 | Role summary display | `get_role_summary()` overridden per subclass |
| FR-EMP-008 | Persist employees to JSON | `EmployeeController._save()` / `_load()` → `data/employees.json` (atomic `os.replace`) |
| FR-ROL-001 | Four roles with distinct attributes/behaviour | `Manager`, `Cook`, `Attendant`, `Mechanic` |
| FR-ROL-002 | Role-specific validation & metadata | Per-subclass `__init__` (`cert_expiry` date check, `workstation`/`toolset_id`/`department` non-empty) |
| FR-ROL-003 | Role-aware rehydration from JSON | `ROLE_CLASS_MAP` + `employee_from_dict()` |
| FR-SEC-003 | MFA for sensitive actions (salary change) | `modify_employee(new_salary=…, mfa_code=…)` → `_verify_mfa` → `AuthService.validate_mfa_code` |
| FR-SEC-007 | Actor attribution on every change | `actor_id` param on all mutators; stored in `AuditLog.actor_id`; defaults to `self.actor_id` (`"HR-001"`) |
| FR-SEC-008 | Failed MFA must not mutate data | `_verify_mfa` raises `PermissionError` **before** any mutation/save |

**Out of scope for Module 1:** shift/attendance/leave logic (Module 2), reports/MFA service implementation (Module 3 — Module 1 only *consumes* `AuthService`).

---

## 3. Deep-Dive File & Class Breakdown

### 3.1 `models/employee_models.py`

Module constant: `STANDARD_MONTHLY_HOURS = 160.0` (L10) — used by all hourly `_hourly_rate()` implementations.

#### Class `AuditLog` (L17–86) — plain class, not ABC
Private attrs: `__log_id`, `__timestamp`, `__actor_id`, `__record_id`, `__field_changed`, `__old_value`, `__new_value` (7).
Properties (read-only): `log_id`, `timestamp`, `actor_id`, `record_id`, `field_changed`, `old_value`, `new_value`.
Methods:
- `format_log()` → `"[<ts>] <actor> changed <field> on <record>: '<old>' -> '<new>'"` (L55)
- `get_diff()` → `{"field": …, "old": …, "new": …}` (L59)
- `matches_record(target_id) -> bool` (L62)
- `to_dict()` / `from_dict(cls, data)` (L65 / L77)

#### Class `Employee(ABC)` (L93–284)
Class constants: `VALID_SHIFTS = ("Morning", "Afternoon")`, `VALID_STATUSES = ("Active", "On-Leave", "Suspended", "Terminated")`, `STANDARD_MONTHLY_HOURS = 160.0`.

Private attrs (10): `__emp_id`, `__first_name`, `__last_name`, `__salary`, `__default_shift`, `__status`, `__email`, `__phone`, `__role`, `__audit_logs` (list, composition).

Validators:
- `_validate_name(value, field)` (staticmethod) — non-empty after strip, else `ValueError`.
- `_validate_salary(value)` (staticmethod) — `float()` coercion, must be `> 0`.
- `_validate_shift(cls, value)` / `_validate_status(cls, value)` (classmethods) — membership in `VALID_SHIFTS` / `VALID_STATUSES`.
- `_validate_email(value)` (staticmethod) — regex `^[^@\s]+@[^@\s]+\.[^@\s]+$`; empty allowed.

Properties: `emp_id` (RO), `first_name` (RW), `last_name` (RW), `salary` (RW, validated), `default_shift` (RW, validated), `status` (RW, validated), `email` (RW, validated), `phone` (RW), `role` (RO), `is_active` (RO bool, `status == "Active"`).

Methods:
- `get_full_name()` → `"First Last"` (L214)
- `add_audit_entry(actor_id, field_changed, old_value, new_value)` → creates `AuditLog` with id `LOG-<yyyymmddHHMMSSffffff>`, appends to `__audit_logs`, returns the entry (L217)
- `get_audit_logs()` → **defensive copy** `list(self.__audit_logs)` (L230)
- `set_audit_logs(logs)` — used by `employee_from_dict` to rehydrate (L233)
- `update_salary(new_salary, actor_id)` / `update_shift(new_shift, actor_id)` / `update_contact(email, phone, actor_id)` / `update_status(new_status, actor_id)` — validate → mutate → write audit entry (L236–255)
- `deactivate(actor_id)` — raises `ValueError` if already `Terminated`; else sets status and audits (L257)
- `@abstractmethod calculate_monthly_pay(overtime_hours=0.0)` (L264) · `@abstractmethod get_role_summary()` (L268)
- `to_dict()` — serialises everything incl. `audit_logs` (L272)

#### `Manager(Employee)` (L292–323)
Extra: `SUPERVISORY_ALLOWANCE = 500.00`; `__department` (default `"Administration"`, setter rejects empty).
Overrides: `calculate_monthly_pay` → `round(salary + 500.00, 2)` (OT ignored); `get_role_summary` → `"Manager - Name | Dept: X | Allowance: RM500.00"`; `to_dict` adds `department`.

#### `Cook(Employee)` (L331–371)
Extra: `OVERTIME_MULTIPLIER = 1.5`; `__cert_expiry` (validated `YYYY-MM-DD` via `_validate_date`).
`_hourly_rate()` = `salary / STANDARD_MONTHLY_HOURS`.
Overrides: `calculate_monthly_pay` → `salary + max(0, OT) * hourly * 1.5`; `get_role_summary` includes cert expiry; `to_dict` adds `cert_expiry`. Default `default_shift="Morning"`.

#### `Attendant(Employee)` (L379–414)
Extra: `OVERTIME_MULTIPLIER = 1.5`; `__workstation` (default `"Front Counter"`, non-empty).
Default `default_shift="Afternoon"`. Same OT formula as Cook. `to_dict` adds `workstation`.

#### `Mechanic(Employee)` (L422–458)
Extra: `HAZARD_ALLOWANCE = 150.00`; `OVERTIME_MULTIPLIER = 1.75`; `__toolset_id` (default `"TOOL-A01"`, non-empty). Default shift `"Afternoon"`.
`calculate_monthly_pay` → `salary + 150.00 + max(0, OT) * hourly * 1.75`. `to_dict` adds `toolset_id`.

#### Module-level helpers
- `ROLE_CLASS_MAP = {"Manager": Manager, "Cook": Cook, "Attendant": Attendant, "Mechanic": Mechanic}` (L461)
- `employee_from_dict(data)` (L469) — rehydrates the correct subclass from the `role` key; unknown role → `ValueError`; restores `audit_logs` via `AuditLog.from_dict`.

### 3.2 `controllers/employee_controller.py`

Module docstring contract (L17–20): `get_all_employees()`, `get_active_employees()`, `get_employee_by_id(emp_id)`.

Class `EmployeeController` (L28). `__init__(data_file="data/employees.json", auth_service=None, actor_id="HR-001")` — stores deps, `_load()`; if store empty **and file missing**, `seed_default_data()`.

Persistence:
- `_load()` — tolerates missing/corrupt JSON (falls back to `[]`).
- `_save()` — writes to `<file>.tmp` then `os.replace()` (atomic).
- `reset_data(seeded=True)` — wipe + re-seed.
- `seed_default_data()` — EMP-10001 Aiman Hakim (Manager, Morning, RM5500, Operations), EMP-10002 Farah Nadia (Cook, Morning, RM3200, cert 2027-08-15), EMP-10003 Daniel Lim (Attendant, Afternoon, RM2400, Counter B), EMP-10004 Ravi Kumar (Mechanic, Afternoon, RM3600, TOOL-M04) (L67–79).
- `_next_emp_id()` — `EMP-<max+1>` from existing numeric suffixes (starts at 10000).
- `_verify_mfa(user_id, mfa_code)` — delegates to `auth_service.validate_mfa_code`; raises `PermissionError("MFA verification failed")` on failure (L92–95).

**Overloaded method #1 — `add_employee`** (`@overload` L98–104):
- Form A: `add_employee(role, first_name, last_name, salary, default_shift="Morning") -> Employee` — no MFA (quick-add path).
- Form B: adds keyword-only `email, phone, role_meta_value, mfa_code, actor_id="HR-001"` — **MFA required** (`full_profile` if any of email/phone/role_meta_value present).
- Validates role against `ROLE_CLASS_MAP`, `salary > 0`; creates the right subclass; writes `AuditLog("create", "", emp_id)`; auto-saves.

**Overloaded method #2 — `search_employee`** (`@overload` L138–143):
- Form A: `(emp_id: str) -> Optional[Employee]`
- Form B: `(first_name: str, last_name: str) -> List[Employee]` (case-insensitive exact match)
- Form C: `(role: Optional[str] = None, shift: Optional[str] = None) -> List[Employee]` (kwargs filter)
- Dispatch: `len(args)==1` → by ID; `len(args)==2` → by name; else kwargs filter.

**Overloaded method #3 — `modify_employee`** (`@overload` L161–166):
- Form A: `(emp_id, *, new_salary: float, mfa_code: str) -> Employee` — MFA-gated salary change
- Form B: `(emp_id, *, new_shift: str) -> Employee` — no MFA
- Form C: `(emp_id, *, email: str, phone: str) -> Employee` — no MFA
- Raises `KeyError` if employee missing; `ValueError("No modification fields provided")` if nothing to change.

Other methods:
- `deactivate_employee(emp_id, actor_id=None)` — soft delete via `emp.deactivate()`; raises `KeyError` if missing.
- `get_all_employees()` → defensive copy; `get_active_employees()` → `status == "Active"` only; `get_employee_by_id(emp_id)` — case-insensitive, `None` if missing; `get_employees_by_role(role)`.

`_FallbackAuthService` (L219) — used only when no `AuthService` injected; accepts only code `"123456"`. **Not** used in the real app (`main.py` injects a real `AuthService`).

### 3.3 `views/employee_view.py`
`EmployeeView.PROMPT = "[EMPLOYEE] > "`. `run()` loop: `back`/`0`/`exit` quits; `help`/`?` prints help; numeric shortcuts `1`–`8` map to commands. Errors (`KeyError`/`ValueError`/`PermissionError`) are caught and printed as `[ERROR] …`.

Command map: `1 create_employee` · `2 list_employees` · `3 search_employee` (asks `id|name|role|shift`) · `4 modify_employee` (asks field `salary|shift|contact`; salary asks MFA) · `5 deactivate_employee` · `6 calc_pay` (asks OT hours) · `7 view_audit_logs` · `8 reset_demo`.

### 3.4 `main.py` integration points
`main.py` constructs `AuthService()` → `EmployeeController(auth_service=auth_service)` → `ScheduleController(emp_controller)` → `ReportController(emp_controller, schedule_controller, auth_service)`. Syazwi owns this file and the `[1] Module 1` branch.

---

## 4. OOP Concepts Cheat Sheet (Module 1 — exact code proof)

### 4.1 Encapsulation
```python
# employee_models.py L166-173
@property
def salary(self):
    return self.__salary
@salary.setter
def salary(self, value):
    self.__salary = self._validate_salary(value)   # rejects <= 0 / non-numeric
```
Every `__private` attr is exposed only through a validating property (or read-only property for `emp_id`, `role`, `is_active`). External code cannot bypass validation.

### 4.2 Abstraction (ABC)
```python
# employee_models.py L93, L264-270
class Employee(ABC):
    ...
    @abstractmethod
    def calculate_monthly_pay(self, overtime_hours=0.0): ...
    @abstractmethod
    def get_role_summary(self): ...
```
`Employee` cannot be instantiated directly; both abstract methods are implemented per subclass.

### 4.3 Inheritance (all 4 role subclasses)
`Employee` → `Manager` (L292), `Cook` (L331), `Attendant` (L379), `Mechanic` (L422). Each calls `super().__init__(...)` and passes its role string + role-specific kwargs.

### 4.4 Composition — `Employee` *-- `AuditLog`
```python
# employee_models.py L109, L217-228
self.__audit_logs = []                      # owned by the Employee
def add_audit_entry(...):
    entry = AuditLog(f"LOG-{datetime.now().strftime('%Y%m%d%H%M%S%f')}", ...)
    self.__audit_logs.append(entry)
```
Audit logs are created by, stored in, and returned (as copies) by the owning `Employee` — they do not exist independently.

### 4.5 Association — `EmployeeController` --> `AuthService`
```python
# employee_controller.py L29-32
self.auth_service = auth_service if auth_service is not None else _FallbackAuthService()
```
Injected dependency, used only for `validate_mfa_code` inside `_verify_mfa` (salary change / full-profile create).

### 4.6 The three `@overload` methods (exact signatures)
```python
# add_employee — L98-104
@overload
def add_employee(self, role: str, first_name: str, last_name: str, salary: float,
                 default_shift: str = "Morning") -> Employee: ...
@overload
def add_employee(self, role: str, first_name: str, last_name: str, salary: float,
                 default_shift: str = "Morning", *, email: str, phone: str,
                 role_meta_value: str, mfa_code: str, actor_id: str = "HR-001") -> Employee: ...

# search_employee — L138-143
@overload
def search_employee(self, emp_id: str) -> Optional[Employee]: ...
@overload
def search_employee(self, first_name: str, last_name: str) -> List[Employee]: ...
@overload
def search_employee(self, role: Optional[str] = None, shift: Optional[str] = None) -> List[Employee]: ...

# modify_employee — L161-166
@overload
def modify_employee(self, emp_id: str, *, new_salary: float, mfa_code: str) -> Employee: ...
@overload
def modify_employee(self, emp_id: str, *, new_shift: str) -> Employee: ...
@overload
def modify_employee(self, emp_id: str, *, email: str, phone: str) -> Employee: ...
```
Note: overloads are typing-time declarations; the single runtime implementation dispatches via `len(args)` / kwargs inspection.

### 4.7 Overridden methods (with subclass map)
| Method | Base | `Manager` | `Cook` | `Attendant` | `Mechanic` |
|---|---|---|---|---|---|
| `calculate_monthly_pay` | abstract | +500 allowance, OT ignored (L312) | `salary + OT×rate×1.5` (L359) | same ×1.5 (L402) | `+150 hazard + OT×rate×1.75` (L446) |
| `get_role_summary` | abstract | dept + allowance (L316) | cert expiry (L364) | workstation (L407) | toolset + hazard (L451) |
| `to_dict` | `Employee.to_dict` | +`department` (L320) | +`cert_expiry` (L368) | +`workstation` (L411) | +`toolset_id` (L455) |

### 4.8 Soft-delete vs hard-delete
- **Soft delete (used):** `deactivate_employee()` → `Employee.deactivate()` sets `status = "Terminated"`, writes audit entry, record **stays** in `employees.json` and in `get_all_employees()`; it disappears from `get_active_employees()` and from report headcounts.
- **Hard delete:** not offered for employees (by design — audit integrity). Only Module 3 offers `delete_report` (hard delete) and Module 2 offers `delete_shift`.

---

## 5. Preloaded Demo Data & End-to-End CLI Walkthrough

Seeded employees (auto-loaded from `data/employees.json`; re-seed with `reset_demo`):

| ID | Name | Role | Shift | Status | Salary | Extra |
|---|---|---|---|---|---|---|
| EMP-10001 | Aiman Hakim | Manager | Morning | Active | RM5,500.00 | Dept: Operations |
| EMP-10002 | Farah Nadia | Cook | Morning | Active | RM3,200.00 | Cert expiry 2027-08-15 |
| EMP-10003 | Daniel Lim | Attendant | Afternoon | Active | RM2,400.00 | Station: Counter B |
| EMP-10004 | Ravi Kumar | Mechanic | Afternoon | Active | RM3,600.00 | Toolset TOOL-M04 |

### Live demo script (for the ~1:15 video segment)
```
$ python main.py
[EMS] > 1                                  # enter Module 1
[EMPLOYEE] > list_employees                # shows all 4 seeded employees
[EMPLOYEE] > search_employee               # → search by role → Cook → EMP-10002
[EMPLOYEE] > calc_pay
Employee ID: EMP-10004
Overtime hours [0]: 4
# → Ravi Kumar monthly pay: RM3,907.50   (3600 + 150 hazard + 4 × (3600/160) × 1.75 = 3600 + 150 + 157.50)
[EMPLOYEE] > modify_employee               # field = salary, new = 6000, MFA = 123456
Employee ID: EMP-10001
# → Updated EMP-10001: salary=RM6000.00 ... (audit log written)
[EMPLOYEE] > view_audit_logs
Employee ID: EMP-10001
# → [timestamp] HR-001 changed salary on EMP-10001: '5500.0' -> '6000.0'
[EMPLOYEE] > create_employee               # full profile path with MFA
Role (Manager/Cook/Attendant/Mechanic): Cook
First name: Test | Last name: Chef | Salary: 3000 | Shift: Morning
Full profile with MFA? (y/N): y
Email: ... | Phone: ... | Role meta: 2028-01-01 | MFA code: 123456
# → Created EMP-10005 - Test Chef (Cook)
[EMPLOYEE] > back                          # return to [EMS] >
[EMS] > 0
```
Expected: pay for EMP-10004 with 4 OT hours = `3600 + 150 + 4 × (3600/160 × 1.75) = RM3,907.50`.

---

## 6. Test Cases Reference — `tests/test_module1.py`

Run: `python -m tests.test_module1` (uses isolated `data/test_employees.json`, deleted in `tearDownClass`).

| ID | Test method | Input / Action | Expected |
|---|---|---|---|
| TC-E01 | `test_tc_e01_add_valid_cook_profile` | `add_employee("Cook","Test","Chef",3000.0,"Morning", email=..., phone=..., role_meta_value="2028-01-01", mfa_code="123456")` | Returns emp with `emp_id == "EMP-10005"`, `status == "Active"`, `role == "Cook"`, `cert_expiry == "2028-01-01"` |
| TC-E02 | `test_tc_e02_reject_invalid_role_and_negative_salary` | `add_employee("Wizard",...)`; `add_employee("Cook",...,-100.0)`; `add_employee("Manager",...,salary=0)` | Each raises `ValueError` |
| TC-E03 | `test_tc_e03_modify_salary_with_mfa_and_audit_log` | `modify_employee("EMP-10001", new_salary=6000.0, mfa_code="123456")` | Salary becomes 6000.0; audit log contains `salary` entry with old `5500.0` → new `6000.0` |
| TC-E04 | `test_tc_e04_soft_delete_retains_record` | `deactivate_employee("EMP-10002")` | Status `Terminated`; EMP-10002 absent from `get_active_employees()` but present in `get_all_employees()` |
| TC-E05 | `test_tc_e05_search_overloads_pay_and_persistence` | search by id / by name / by role=Cook; `calculate_monthly_pay(0)` for EMP-10004; reload JSON via new `EmployeeController` | Finds EMP-10001 (Manager) & EMP-10002 (Farah Nadia); Cook list contains EMP-10002; pay = `round(3600+150,2)` = 3750.0; reloaded controller sees persisted EMP-10001 "Aiman Hakim" |

### Cross-testing guide — testing Harry's Module 3 (your assignment)
1. Fresh process: `python -m tests.test_module3` — all 5 must pass.
2. Manually via CLI: `python main.py` → `3` → `generate_staffing_report` (note headcount vs your Module 1 seeds) → `generate_accounting_report` with MFA `123456` → check `exports/REP-*.csv|pdf` open correctly → `unlock_mfa` after 5 wrong `000000` attempts for `MGR-001`.
3. Cross-check integration seams: `ReportController` reads `get_active_employees()` (your method) and `get_overtime_by_employee()` (Hafiz's). If Module 3 shows wrong payroll, verify your `EMP-10002` OT flows via `ATT-1001` (2.0h) — the seeded accounting report `REP-1001` expects Cook gross = 3260.0.
4. Log any defect as: Test ID, steps, expected vs actual, severity; hand back to Harry with the failing command output.

---

## 7. Live Q&A Prep — likely questions for Syazwi

**Q1. Why is `Employee` an ABC and not a concrete class?**
A: It defines the contract every role must fulfil — `calculate_monthly_pay()` and `get_role_summary()` — while sharing all common state/validation in one place. Instantiating a raw `Employee` is meaningless (no pay rules), so `ABC` + `@abstractmethod` forbids it at runtime.

**Q2. Walk me through what happens when I change EMP-10001's salary to 6000.**
A: `modify_employee("EMP-10001", new_salary=6000.0, mfa_code="123456")` → overload form A → `_verify_mfa` calls `AuthService.validate_mfa_code("HR-001","123456")`; on success `emp.update_salary(6000.0, "HR-001")` validates `> 0`, sets the value, and writes an `AuditLog` (`field_changed="salary"`, old `5500.0` → new `6000.0`); then `_save()` atomically rewrites `data/employees.json`.

**Q3. How does soft-delete differ from hard-delete, and why did you choose it?**
A: `deactivate_employee` sets `status="Terminated"` and the record stays in JSON and in `get_all_employees()`; only `get_active_employees()` and report headcounts exclude it. This preserves the audit trail and payroll history — required for the report integrity and for FR-EMP-004/FR-EMP-006. No physical row is ever removed.

**Q4. Where exactly is the MFA enforced, and what stops a wrong code from changing data?**
A: `_verify_mfa` is called **before** any mutation in `add_employee` (full-profile path) and `modify_employee` (salary path). On failure it raises `PermissionError`, which `EmployeeView.run()` catches and prints — the salary is never written and `_save()` never runs.

**Q5. How do the three `search_employee` overloads differ at runtime, given Python has no real overloading?**
A: The `@overload` decorators are typing-only; the single implementation dispatches on `len(args)` and kwargs — one positional arg → ID lookup; two → first/last name; kwargs `role`/`shift` → filtered list. Callers (tests, views) see one method with three documented signatures.

**Q6. How does `main.py` wire Module 1 to Modules 2 and 3?**
A: `main()` creates one `AuthService`, injects it into `EmployeeController`, passes the same controller instance into `ScheduleController` (Module 2) and both into `ReportController` (Module 3). One shared instance → one source of truth for employees and one MFA service, satisfying both dependency injection and low coupling.

---

## 8. Member Deliverable Checklist (Syazwi)

- [ ] Code complete & pushed: `models/employee_models.py`, `controllers/employee_controller.py`, `views/employee_view.py`, `tests/test_module1.py` — all 5 tests green (`python -m tests.test_module1`)
- [ ] `main.py` integration verified: all three modules boot from one entry point; `reset_demo` works in each
- [ ] **15-minute code walkthrough** for teammates (Hafiz + Harry): Employee ABC → 4 subclasses → `EmployeeController` overloads → audit trail → JSON round-trip
- [ ] **~1:15 video segment** (Module 1 portion of the 5-minute group video): show `calc_pay`, `modify_employee` with MFA, `view_audit_logs`, and mention soft-delete + composition `Employee *-- AuditLog`
- [ ] Demo credentials ready: `HR-001` / `123456`
- [ ] Cross-testing sign-off: run `tests.test_module3`, log results for Harry
- [ ] Technical walkthrough lead duty: brief Hafiz & Harry on integration contracts (`get_active_employees`, `get_overtime_by_employee`, `validate_mfa_code`) before recording
- [ ] Report contribution: Module 1 OOP evidence (abstraction/encapsulation/inheritance/composition) to Harry for Section 3
