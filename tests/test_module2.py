# Owner: Hafiz Aqimi bin Juhaili (110090)
# Module 2 - Schedule & Attendance
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from controllers.employee_controller import EmployeeController
from controllers.schedule_controller import ScheduleController
from models.report_models import AuthService

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EMP_FILE = os.path.join(BASE_DIR, "data", "test_employees.json")
SCHED_FILE = os.path.join(BASE_DIR, "data", "test_schedules.json")


def fresh_controllers():
    for path in (EMP_FILE, SCHED_FILE):
        if os.path.exists(path):
            os.remove(path)
    emp = EmployeeController(data_file=EMP_FILE, auth_service=AuthService())
    sched = ScheduleController(emp, data_file=SCHED_FILE)
    return emp, sched


class TestModule2(unittest.TestCase):
    def setUp(self):
        self.emp_controller, self.controller = fresh_controllers()

    @classmethod
    def tearDownClass(cls):
        for path in (EMP_FILE, SCHED_FILE):
            if os.path.exists(path):
                os.remove(path)

    def test_tc_s01_assign_valid_morning_shift(self):
        assignment = self.controller.assign_shift("EMP-10002", "2026-12-20", "Morning", "HR-001")
        self.assertEqual(assignment.shift_type, "Morning")
        self.assertEqual(assignment.emp_id, "EMP-10002")
        self.assertEqual(assignment.record_date, "2026-12-20")

    def test_tc_s02_single_shift_rule_blocks_double_booking(self):
        self.controller.assign_shift("EMP-10002", "2026-12-21", "Morning", "HR-001")
        with self.assertRaises(ValueError):
            self.controller.assign_shift("EMP-10002", "2026-12-21", "Afternoon", "HR-001")

    def test_tc_s03_role_coverage_warning_when_no_cook(self):
        # 2026-12-25 has no Cook assigned by default seed
        warnings = self.controller.check_role_coverage("2026-12-25", "Morning")
        self.assertTrue(any("Cook" in w for w in warnings))

    def test_tc_s04_clock_in_out_flags_late_and_overtime(self):
        self.controller.assign_shift("EMP-10003", "2026-12-22", "Morning", "HR-001")
        record = self.controller.clock_in("EMP-10003", "2026-12-22", "08:30")
        self.assertTrue(record.is_late)
        out = self.controller.clock_out("EMP-10003", "2026-12-22", "18:30")
        self.assertEqual(out.overtime_hours, 2.0)

    def test_tc_s05_approve_annual_leave_deducts_and_marks_unavailable(self):
        balance_before = self.controller.get_leave_balance("EMP-10004")
        request = self.controller.submit_leave("EMP-10004", "Annual", "2026-12-28", "2026-12-29")
        approved = self.controller.process_leave(request.record_id, "HR-001")
        self.assertEqual(approved.status, "Approved")
        self.assertEqual(self.controller.get_leave_balance("EMP-10004"), balance_before - 2)
        self.assertTrue(self.controller.roster.is_unavailable("EMP-10004", "2026-12-28"))
        self.assertTrue(self.controller.roster.is_unavailable("EMP-10004", "2026-12-29"))

        # Reject path via overload
        req2 = self.controller.submit_leave("EMP-10004", "Sick", "2027-01-05", "2027-01-05")
        rejected = self.controller.process_leave(req2.record_id, "HR-001", reason="Insufficient documentation")
        self.assertEqual(rejected.status, "Rejected")

        # Modify-and-approve path via overload
        req3 = self.controller.submit_leave("EMP-10004", "Annual", "2027-02-01", "2027-02-01")
        modified = self.controller.process_leave(req3.record_id, "HR-001",
                                                 new_start="2027-02-02", new_end="2027-02-03")
        self.assertEqual(modified.status, "Approved")
        self.assertEqual(modified.record_date, "2027-02-02")

        # JSON persistence round-trip
        reloaded = ScheduleController(self.emp_controller, data_file=SCHED_FILE)
        self.assertTrue(any(r.record_id == approved.record_id for r in reloaded.get_leave_requests()))


if __name__ == "__main__":
    unittest.main(verbosity=2)
