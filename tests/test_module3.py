# Owner: Harry Lyster anak Jeoffery (110124)
# Module 3 - Reports & Auth
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from controllers.employee_controller import EmployeeController
from controllers.schedule_controller import ScheduleController
from controllers.report_controller import ReportController
from models.report_models import AuthService

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EMP_FILE = os.path.join(BASE_DIR, "data", "test_employees.json")
SCHED_FILE = os.path.join(BASE_DIR, "data", "test_schedules.json")
REP_FILE = os.path.join(BASE_DIR, "data", "test_reports.json")
EXPORT_DIR = os.path.join(BASE_DIR, "exports")


def fresh_controllers():
    for path in (EMP_FILE, SCHED_FILE, REP_FILE):
        if os.path.exists(path):
            os.remove(path)
    auth = AuthService()
    emp = EmployeeController(data_file=EMP_FILE, auth_service=auth)
    sched = ScheduleController(emp, data_file=SCHED_FILE)
    reports = ReportController(emp, sched, auth, data_file=REP_FILE, export_dir=EXPORT_DIR)
    return emp, sched, auth, reports


class TestModule3(unittest.TestCase):
    def setUp(self):
        self.emp, self.sched, self.auth, self.reports = fresh_controllers()

    @classmethod
    def tearDownClass(cls):
        for path in (EMP_FILE, SCHED_FILE, REP_FILE):
            if os.path.exists(path):
                os.remove(path)

    def test_tc_r01_accounting_report_with_valid_mfa(self):
        report = self.reports.generate_report("HR-001", "HR", pay_period="2026-11", mfa_code="123456")
        self.assertEqual(report.report_id.startswith("REP-"), True)
        self.assertGreater(report.gross_payroll, 0)
        self.assertIn("Cook", report.cost_by_role)
        self.assertIn("Morning", report.cost_by_shift)
        # Overtime from seeded ATT-1001 (EMP-10002, 2.0h) should be reflected in pay
        cook_line = next(l for l in report.salary_lines if l["emp_id"] == "EMP-10002")
        self.assertEqual(cook_line["overtime_hours"], 2.0)
        expected = round(3200.0 + 2.0 * (3200.0 / 160.0) * 1.5, 2)
        self.assertEqual(cook_line["gross_pay"], expected)

    def test_tc_r02_invalid_mfa_locks_user_after_5_failures(self):
        with self.assertRaises(PermissionError):
            self.reports.generate_report("MGR-001", "Manager", pay_period="2026-11", mfa_code="000000")
        for _ in range(4):
            with self.assertRaises(PermissionError):
                self.reports.generate_report("MGR-001", "Manager", pay_period="2026-11", mfa_code="000000")
        self.assertTrue(self.auth.is_locked("MGR-001"))
        # Even the correct code is rejected once locked
        with self.assertRaises(PermissionError):
            self.reports.generate_report("MGR-001", "Manager", pay_period="2026-11", mfa_code="654321")

    def test_tc_r03_staffing_report_excludes_terminated(self):
        self.emp.deactivate_employee("EMP-10004")  # Terminate Ravi Kumar (Mechanic)
        report = self.reports.generate_report("HR-001", "HR")
        self.assertNotIn("EMP-10004", [l for l in []])  # sanity no-op
        self.assertEqual(report.total_headcount, 3)
        self.assertNotIn("Mechanic", report.headcount_by_role)
        self.assertEqual(report.role_shift_matrix.get("Cook", {}).get("Morning"), 1)
        self.assertEqual(report.role_shift_matrix.get("Attendant", {}).get("Afternoon"), 1)

    def test_tc_r04_export_report_creates_csv_and_pdf(self):
        report = self.reports.generate_report("HR-001", "HR")
        csv_path = self.reports.export_report(report.report_id, "CSV")
        pdf_path = self.reports.export_report(report.report_id, "PDF")
        self.assertTrue(os.path.exists(csv_path))
        self.assertTrue(os.path.exists(pdf_path))
        self.assertGreater(os.path.getsize(csv_path), 0)
        self.assertGreater(os.path.getsize(pdf_path), 0)
        with open(pdf_path, "rb") as fh:
            self.assertTrue(fh.read(5).startswith(b"%PDF"))

    def test_tc_r05_modify_and_delete_report_with_persistence(self):
        target = self.reports.get_report_by_id("REP-1003")
        self.assertIsNotNone(target)
        self.reports.modify_report_notes("REP-1003", "Reviewed and archived")
        self.assertEqual(self.reports.get_report_by_id("REP-1003").notes, "Reviewed and archived")

        self.reports.delete_report("REP-1003")
        self.assertIsNone(self.reports.get_report_by_id("REP-1003"))

        reloaded = ReportController(self.emp, self.sched, self.auth,
                                    data_file=REP_FILE, export_dir=EXPORT_DIR)
        self.assertIsNone(reloaded.get_report_by_id("REP-1003"))
        remaining_ids = [r.report_id for r in reloaded.list_reports()]
        self.assertIn("REP-1001", remaining_ids)
        self.assertIn("REP-1002", remaining_ids)


if __name__ == "__main__":
    unittest.main(verbosity=2)
