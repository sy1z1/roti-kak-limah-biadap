# ******
# Class ScheduleView
# Implemented by Hafiz Aqimi bin Juhaili (110090)
# ******
class ScheduleView:
    PROMPT = "[SCHEDULE] > "

    def __init__(self, controller=None):
        self.controller = controller

    def _print_help(self):
        print("\nSchedule & Attendance Commands:")
        print("  assign_shift   - Assign a shift (single date or range)")
        print("  view_roster    - View roster (all / by date / by date+shift)")
        print("  modify_shift   - Swap a shift Morning <-> Afternoon")
        print("  delete_shift   - Remove a shift assignment")
        print("  clock_in       - Clock in an employee")
        print("  clock_out      - Clock out an employee")
        print("  submit_leave   - Submit a leave request")
        print("  process_leave  - Approve / reject / modify a leave request")
        print("  view_records   - View attendance & leave records")
        print("  reset_demo     - Reset demo data")
        print("  back           - Return to main menu")

    def run(self):
        if self.controller is None:
            print("[ERROR] ScheduleController not wired.")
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
                elif cmd in ("1", "assign_shift"):
                    self._assign_shift()
                elif cmd in ("2", "view_roster"):
                    self._view_roster()
                elif cmd in ("3", "modify_shift"):
                    self._modify_shift()
                elif cmd in ("4", "delete_shift"):
                    self._delete_shift()
                elif cmd in ("5", "clock_in"):
                    self._clock_in()
                elif cmd in ("6", "clock_out"):
                    self._clock_out()
                elif cmd in ("7", "submit_leave"):
                    self._submit_leave()
                elif cmd in ("8", "process_leave"):
                    self._process_leave()
                elif cmd in ("9", "view_records"):
                    self._view_records()
                elif cmd in ("10", "reset_demo"):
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

    def _assign_shift(self):
        emp_id = input("Employee ID: ").strip()
        mode = input("Single date (s) or range (r)? [s]: ").strip().lower() or "s"
        shift = input("Shift (Morning/Afternoon): ").strip()
        manager = input("Manager ID [HR-001]: ").strip() or "HR-001"
        if mode == "r":
            start = input("Start date (YYYY-MM-DD): ").strip()
            end = input("End date (YYYY-MM-DD): ").strip()
            assignments, warnings = self.controller.assign_shift(emp_id, start, end, shift, manager)
            for a in assignments:
                print("Assigned:", a.get_summary())
            for w in warnings:
                print(w)
        else:
            date_str = input("Date (YYYY-MM-DD): ").strip()
            a = self.controller.assign_shift(emp_id, date_str, shift, manager)
            print("Assigned:", a.get_summary())
            for w in self.controller.check_role_coverage(date_str, shift):
                print(w)

    def _view_roster(self):
        date_str = input("Date filter (YYYY-MM-DD, blank for all): ").strip()
        shift = input("Shift filter (Morning/Afternoon, blank for all): ").strip()
        if date_str and shift:
            rows = self.controller.view_roster(date_str, shift)
        elif date_str:
            rows = self.controller.view_roster(date_str)
        else:
            rows = self.controller.view_roster()
        if not rows:
            print("No shifts found.")
            return
        for a in rows:
            print(a.get_summary())

    def _modify_shift(self):
        record_id = input("Shift record ID: ").strip()
        new_shift = input("New shift (Morning/Afternoon): ").strip()
        a = self.controller.modify_shift(record_id, new_shift)
        print("Modified:", a.get_summary())

    def _delete_shift(self):
        record_id = input("Shift record ID to delete: ").strip()
        self.controller.delete_shift(record_id)
        print(f"Shift {record_id} deleted.")

    def _clock_in(self):
        emp_id = input("Employee ID: ").strip()
        date_str = input("Date (YYYY-MM-DD): ").strip()
        time_str = input("Clock-in time (HH:MM): ").strip()
        record = self.controller.clock_in(emp_id, date_str, time_str)
        late = " (LATE)" if record.is_late else ""
        print(f"Clocked in {emp_id} at {record.clock_in_time}{late}")

    def _clock_out(self):
        emp_id = input("Employee ID: ").strip()
        date_str = input("Date (YYYY-MM-DD): ").strip()
        time_str = input("Clock-out time (HH:MM): ").strip()
        record = self.controller.clock_out(emp_id, date_str, time_str)
        print(f"Clocked out {emp_id} at {record.clock_out_time} | Overtime: {record.overtime_hours:.2f}h")

    def _submit_leave(self):
        emp_id = input("Employee ID: ").strip()
        leave_type = input("Leave type (Annual/Sick/Unpaid): ").strip()
        start = input("Start date (YYYY-MM-DD): ").strip()
        end = input("End date (YYYY-MM-DD): ").strip()
        req = self.controller.submit_leave(emp_id, leave_type, start, end)
        print("Submitted:", req.get_summary())
        print(f"Remaining Annual Leave balance: {self.controller.get_leave_balance(emp_id)} day(s)")

    def _process_leave(self):
        request_id = input("Leave request ID: ").strip()
        manager = input("Manager ID [HR-001]: ").strip() or "HR-001"
        action = input("Action (approve/reject/modify): ").strip().lower()
        if action == "reject":
            reason = input("Rejection reason: ").strip()
            req = self.controller.process_leave(request_id, manager, reason=reason)
        elif action == "modify":
            new_start = input("New start (YYYY-MM-DD): ").strip()
            new_end = input("New end (YYYY-MM-DD): ").strip()
            req = self.controller.process_leave(request_id, manager, new_start=new_start, new_end=new_end)
        else:
            req = self.controller.process_leave(request_id, manager)
        print("Result:", req.get_summary())

    def _view_records(self):
        print("\n-- Attendance --")
        for r in self.controller.get_attendance_records():
            print(r.get_summary())
        print("\n-- Leave Requests --")
        for r in self.controller.get_leave_requests():
            print(r.get_summary())
