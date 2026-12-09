# Owner: Muhammad Danish Syazwi bin Syaifullizan (113237)
# Module 1 - Employee Management
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from controllers.employee_controller import EmployeeController
from models.employee_models import Cook, Manager, Mechanic, Attendant
from models.report_models import AuthService

TEST_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "test_employees.json")


def fresh_controller():
    if os.path.exists(TEST_FILE):
        os.remove(TEST_FILE)
    return EmployeeController(data_file=TEST_FILE, auth_service=AuthService())


class TestModule1(unittest.TestCase):
    def setUp(self):
        self.controller = fresh_controller()

    @classmethod
    def tearDownClass(cls):
        if os.path.exists(TEST_FILE):
            os.remove(TEST_FILE)

    def test_tc_e01_add_valid_cook_profile(self):
        emp = self.controller.add_employee(
            "Cook", "Test", "Chef", 3000.0, "Morning",
            email="test.chef@ems.local", phone="012-9990001",
            role_meta_value="2028-01-01", mfa_code="123456", actor_id="HR-001",
        )
        self.assertEqual(emp.emp_id, "EMP-10005")
        self.assertEqual(emp.status, "Active")
        self.assertEqual(emp.role, "Cook")
        self.assertEqual(emp.cert_expiry, "2028-01-01")

    def test_tc_e02_reject_invalid_role_and_negative_salary(self):
        with self.assertRaises(ValueError):
            self.controller.add_employee("Wizard", "Bad", "Role", 3000.0)
        with self.assertRaises(ValueError):
            self.controller.add_employee("Cook", "Bad", "Salary", -100.0)
        with self.assertRaises(ValueError):
            self.controller.add_employee("Manager", "Zero", "Pay", 0)

    def test_tc_e03_modify_salary_with_mfa_and_audit_log(self):
        self.controller.modify_employee("EMP-10001", new_salary=6000.0, mfa_code="123456", actor_id="HR-001")
        emp = self.controller.get_employee_by_id("EMP-10001")
        self.assertEqual(emp.salary, 6000.0)
        logs = emp.get_audit_logs()
        salary_logs = [log for log in logs if log.field_changed == "salary"]
        self.assertTrue(salary_logs)
        self.assertEqual(salary_logs[-1].old_value, "5500.0")
        self.assertEqual(salary_logs[-1].new_value, "6000.0")

    def test_tc_e04_soft_delete_retains_record(self):
        self.controller.deactivate_employee("EMP-10002")
        emp = self.controller.get_employee_by_id("EMP-10002")
        self.assertEqual(emp.status, "Terminated")
        active_ids = [e.emp_id for e in self.controller.get_active_employees()]
        self.assertNotIn("EMP-10002", active_ids)
        all_ids = [e.emp_id for e in self.controller.get_all_employees()]
        self.assertIn("EMP-10002", all_ids)

    def test_tc_e05_search_overloads_pay_and_persistence(self):
        by_id = self.controller.search_employee("EMP-10001")
        self.assertIsNotNone(by_id)
        self.assertEqual(by_id.role, "Manager")

        by_name = self.controller.search_employee("Farah", "Nadia")
        self.assertEqual([e.emp_id for e in by_name], ["EMP-10002"])

        cooks = self.controller.search_employee(role="Cook")
        self.assertTrue(all(e.role == "Cook" for e in cooks))
        self.assertIn("EMP-10002", [e.emp_id for e in cooks])

        mechanic = self.controller.get_employee_by_id("EMP-10004")
        self.assertEqual(mechanic.calculate_monthly_pay(0), round(3600.0 + 150.0, 2))

        # JSON reload persistence
        reloaded = EmployeeController(data_file=TEST_FILE, auth_service=AuthService())
        persisted = reloaded.get_employee_by_id("EMP-10001")
        self.assertIsNotNone(persisted)
        self.assertEqual(persisted.get_full_name(), "Aiman Hakim")


if __name__ == "__main__":
    unittest.main(verbosity=2)
