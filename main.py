"""
Employee Management System (EMS)
TMF2243 G02 - Object-Oriented Software Development
Associate Professor Dr Cheah Wai Shiang | Group 01 | UNIMAS

Execution Instructions:
    1. Python 3.9+ required. Standard library only - zero external dependencies.
    2. Run from the project root:  python main.py
    3. Data is persisted as JSON under data/ (employees.json, schedules.json, reports.json).
    4. Exports (CSV/PDF) are written to exports/.
    5. Run the test suites with:
         python -m tests.test_module1
         python -m tests.test_module2
         python -m tests.test_module3
       or all at once:  python -m unittest discover tests

Demo Credentials:
    HR-001  (HR Manager)   MFA code: 123456
    MGR-001 (Manager)      MFA code: 654321
    MFA locks after 5 consecutive failed attempts (NFR-SEC-006).

AI Usage Documentation (Coding):
    Prompt Used:
        "Implement the complete TMF2243 G02 EMS codebase from the shared scaffold:
         Module 1 (Employee Management), Module 2 (Schedule/Attendance/Leave),
         Module 3 (Reporting/MFA), MVC separation, JSON persistence, 15 test cases,
         Python 3.9+ standard library only."
    Output Used & Modified:
        AI-generated class skeletons, JSON (de)serialisation, CLI loops, PDF writer and
        test scaffolding were used as a starting point and then reviewed, corrected
        (e.g. overload dispatch, PDF byte offsets, leave-balance deduction), and
        restructured to match the course specification (attribution banners, MVC
        boundaries, UML relationship comments, naming conventions).
    Justification & Supporting Evidence:
        AI was used as a pair-programming assistant for boilerplate and repetitive
        serialisation code. All business rules (Single Shift Rule, Role Coverage Alert,
        MFA lockout, soft-delete, leave balance deduction) were reviewed and verified
        by running the automated test suites (python -m tests.test_module1/2/3) and by
        manual CLI walkthroughs. Each group member remains responsible for their own
        module's correctness and academic integrity declaration.
"""

from controllers.employee_controller import EmployeeController
from controllers.schedule_controller import ScheduleController
from controllers.report_controller import ReportController
from models.report_models import AuthService
from views.employee_view import EmployeeView
from views.schedule_view import ScheduleView
from views.report_view import ReportView


def main():
    auth_service = AuthService()
    emp_controller = EmployeeController(auth_service=auth_service)
    schedule_controller = ScheduleController(emp_controller)
    report_controller = ReportController(emp_controller, schedule_controller, auth_service)

    employee_view = EmployeeView(emp_controller)
    schedule_view = ScheduleView(schedule_controller)
    report_view = ReportView(report_controller)

    while True:
        print("\n===== Employee Management System (EMS) =====")
        print("[1] Module 1 (Syazwi) - Employee Management")
        print("[2] Module 2 (Hafiz)  - Schedule & Attendance")
        print("[3] Module 3 (Harry)  - Reports & Auth")
        print("[0] Exit")
        try:
            choice = input("[EMS] > ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if choice == "1":
            employee_view.run()
        elif choice == "2":
            schedule_view.run()
        elif choice == "3":
            report_view.run()
        elif choice == "0":
            print("Goodbye.")
            break
        else:
            print("[ERROR] Invalid option. Please choose 0-3.")


if __name__ == "__main__":
    main()
