# ******
# Class EmployeeView
# Implemented by Muhammad Danish Syazwi bin Syaifullizan (113237)
# ******
class EmployeeView:
    PROMPT = "[EMPLOYEE] > "

    def __init__(self, controller=None):
        self.controller = controller

    def _print_help(self):
        print("\nEmployee Management Commands:")
        print("  create_employee     - Add a new employee")
        print("  list_employees      - List all employees")
        print("  search_employee     - Search by ID / name / role / shift")
        print("  modify_employee     - Modify salary / shift / contact")
        print("  deactivate_employee - Soft-delete (Terminate) an employee")
        print("  calc_pay            - Calculate monthly pay for an employee")
        print("  view_audit_logs     - View audit trail for an employee")
        print("  reset_demo          - Reset demo data")
        print("  back                - Return to main menu")

    def run(self):
        if self.controller is None:
            print("[ERROR] EmployeeController not wired.")
            return
        self._print_help()
        while True:
            try:
                raw = input(self.PROMPT).strip()
            except (EOFError, KeyboardInterrupt):
                print()
                break
            if not raw:
                continue
            parts = raw.split()
            cmd = parts[0].lower()
            try:
                if cmd in ("back", "0", "exit"):
                    break
                elif cmd in ("help", "?"):
                    self._print_help()
                elif cmd in ("1", "create_employee"):
                    self._create_employee()
                elif cmd in ("2", "list_employees"):
                    self._list_employees()
                elif cmd in ("3", "search_employee"):
                    self._search_employee()
                elif cmd in ("4", "modify_employee"):
                    self._modify_employee()
                elif cmd in ("5", "deactivate_employee"):
                    self._deactivate_employee()
                elif cmd in ("6", "calc_pay"):
                    self._calc_pay()
                elif cmd in ("7", "view_audit_logs"):
                    self._view_audit_logs()
                elif cmd in ("8", "reset_demo"):
                    self.controller.reset_data(seeded=True)
                    print("Demo data reset.")
                else:
                    print(f"[ERROR] Unknown command: {cmd}. Type 'help'.")
            except KeyError as exc:
                print(f"[ERROR] {exc}")
            except ValueError as exc:
                print(f"[ERROR] {exc}")
            except PermissionError as exc:
                print(f"[ERROR] {exc}")

    def _create_employee(self):
        role = input("Role (Manager/Cook/Attendant/Mechanic): ").strip()
        first = input("First name: ").strip()
        last = input("Last name: ").strip()
        salary = float(input("Salary (RM): ").strip())
        shift = input("Default shift (Morning/Afternoon) [Morning]: ").strip() or "Morning"
        full = input("Full profile with MFA? (y/N): ").strip().lower() == "y"
        if full:
            email = input("Email: ").strip()
            phone = input("Phone: ").strip()
            meta = input("Role meta (dept/cert/station/toolset): ").strip()
            mfa = input("MFA code: ").strip()
            emp = self.controller.add_employee(role, first, last, salary, shift,
                                               email=email, phone=phone,
                                               role_meta_value=meta, mfa_code=mfa)
        else:
            emp = self.controller.add_employee(role, first, last, salary, shift)
        print(f"Created {emp.emp_id} - {emp.get_full_name()} ({emp.role})")

    def _list_employees(self):
        employees = self.controller.get_all_employees()
        if not employees:
            print("No employees found.")
            return
        for emp in employees:
            print(f"{emp.emp_id} | {emp.get_full_name():<20} | {emp.role:<10} | "
                  f"{emp.default_shift:<9} | {emp.status:<10} | RM{emp.salary:.2f}")

    def _search_employee(self):
        mode = input("Search by (id/name/role/shift): ").strip().lower()
        if mode == "id":
            emp = self.controller.search_employee(input("Employee ID: ").strip())
            print(emp.get_role_summary() if emp else "[ERROR] Not found")
        elif mode == "name":
            first = input("First name: ").strip()
            last = input("Last name: ").strip()
            for emp in self.controller.search_employee(first, last):
                print(f"{emp.emp_id} | {emp.get_full_name()} | {emp.role}")
        elif mode == "role":
            for emp in self.controller.search_employee(role=input("Role: ").strip()):
                print(f"{emp.emp_id} | {emp.get_full_name()} | {emp.role}")
        elif mode == "shift":
            for emp in self.controller.search_employee(shift=input("Shift: ").strip()):
                print(f"{emp.emp_id} | {emp.get_full_name()} | {emp.default_shift}")
        else:
            print("[ERROR] Unknown search mode")

    def _modify_employee(self):
        emp_id = input("Employee ID: ").strip()
        field = input("Field to modify (salary/shift/contact): ").strip().lower()
        if field == "salary":
            new_salary = float(input("New salary: ").strip())
            mfa = input("MFA code: ").strip()
            emp = self.controller.modify_employee(emp_id, new_salary=new_salary, mfa_code=mfa)
        elif field == "shift":
            emp = self.controller.modify_employee(emp_id, new_shift=input("New shift: ").strip())
        elif field == "contact":
            emp = self.controller.modify_employee(emp_id,
                                                  email=input("New email: ").strip(),
                                                  phone=input("New phone: ").strip())
        else:
            print("[ERROR] Unknown field")
            return
        print(f"Updated {emp.emp_id}: salary=RM{emp.salary:.2f}, shift={emp.default_shift}, contact={emp.email}/{emp.phone}")

    def _deactivate_employee(self):
        emp = self.controller.deactivate_employee(input("Employee ID to terminate: ").strip())
        print(f"{emp.emp_id} status is now {emp.status}")

    def _calc_pay(self):
        emp = self.controller.get_employee_by_id(input("Employee ID: ").strip())
        if emp is None:
            print("[ERROR] Employee not found")
            return
        ot = float(input("Overtime hours [0]: ").strip() or "0")
        print(f"{emp.get_full_name()} monthly pay: RM{emp.calculate_monthly_pay(ot):.2f}")
        print(emp.get_role_summary())

    def _view_audit_logs(self):
        emp = self.controller.get_employee_by_id(input("Employee ID: ").strip())
        if emp is None:
            print("[ERROR] Employee not found")
            return
        logs = emp.get_audit_logs()
        if not logs:
            print("No audit entries.")
            return
        for log in logs:
            print(log.format_log())
