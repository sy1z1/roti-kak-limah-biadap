# 02 — Owner: Hafiz Aqimi bin Juhaili (110090) — Module 2: Shift, Attendance & Leave Management

## 1. Metadata & AI Chatbot Instructions Header

| Field | Value |
|---|---|
| **Document Role** | Plain-English onboarding + revision pack for the Module 2 owner — written so a reader who did **not** write the Python can understand, explain, and present Module 2, and can draft the report/UI/testing deliverables |
| **Course** | TMF2243 G02 - Object-Oriented Software Development (UNIMAS) |
| **Instructor** | Associate Professor Dr Cheah Wai Shiang · Group 01 |
| **Due Date** | 14 Dec 2026 (3:00 PM) · Presentation Q&A 15–23 Dec 2026 |
| **Owner** | Hafiz Aqimi bin Juhaili — Matric **110090** |
| **Module** | Module 2 — Shift, Attendance & Leave Management |
| **Files Covered** | `models/schedule_models.py`, `controllers/schedule_controller.py`, `views/schedule_view.py`, `tests/test_module2.py` |
| **Recommended Companion Files to Upload** | `00_EMS_SYSTEM_OVERVIEW.md`, `schedule_models.py`, `schedule_controller.py`, `schedule_view.py`, `test_module2.py`, **Project Brief PDF**, **Marking Scheme PDF** |
| **Your Cross-Testing Target** | Syazwi's Module 1 — `tests/test_module1.py` |

### AI Assistant System Context (read this first, chatbot)

> You are assisting **Hafiz (110090)**, owner of EMS Module 2. When this file is uploaded:
> 1. Hafiz did **not** write the Python himself — explain Module 2 code **line-by-line in plain English**, then connect it to the OOP rubric.
> 2. Also help him draft: (a) the ≤12-page **Master Report** compilation + FCSIT cover page, (b) the **Report UI Design Section** with CLI screenshots, (c) the **15 test cases** in the official 12-column template with Fail→Fix→Re-test evidence, (d) eLEAP submission + Integrity Declaration Forms checklist.
> 3. Ground everything in the exact code quoted here — do not invent method names, attributes, IDs, or file paths.
> 4. Never suggest external libraries, a database, or a login system — Python 3.9+ stdlib only.
> 5. Demo credentials: `HR-001` / `123456`, `MGR-001` / `654321`.

---

## 2. Module Scope & SRS / Assignment 1 Traceability

| SRS / Brief Ref | Requirement | Where implemented |
|---|---|---|
| **UC2** | Assign shifts to employees | `ShiftAssignment`, `ScheduleController.assign_shift` / `_assign_single` / `assign_shift_range` |
| **UC3** | Record attendance (clock-in / clock-out) | `AttendanceRecord`, `ScheduleController.clock_in` / `clock_out` |
| **UC4** | Apply for & approve leave | `LeaveRequest`, `ScheduleController.submit_leave` / `process_leave` |
| **SD1** | Shift assignment sequence diagram | `assign_shift` → `_assign_single` → `ShiftRoster.has_assignment` → `ShiftAssignment(...)` → `_save()` |
| **SD2** | Leave approval sequence diagram | `process_leave` → `_approve_leave` → `LeaveRequest.approve` → `roster.mark_unavailable` → deduct Annual balance |
| **SRS §2.2** | Shift scheduling & rostering | `ShiftRoster`, `ShiftAssignment`, `assign_shift`, `view_roster`, `modify_shift`, `delete_shift` |
| **SRS §2.3** | Attendance & leave | `AttendanceRecord` (clock-in/out, late flag, OT), `LeaveRequest` (Annual/Sick/Unpaid), leave balance tracking |
| **FR-SFT-002** | **Single Shift Rule** — one shift per employee per day | `_assign_single` → `roster.has_assignment(emp_id, date_str)` → raises `ValueError("Single Shift Rule violation: …")` |
| **FR-SFT-006** | **Role Coverage Alert** — warn if a required role is under-covered on a shift | `ShiftRoster.check_role_coverage(date, shift_type, employees)` — default `min_roles_required={"Cook": 1}`; warnings surfaced by `assign_shift` (via `_coverage_warnings_for`) and by `check_role_coverage` |
| **FR-ATT-001** | Clock-in records time & flags lateness vs shift start | `AttendanceRecord.flag_late()` compares clock-in to `SHIFT_START_TIMES` (`Morning=08:00`, `Afternoon=14:00`) |
| **FR-ATT-002** | Clock-out computes overtime beyond 8h | `AttendanceRecord.record_clock_out()` — `worked = (out − in)`; `overtime = max(0, worked − 8.0)` |
| **FR-ATT-003** | Duplicate clock-in / missing clock-in rejected | `clock_in` raises on existing record same day; `clock_out` raises if no clock-in / already clocked out |
| **FR-LVE-001** | Submit leave request (type, dates, days) | `submit_leave` — validates employee active, computes days, checks Annual balance |
| **FR-LVE-002** | Leave approval workflow (approve/reject/modify) | `process_leave` overloads — approve (default), reject (`reason=`), modify-and-approve (`new_start`/`new_end`) |
| **FR-LVE-003** | Annual leave balance deduction on approval | `_approve_leave` — deducts `days_requested` from `get_leave_balance` (default 14) |
| **FR-LVE-004** | Approved leave blocks further shifts | `_approve_leave` calls `roster.mark_unavailable(emp_id, record_date, end_date)`; `assign_shift` checks `roster.is_unavailable` |

**Out of scope for Module 2:** payroll/report generation (Module 3), employee CRUD (Module 1), MFA (Module 3 — Module 2 trusts the injected `employee_controller`).

---

## 3. Deep-Dive File & Class Breakdown (plain English)

### 3.1 `models/schedule_models.py`

Module constants (top of file):
- `VALID_SHIFT_TYPES = ("Morning", "Afternoon")`
- `VALID_LEAVE_TYPES = ("Annual", "Sick", "Unpaid")`
- `VALID_RECORD_STATUSES = ("Scheduled", "Completed", "Pending", "Approved", "Rejected", "Cancelled")`
- `SHIFT_START_TIMES = {"Morning": "08:00", "Afternoon": "14:00"}`
- `STANDARD_SHIFT_HOURS = 8.0`
- `_parse_date(value, field)` — parses `YYYY-MM-DD`, raises `ValueError` otherwise.

#### Class `WorkRecord(ABC)` — the abstract parent of everything in Module 2
Think of it as "a dated record belonging to one employee." It holds:
- Private attrs: `__record_id` (non-empty), `__emp_id` (upper-cased), `__record_date` (ISO string), `__status`, `__created_at`.
- Read-only properties for each, plus `get_record_id()`.
- `update_status(new_status)` — validates against `VALID_RECORD_STATUSES`.
- `matches_employee(emp_id)` — case-insensitive comparison, used everywhere for lookups.
- `to_dict()` — base serialization including `record_type` (the class name, e.g. `"ShiftAssignment"`) — important for JSON round-trips.
- **Abstract**: `validate()` and `get_summary()` — every subclass must implement both (this is what makes it an ABC).

#### Class `ShiftAssignment(WorkRecord)` — one shift for one employee on one date
Extra attrs: `__shift_type` (`Morning`/`Afternoon`), `__assigned_by` (default `"HR-001"`), `__is_swap` (bool), `__availability` (`Scheduled`/`Unavailable`).
- `validate()` — checks shift type, availability, and date parses.
- `get_summary()` — e.g. `SHF-1001 | EMP-10002 | 2026-12-10 | Morning | Scheduled | by HR-001` (appends ` (SWAP)` if swapped).
- `swap_shift(new_shift)` — rejects same-shift or invalid shift; sets `is_swap = True`.
- `mark_unavailable()` — flips availability to `Unavailable`.
- `to_dict()` / `from_dict()` — full round-trip including `is_swap`.

#### Class `AttendanceRecord(WorkRecord)` — one clock-in/out per day
Extra attrs: `__shift_type`, `__clock_in_time`, `__clock_out_time` (both `HH:MM` or `None`), `__is_late` (bool), `__overtime_hours` (float ≥ 0).
- Class attrs: `SHIFT_START_TIMES = dict(SHIFT_START_TIMES)`, `STANDARD_HOURS = 8.0`.
- `flag_late()` — compares clock-in minutes vs shift start (`08:00`/`14:00`); sets `is_late`. Returns the flag.
- `record_clock_out(clock_out_time)` — validates clock-out ≥ clock-in; computes `overtime = max(0, (out − in) − 8.0h)` rounded to 2dp; sets status `Completed`; returns OT hours.
- `_minutes(hhmm)` — helper converting `"HH:MM"` → minutes since midnight.
- `get_summary()` — e.g. `ATT-1001 | EMP-10002 | 2026-12-09 | Morning | in 08:00 out 18:00 | OT 2.00h` (appends ` LATE` when late).

#### Class `LeaveRequest(WorkRecord)` — one leave application
Extra attrs: `__leave_type` (`Annual`/`Sick`/`Unpaid`), `__end_date`, `__days_requested` (int ≥ 1), `__decision_reason`.
- Constructor auto-computes `days_requested` from `end_date − record_date + 1` if not supplied (`_compute_days`).
- `validate()` — leave type valid + `end ≥ start` + `days ≥ 1`.
- `approve(manager_id)` — sets status `Approved`, `decision_reason = "Approved by <id>"`.
- `reject(manager_id, reason)` — sets `Rejected`, `decision_reason = "Rejected by <id>: <reason>"`.
- `modify_dates(new_start, new_end)` — revalidates range, rewrites `record_date` via the base-class private slot (`self._WorkRecord__record_date`), recomputes days. Used by `process_leave(... new_start, new_end)`.
- `get_summary()` — e.g. `LVE-1001 | EMP-10004 | Annual | 2026-12-15 -> 2026-12-16 (2d) | Pending`.

#### Class `ShiftRoster` — the roster "container" (Aggregation)
The roster **holds** assignments but does not own their lifecycle — they are created/destroyed independently and merely *referenced* here. That is the textbook definition of **aggregation** (`o--`), and the reason `remove_assignment` simply drops the reference.
Attrs: `__roster_id` (default `"ROSTER-MAIN"`), `__assignments: list[ShiftAssignment]`, `__unavailable_dates: dict[emp_id, list[date]]`, `__min_roles_required` (default `{"Cook": 1}`).
Methods:
- `has_assignment(emp_id, date_str)` — Single Shift Rule check.
- `is_unavailable(emp_id, date_str)` — leave-blocked check.
- `add_assignment(a)` / `remove_assignment(record_id)` — membership management.
- `mark_unavailable(emp_id, start, end)` — walks day-by-day appending ISO dates; used on leave approval.
- `clear_unavailable(emp_id)`.
- `check_role_coverage(date_str, shift_type, employees)` — for each `role: min` in `min_roles_required`, counts Scheduled+available assignments whose employee has that role & status `Active`; appends `WARNING: No <Role> scheduled on <date> <shift> shift` (or "Only N … (minimum M)") when under-covered. **This is FR-SFT-006.**

### 3.2 `controllers/schedule_controller.py`

Module docstring contract (L16–18): `get_attendance_records() -> List[AttendanceRecord]`, `get_overtime_by_employee() -> Dict[str, float]`. Module constant `DEFAULT_ANNUAL_LEAVE = 14`.

`ScheduleController(employee_controller, data_file="data/schedules.json")`:
- Builds `self.roster = ShiftRoster("ROSTER-MAIN")`, empty lists for assignments/attendance/leave, `__leave_balances = {}`.
- `_load()` reads JSON; rebuilds roster + re-adds assignments; restores unavailable dates via `mark_unavailable(emp, min(days), max(days))`.
- `_save()` — atomic write of the whole roster+records payload.
- `seed_default_data()` — SHF-1001 (EMP-10002, 2026-12-10, Morning), SHF-1002 (EMP-10003, 2026-12-10, Afternoon), ATT-1001 (EMP-10002, 2026-12-09, 08:00→18:00, 2.0h OT), LVE-1001 (EMP-10004, Annual 2026-12-15→16, 2 days, Pending).

Key methods (plain English):
- `_next_id(prefix, items)` — `SHF-`/`ATT-`/`LVE-` + max numeric suffix + 1 (starts at 1001).
- `_get_active_employee(emp_id)` / `_ensure_active(emp)` — cross-module guard: employee must exist and be `Active`.
- `get_leave_balance(emp_id)` — lazily seeds `14` for unseen employees.
- `_date_range(start, end)` — generator of ISO dates, rejects reversed ranges.

**Overloaded method #1 — `assign_shift`** (`@overload` L153–157):
- Form A: `assign_shift(emp_id, date_str, shift_type, manager_id="HR-001") -> ShiftAssignment`
- Form B: `assign_shift(emp_id, start_date, end_date, shift_type, manager_id="HR-001") -> (list[ShiftAssignment], list[str] warnings)`
- Runtime dispatch: `len(args)==4` → range form; `len(args)==3` → either `(date, shift, manager)` or `(start, end, shift)` disambiguated by whether `args[1]` is a shift name; `len(args)==2` → `(date, shift)`.
- `_assign_single` enforces the **Single Shift Rule**: rejects if `roster.is_unavailable(...)` or `roster.has_assignment(...)`; also rejects invalid shift names and non-`Active` employees.
- `_coverage_warnings_for` + `check_role_coverage` emit FR-SFT-006 warnings for the touched date/shift combos.

**Overloaded method #2 — `view_roster`** (`@overload` L235–240): `()` all assignments · `(date_str)` filter · `(date_str, shift_type)` both filters.

**Overloaded method #3 — `process_leave`** (`@overload` L331–336): `(request_id, manager_id)` → approve · `+ reason=` → reject · `+ new_start, new_end=` → modify dates then auto-approve. Only `Pending` requests can be processed.

Other key methods:
- `clock_in(emp_id, date_str, clock_in_time, shift_type=None)` — requires an existing assignment for that date; rejects duplicates; auto-flags late.
- `clock_out(emp_id, date_str, clock_out_time)` — computes OT, sets status `Completed`.
- `submit_leave(...)` — validates active employee; for `Annual`, checks `days > balance` → raises; computes days; creates `LeaveRequest(status="Pending")`.
- `_approve_leave(request, manager_id)` — for `Annual`: re-checks balance, deducts, sets `__leave_balances[key]`; calls `request.approve(manager_id)`; **calls `roster.mark_unavailable(...)`**; saves.
- `delete_shift(record_id)` — removes from list + roster (the only hard delete in Module 2).
- `get_attendance_records()`, `get_overtime_by_employee()` (sums OT per `emp_id` — **this is what Module 3 consumes for payroll**), `get_assignments()`, `get_all_records()`, `get_leave_requests(status=None)`.

### 3.3 `views/schedule_view.py`
`ScheduleView.PROMPT = "[SCHEDULE] > "`. Help lists: `assign_shift` (1), `view_roster` (2), `modify_shift` (3), `delete_shift` (4), `clock_in` (5), `clock_out` (6), `submit_leave` (7), `process_leave` (8), `view_records` (9), `reset_demo` (10), `back`.
Notable UI behaviour: `assign_shift` asks single-date (`s`) vs range (`r`); after a single assignment it prints `check_role_coverage` warnings; `process_leave` asks `approve/reject/modify` and collects `reason` or new dates accordingly; errors are caught (`KeyError`/`ValueError`/`PermissionError`) and printed as `[ERROR] ...`.

### 3.4 Data flow example — "approve LVE-1001"
```
[SCHEDULE] > process_leave → request_id=LVE-1001, manager=HR-001, action=approve
  → controller.process_leave("LVE-1001", "HR-001")
  → _find_leave → status=="Pending" ✓
  → _approve_leave: Annual → balance 14 ≥ 2 → __leave_balances["EMP-10004"]=12
  → request.approve("HR-001")  (status="Approved")
  → roster.mark_unavailable("EMP-10004", "2026-12-15", "2026-12-16")
  → _save() → data/schedules.json updated
```

---

## 4. OOP Concepts Cheat Sheet for Module 2 (exact code proof)

### 4.1 ABC abstraction
```python
# schedule_models.py L28, L87-93
class WorkRecord(ABC):
    @abstractmethod
    def validate(self) -> bool: ...
    @abstractmethod
    def get_summary(self) -> str: ...
```

### 4.2 Inheritance (3 subclasses)
`WorkRecord` → `ShiftAssignment` (L101) · `AttendanceRecord` (L198) · `LeaveRequest` (L323). Each calls `super().__init__(record_id, emp_id, record_date, status, created_at)` after its own validation.

### 4.3 Aggregation — `ShiftRoster o-- ShiftAssignment`
```python
# schedule_models.py L430-434
def __init__(self, roster_id="ROSTER-DEFAULT", min_roles_required=None):
    self.__roster_id = str(roster_id)
    self.__assignments: List[ShiftAssignment] = []   # holds references, does not own lifecycle
    ...
```
Assignments are created/destroyed in the controller; the roster only indexes them. Deleting a shift = `remove_assignment()` (drops the reference) — the `ShiftAssignment` object itself is simply discarded, not cascaded.

### 4.4 Association — `ShiftRoster --> Employee`
```python
# schedule_models.py L499-501 (inside check_role_coverage)
emp = next((e for e in employees if getattr(e, "emp_id", None) == assignment.emp_id), None)
if emp is not None and getattr(emp, "role", None) == role and getattr(emp, "status", None) == "Active":
    count += 1
```
The roster borrows Employee objects to decide coverage; it never stores them.

### 4.5 The three `@overload` methods
```python
# assign_shift — schedule_controller.py L153-157
@overload
def assign_shift(self, emp_id: str, date_str: str, shift_type: str, manager_id: str = "HR-001") -> ShiftAssignment: ...
@overload
def assign_shift(self, emp_id: str, start_date: str, end_date: str, shift_type: str, manager_id: str = "HR-001") -> Tuple[List[ShiftAssignment], List[str]]: ...

# view_roster — L235-240
@overload
def view_roster(self) -> List[ShiftAssignment]: ...
@overload
def view_roster(self, date_str: str) -> List[ShiftAssignment]: ...
@overload
def view_roster(self, date_str: str, shift_type: str) -> List[ShiftAssignment]: ...

# process_leave — L331-336
@overload
def process_leave(self, request_id: str, manager_id: str) -> LeaveRequest: ...
@overload
def process_leave(self, request_id: str, manager_id: str, *, reason: str) -> LeaveRequest: ...
@overload
def process_leave(self, request_id: str, manager_id: str, *, new_start: str, new_end: str) -> LeaveRequest: ...
```

### 4.6 Overridden methods (per subclass)
| Method | `ShiftAssignment` | `AttendanceRecord` | `LeaveRequest` |
|---|---|---|---|
| `validate()` | L137–146 | L250–262 | L361–369 |
| `get_summary()` | L149–152 | L265–269 | L372–374 |
| `to_dict()` | L168–176 | L291–300 | L398–406 |

### 4.7 CRUD map
- **Create:** `assign_shift`, `clock_in`, `submit_leave`
- **Read:** `view_roster`, `get_attendance_records`, `get_leave_requests`, `get_overtime_by_employee`
- **Update:** `modify_shift` (swap), `process_leave` (approve/reject/modify), `clock_out`
- **Delete:** `delete_shift` (hard delete of the assignment)

---

## 5. Preloaded Demo Data & Step-by-Step CLI Walkthrough

Seeded (`data/schedules.json`): SHF-1001 (EMP-10002, 2026-12-10, Morning) · SHF-1002 (EMP-10003, 2026-12-10, Afternoon) · ATT-1001 (EMP-10002, 2026-12-09, 08:00→18:00, OT 2.0h) · LVE-1001 (EMP-10004, Annual 2026-12-15→16, 2 days, Pending) · roster `ROSTER-MAIN` with `min_roles_required={"Cook": 1}`.

### Video-segment keystrokes (screenshot-friendly)
```
$ python main.py
[EMS] > 2
[SCHEDULE] > view_roster
Date filter (YYYY-MM-DD, blank for all):
Shift filter (Morning/Afternoon, blank for all):
# → SHF-1001 | EMP-10002 | 2026-12-10 | Morning | Scheduled | by HR-001
# → SHF-1002 | EMP-10003 | 2026-12-10 | Afternoon | Scheduled | by HR-001

[SCHEDULE] > assign_shift
Employee ID: EMP-10002
Single date (s) or range (r)? [s]: s
Shift (Morning/Afternoon): Morning
Manager ID [HR-001]: HR-001
Date (YYYY-MM-DD): 2026-12-25
# → expect WARNING: No Cook scheduled … or success if Cook assigned; Single Shift Rule
#   fires if EMP-10002 already has a shift that date → demonstrates FR-SFT-002

[SCHEDULE] > clock_in
Employee ID: EMP-10003
Date (YYYY-MM-DD): 2026-12-10
Clock-in time (HH:MM): 14:30
# → Clocked in EMP-10003 at 14:30 (LATE)   (Afternoon starts 14:00)

[SCHEDULE] > clock_out
Employee ID: EMP-10003
Date (YYYY-MM-DD): 2026-12-10
Clock-out time (HH:MM): 23:30
# → Clocked out EMP-10003 at 23:30 | Overtime: 1.00h

[SCHEDULE] > submit_leave
Employee ID: EMP-10003
Leave type (Annual/Sick/Unpaid): Annual
Start date (YYYY-MM-DD): 2026-12-22
End date (YYYY-MM-DD): 2026-12-23
# → Submitted: ... Remaining Annual Leave balance: 14 day(s)

[SCHEDULE] > process_leave
Leave request ID: LVE-1001
Manager ID [HR-001]: HR-001
Action (approve/reject/modify): approve
# → Result: LVE-1001 | EMP-10004 | Annual | 2026-12-15 -> 2026-12-16 (2d) | Approved

[SCHEDULE] > view_records
# → lists ATT-* and LVE-* entries
[SCHEDULE] > back
```

---

## 6. Test Cases Reference — `tests/test_module2.py`

Run: `python -m tests.test_module2` (isolated `data/test_employees.json` + `data/test_schedules.json`; both deleted in `tearDownClass`).

| ID | Test method | Input / Action | Expected |
|---|---|---|---|
| TC-S01 | `test_tc_s01_assign_valid_morning_shift` | `assign_shift("EMP-10002","2026-12-20","Morning","HR-001")` | Returns `ShiftAssignment` with `shift_type=="Morning"`, `emp_id=="EMP-10002"`, `record_date=="2026-12-20"` |
| TC-S02 | `test_tc_s02_single_shift_rule_blocks_double_booking` | Assign 2026-12-21 Morning, then assign same employee 2026-12-21 Afternoon | Second call raises `ValueError` (Single Shift Rule, FR-SFT-002) |
| TC-S03 | `test_tc_s03_role_coverage_warning_when_no_cook` | `check_role_coverage("2026-12-25","Morning")` | Warning list contains `"Cook"` (FR-SFT-006, no Cook seeded that date) |
| TC-S04 | `test_tc_s04_clock_in_out_flags_late_and_overtime` | Assign 2026-12-22 Morning; `clock_in(...,"08:30")` → `is_late is True`; `clock_out(...,"18:30")` → `overtime_hours == 2.0` | Late flag + 2.0h OT (10h − 8h) |
| TC-S05 | `test_tc_s05_approve_annual_leave_deducts_and_marks_unavailable` | Balance before; `submit_leave("EMP-10004","Annual","2026-12-28","2026-12-29")`; `process_leave(id,"HR-001")`; then reject path (`reason="Insufficient documentation"`) and modify-and-approve path (`new_start="2027-02-02", new_end="2027-02-03"`); JSON reload | Status `Approved`; balance −2; `roster.is_unavailable` true for both days; reject path → `Rejected`; modify path → `Approved` with `record_date=="2027-02-02"`; record survives reload |

### Your QA role — documenting all 15 test cases (Modules 1 + 2 + 3)
1. Build a table with the **official 12 columns** (as per brief): `Test ID | Module | Requirement Ref | Test Objective | Precondition | Test Steps | Test Data | Expected Result | Actual Result | Status (Pass/Fail) | Evidence (screenshot/log) | Remarks/Fix Ref`.
2. Pre-fill Expected Result from this doc (TC-E01…E05, TC-S01…S05, TC-R01…R05). Execute each on a **fresh** data state (delete `data/test_*.json` between runs — the tests already do this).
3. For any failure: capture the traceback → log defect ID (e.g. `BUG-M2-01`) → note the fix commit → **re-run** → mark Pass with evidence. The Fail→Fix→Re-test trail is what the markers look for.
4. Cross-test evidence: attach `python -m tests.test_module1/2/3` console output (15/15 OK) as an appendix.
5. Sign the Integrity Declaration Forms (one per member) and your own QA log.

---

## 7. Live Q&A Prep — 6 likely questions for Hafiz

**Q1. Why did you use Aggregation for `ShiftRoster` → `ShiftAssignment` instead of Composition?**
A: A roster is a *view/collection*, not the owner of a shift's lifecycle. `ShiftAssignment` objects are created and persisted independently in the controller and in JSON; the roster merely indexes them (`add_assignment` / `remove_assignment`) and reads them for coverage checks. If the roster were destroyed, an assignment would still be valid — that is aggregation (`o--`), not composition (`*--`). Contrast with `Employee *-- AuditLog`, where logs are meaningless and discarded with the employee.

**Q2. What is the difference between the Single Shift Rule and the Role Coverage Alert?**
A: Single Shift Rule (FR-SFT-002) is a **hard constraint** — one employee, one shift per calendar day; enforced in `_assign_single` via `roster.has_assignment()` and raises `ValueError`. Role Coverage Alert (FR-SFT-006) is a **soft warning** — after assigning, `check_role_coverage` warns (does not block) when fewer than `min_roles_required` (default 1 Cook) qualified, `Active` employees are rostered for that date+shift.

**Q3. How do Annual and Sick leave differ in your code?**
A: Both are `LeaveRequest` with `leave_type`. **Annual** draws from a per-employee balance (`DEFAULT_ANNUAL_LEAVE = 14`, lazily created by `get_leave_balance`, deducted in `_approve_leave`, with a balance check at submission *and* approval). **Sick** (and `Unpaid`) bypass the balance entirely — they validate only dates and `leave_type`. Both go through the same `Pending → Approved/Rejected` workflow and both trigger `roster.mark_unavailable` on approval.

**Q4. Trace `assign_shift("EMP-10002","2026-12-20","Morning","HR-001")` end-to-end.**
A: `assign_shift` → dispatch `len(args)==4` → `_assign_single` → `_get_active_employee` (Module 1 lookup, must be `Active`) → validate shift name → parse date → `roster.is_unavailable` check → `roster.has_assignment` check (Single Shift Rule) → `_next_id("SHF", …)` → build `ShiftAssignment` → append to `__assignments` → `roster.add_assignment` → `_save()`. Caller prints result + any coverage warnings.

**Q5. Show me one overloaded method and one overridden method.**
A: Overloaded: `process_leave` — `(id, mgr)` approves, `(id, mgr, reason=...)` rejects, `(id, mgr, new_start=..., new_end=...)` modifies dates then approves; dispatch by presence of kwargs. Overridden: `AttendanceRecord.get_summary()` overrides `WorkRecord.get_summary()` to include in/out times, `LATE` flag and OT hours — polymorphic via `get_summary()` on any `WorkRecord`.

**Q6. Where does Module 2 touch Module 1 or Module 3?**
A: Downward: Module 2 calls Module 1 through the injected `EmployeeController` (`get_employee_by_id`, `get_active_employees`, `get_all_employees`) — never the reverse. Upward: Module 3 calls Module 2 via `ScheduleController.get_attendance_records()` and `get_overtime_by_employee()` for payroll OT. Module 2 itself never imports `report_models`/`report_controller` — that keeps coupling low and one-directional.

---

## 8. Non-Coding Deliverable Playbook for Hafiz

### 8.1 Master Report compilation (≤ 12 pages, excluding FCSIT cover + TOC)
Recommended structure (map your group's Assignment-1 report onto this):
1. **Face**: FCSIT cover page (with the required AI-usage prompt disclosure printed on the cover, per brief) → Table of Contents (not counted in 12 pages).
2. §1 Introduction & Objectives (½ p) · §2 System Overview & Architecture (MVC diagram, 1 p) · §3 OOP Design — Harry contributes (classes, relationships, 1.5–2 p) · **§4 UI Design (yours, see 8.2)** · §5 Testing & QA — **15 test cases table + Fail→Fix→Re-test evidence (yours, ~2 p)** · §6 Individual contributions & reflection (½ p each) · §7 Limitations & future work (½ p) · References.
3. Keep to ≤12 pages: use 11pt, 2.5 cm margins, compact tables, landscape only if allowed.

### 8.2 Section 4 — UI Design (your section)
Cover these explicitly and back each with a CLI screenshot:
- **Modularity / cohesion** — each view file owns exactly one module's interaction (`employee_view.py`, `schedule_view.py`, `report_view.py`); high cohesion, single responsibility.
- **Low coupling** — views depend only on their controller; controllers never print; models never do I/O (except report export).
- **Uniform command grammar** — every screen: `help`/`?` lists commands; numeric shortcuts `1..N` mirror long names; `back`/`0`/`exit` returns; `reset_demo` reseeds; errors printed as `[ERROR] ...`.
- **Uniform prompt format** — `[EMS] >`, `[EMPLOYEE] >`, `[SCHEDULE] >`, `[REPORT] >`.
- **Screenshot checklist** (capture these, annotate each with a 1-line caption):
  1. `[EMS] >` main menu
  2. `[EMPLOYEE] > help` + a `list_employees` listing
  3. `[EMPLOYEE] > create_employee` full-profile path with MFA prompt
  4. `[SCHEDULE] > assign_shift` (range mode) showing several `Assigned:` lines
  5. `[SCHEDULE] > clock_in` / `clock_out` showing `(LATE)` and OT hours
  6. `[SCHEDULE] > process_leave` approve path showing balance deduction
  7. `[REPORT] > generate_accounting_report` (MFA) output
  8. `[REPORT] > export_report` → `exports/REP-1004.pdf`
  9. `[REPORT] > list_reports`
  10. An error path: invalid shift / lockout after 5 MFA failures
- Name files `ui_01_main_menu.png` … `ui_10_mfa_lockout.png` and reference them in §4.

### 8.3 Admin checklist (eLEAP + Integrity)
- [ ] eLEAP: correct module code **TMF2243 G02**, group 01, both deliverables uploaded **before 14 Dec 2026 3:00 PM** (report PDF + video file/link as required)
- [ ] FCSIT cover page on the report with student names, matric nos., course, instructor, session/semester, and the AI-prompts disclosure line
- [ ] 3 × **Integrity Declaration Forms** signed (one per member) and scanned/merged into the submission
- [ ] Verify video plays (audio + screen capture), ≤ 5 minutes, all three members audible and identified
- [ ] Keep a private backup of report + video + test evidence until marks are released
- [ ] Confirm Turnitin/similarity submission if required by the brief

### 8.4 Your cross-test sign-off (Module 1, Syazwi's code)
Run `python -m tests.test_module1` → expect 5/5 OK; manually exercise `create_employee` full-profile MFA path and `deactivate_employee` → confirm AuditLog records via `view_audit_logs`. Log result in the 15-test matrix.
