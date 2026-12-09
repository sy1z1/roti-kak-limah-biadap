# ******
# Class ReportView
# Implemented by Harry Lyster anak Jeoffery (110124)
# ******
class ReportView:
    PROMPT = "[REPORT] > "

    def __init__(self, controller=None):
        self.controller = controller

    def _print_help(self):
        print("\nReporting Commands:")
        print("  generate_accounting_report - Generate accounting report (MFA required)")
        print("  generate_staffing_report   - Generate staffing report")
        print("  list_reports               - List saved reports")
        print("  view_report                - View a report by ID")
        print("  export_report              - Export report to CSV or PDF")
        print("  modify_report              - Modify report notes")
        print("  delete_report              - Delete a report")
        print("  filter_staffing            - Count active staff by role [and shift]")
        print("  unlock_mfa                 - Reset MFA lockout for a user")
        print("  reset_demo                 - Reset demo data")
        print("  back                       - Return to main menu")

    def run(self):
        if self.controller is None:
            print("[ERROR] ReportController not wired.")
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
                elif cmd in ("1", "generate_accounting_report"):
                    self._generate_accounting()
                elif cmd in ("2", "generate_staffing_report"):
                    self._generate_staffing()
                elif cmd in ("3", "list_reports"):
                    self._list_reports()
                elif cmd in ("4", "view_report"):
                    self._view_report()
                elif cmd in ("5", "export_report"):
                    self._export_report()
                elif cmd in ("6", "modify_report"):
                    self._modify_report()
                elif cmd in ("7", "delete_report"):
                    self._delete_report()
                elif cmd in ("8", "filter_staffing"):
                    self._filter_staffing()
                elif cmd in ("9", "unlock_mfa"):
                    self._unlock_mfa()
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

    def _generate_accounting(self):
        actor = input("Actor ID [HR-001]: ").strip() or "HR-001"
        role = input("Actor role (HR/Manager) [HR]: ").strip() or "HR"
        period = input("Pay period (YYYY-MM): ").strip() or "2026-11"
        mfa = input("MFA code: ").strip()
        report = self.controller.generate_report(actor, role, pay_period=period, mfa_code=mfa)
        print(report.format_output())
        print(f"Saved as {report.report_id}")

    def _generate_staffing(self):
        actor = input("Actor ID [HR-001]: ").strip() or "HR-001"
        role = input("Actor role [HR]: ").strip() or "HR"
        report = self.controller.generate_report(actor, role)
        print(report.format_output())
        print(f"Saved as {report.report_id}")

    def _list_reports(self):
        reports = self.controller.list_reports()
        if not reports:
            print("No reports saved.")
            return
        for r in reports:
            print(f"{r.report_id} | {r.__class__.__name__:<17} | {r.title} | exported={r.is_exported}")

    def _view_report(self):
        report_id = input("Report ID: ").strip()
        report = self.controller.get_report_by_id(report_id)
        if report is None:
            print("[ERROR] Report not found")
            return
        print(report.format_output())
        print(f"Notes: {report.notes or '(none)'}")

    def _export_report(self):
        report_id = input("Report ID: ").strip()
        fmt = input("Format (CSV/PDF): ").strip().upper()
        custom = input("Custom path (blank for default exports/): ").strip()
        path = self.controller.export_report(report_id, fmt, custom) if custom else self.controller.export_report(report_id, fmt)
        print(f"Exported to {path}")

    def _modify_report(self):
        report_id = input("Report ID: ").strip()
        notes = input("New notes: ").strip()
        report = self.controller.modify_report_notes(report_id, notes)
        print(f"Updated notes on {report.report_id}")

    def _delete_report(self):
        report_id = input("Report ID to delete: ").strip()
        self.controller.delete_report(report_id)
        print(f"Report {report_id} deleted.")

    def _filter_staffing(self):
        role = input("Role (Manager/Cook/Attendant/Mechanic): ").strip()
        shift = input("Shift (Morning/Afternoon, blank for all): ").strip()
        count = self.controller.filter_staffing(role, shift) if shift else self.controller.filter_staffing(role)
        print(f"Active {role}{' / ' + shift if shift else ''}: {count}")

    def _unlock_mfa(self):
        user_id = input("User ID to unlock: ").strip()
        self.controller.reset_mfa(user_id)
        print(f"MFA attempts reset for {user_id}")
