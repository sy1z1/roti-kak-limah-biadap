# Employee Management System (EMS)

**TMF2243 G02 - Object-Oriented Software Development | UNIMAS**
Associate Professor Dr Cheah Wai Shiang | Group 01

CLI-based Employee Management System built with MVC architecture and JSON storage. Python 3.9+ standard library only — zero external dependencies.

## Group Members & File Ownership

| Name | Matric No | Module | Files Owned |
|------|-----------|--------|-------------|
| Muhammad Danish Syazwi bin Syaifullizan | 113237 | Module 1 - Employee Management | `models/employee_models.py`, `controllers/employee_controller.py`, `views/employee_view.py`, `tests/test_module1.py` |
| Hafiz Aqimi bin Juhaili | 110090 | Module 2 - Schedule & Attendance | `models/schedule_models.py`, `controllers/schedule_controller.py`, `views/schedule_view.py`, `tests/test_module2.py` |
| Harry Lyster anak Jeoffery | 110124 | Module 3 - Reports & Auth | `models/report_models.py`, `controllers/report_controller.py`, `views/report_view.py`, `tests/test_module3.py` |

## Folder Layout

```
ems_project/
├── main.py
├── README.md
├── .gitignore
├── data/                  # employees.json, schedules.json, reports.json (auto-created)
├── exports/               # generated CSV/PDF reports
├── models/                # domain models (encapsulated state, ABC bases)
├── controllers/           # business logic, JSON persistence, MFA, integration
├── views/                 # CLI views (talk only to controllers)
└── tests/                 # 15 test cases (5 per module)
```

## How to Run

```bash
python main.py
```

Inside the CLI, type `help` (or a command name such as `create_employee`, `assign_shift`, `generate_accounting_report`) or use the numeric shortcuts. Type `back` to return to the main menu, `0` to exit.

## How to Run Tests

```bash
python -m tests.test_module1
python -m tests.test_module2
python -m tests.test_module3
```

or all at once:

```bash
python -m unittest discover tests
```

## Demo Credentials

| User ID | Role | MFA Code |
|---------|------|----------|
| `HR-001` | HR Manager | `123456` |
| `MGR-001` | Manager | `654321` |

MFA locks a user after 5 consecutive failed attempts (NFR-SEC-006). Use `unlock_mfa` in the Report module to reset a lockout.

## Seeded Demo Data

**Module 1 — Employees** (`data/employees.json`): EMP-10001 Aiman Hakim (Manager), EMP-10002 Farah Nadia (Cook), EMP-10003 Daniel Lim (Attendant), EMP-10004 Ravi Kumar (Mechanic).

**Module 2 — Schedules** (`data/schedules.json`): SHF-1001/SHF-1002 shifts on 2026-12-10, ATT-1001 attendance (2.0h OT), LVE-1001 pending annual leave.

**Module 3 — Reports** (`data/reports.json`): REP-1001 (Accounting 2026-11), REP-1002 (Staffing Current), REP-1003 (Accounting 2026-10 archived).

## Shared Method Contracts Between Modules

### Module 1 -> Modules 2 & 3 (`EmployeeController`)
- `get_all_employees()` -> `list[Employee]`
- `get_active_employees()` -> `list[Employee]` (status == "Active")
- `get_employee_by_id(emp_id)` -> `Employee | None`
- Storage: `data/employees.json`

### Module 2 -> Module 3 (`ScheduleController`)
- `get_attendance_records()` -> `list[AttendanceRecord]`
- `get_overtime_by_employee()` -> `dict[str, float]`
- `ScheduleController(employee_controller)` — constructor injection of Module 1
- Storage: `data/schedules.json`

### Module 3 (`ReportController`, `AuthService`)
- `ReportController(employee_controller, schedule_controller, auth_service)` — constructor injection of Modules 1 & 2
- `AuthService.validate_mfa_code(user_id, code) -> bool`
- Storage: `data/reports.json`; exports written to `exports/`

## Mandatory OOP Checklist

- [x] At least 4 attributes and 4 methods per class
- [x] At least 4 objects instantiated per module (seeded)
- [x] Superclass/subclass relationships (`Employee` -> Manager/Cook/Attendant/Mechanic; `WorkRecord` -> ShiftAssignment/AttendanceRecord/LeaveRequest; `BaseReport` -> AccountingReport/StaffingReport)
- [x] At least 3 overloaded methods per module (`@overload`)
- [x] At least 2 overridden methods per module (`calculate_monthly_pay`, `get_role_summary`, `to_dict`, `validate`, `get_summary`, `generate`, `format_output`)
- [x] Full CRUD (Add / Modify / Delete or soft-delete)
- [x] At least 5 test cases per module (15 total)

## Notes

- Standard library only. No third-party packages required.
- `data/test_*.json` is gitignored for test isolation.
- Soft-delete: employees are flagged `Terminated`, never physically removed.
- AI usage is documented in the `main.py` docstring (Execution Instructions & AI Usage Documentation).
