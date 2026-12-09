import json
import os
from typing import List, Optional, Union
from typing import overload

from models.employee_models import (
    AuditLog,
    Employee,
    Manager,
    Cook,
    Attendant,
    Mechanic,
    ROLE_CLASS_MAP,
    employee_from_dict,
)

# SHARED INTEGRATION CONTRACT (Module 1 -> Modules 2 & 3):
#   get_all_employees()      -> List[Employee]
#   get_active_employees()   -> List[Employee]   (status == "Active")
#   get_employee_by_id(emp_id: str) -> Optional[Employee]


# ******
# Class EmployeeController
# Implemented by Muhammad Danish Syazwi bin Syaifullizan (113237)
# Association: EmployeeController --> AuthService (injected)
# ******
class EmployeeController:
    def __init__(self, data_file="data/employees.json", auth_service=None, actor_id="HR-001"):
        self.data_file = data_file
        self.actor_id = actor_id
        self.auth_service = auth_service if auth_service is not None else _FallbackAuthService()
        self.__employees = []
        self._load()
        if not self.__employees and not os.path.exists(self.data_file):
            self.seed_default_data()

    # --- persistence -------------------------------------------------------
    def _load(self):
        if not os.path.exists(self.data_file):
            self.__employees = []
            return
        try:
            with open(self.data_file, "r", encoding="utf-8") as fh:
                raw = json.load(fh)
            self.__employees = [employee_from_dict(item) for item in raw]
        except (json.JSONDecodeError, KeyError, ValueError):
            self.__employees = []

    def _save(self):
        directory = os.path.dirname(self.data_file)
        if directory:
            os.makedirs(directory, exist_ok=True)
        tmp_path = self.data_file + ".tmp"
        with open(tmp_path, "w", encoding="utf-8") as fh:
            json.dump([emp.to_dict() for emp in self.__employees], fh, indent=2)
        os.replace(tmp_path, self.data_file)

    def reset_data(self, seeded=True):
        self.__employees = []
        if seeded:
            self.seed_default_data()
        else:
            self._save()

    # --- seeding -----------------------------------------------------------
    def seed_default_data(self):
        seeds = [
            Manager("EMP-10001", "Aiman", "Hakim", 5500.00, "Morning", "Active",
                    "aiman.hakim@ems.local", "012-1110001", department="Operations"),
            Cook("EMP-10002", "Farah", "Nadia", 3200.00, "Morning", "Active",
                 "farah.nadia@ems.local", "012-1110002", cert_expiry="2027-08-15"),
            Attendant("EMP-10003", "Daniel", "Lim", 2400.00, "Afternoon", "Active",
                      "daniel.lim@ems.local", "012-1110003", workstation="Counter B"),
            Mechanic("EMP-10004", "Ravi", "Kumar", 3600.00, "Afternoon", "Active",
                     "ravi.kumar@ems.local", "012-1110004", toolset_id="TOOL-M04"),
        ]
        self.__employees = seeds
        self._save()

    def _next_emp_id(self):
        highest = 10000
        for emp in self.__employees:
            try:
                num = int(str(emp.emp_id).split("-")[-1])
                highest = max(highest, num)
            except (ValueError, IndexError):
                continue
        return f"EMP-{highest + 1}"

    # --- verification ------------------------------------------------------
    def _verify_mfa(self, user_id, mfa_code):
        if not self.auth_service.validate_mfa_code(user_id, mfa_code):
            raise PermissionError("MFA verification failed")
        return True

    # --- Overloaded Method #1: add_employee -------------------------------
    @overload
    def add_employee(self, role: str, first_name: str, last_name: str, salary: float,
                     default_shift: str = "Morning") -> Employee: ...
    @overload
    def add_employee(self, role: str, first_name: str, last_name: str, salary: float,
                     default_shift: str = "Morning", *, email: str, phone: str,
                     role_meta_value: str, mfa_code: str, actor_id: str = "HR-001") -> Employee: ...
    def add_employee(self, role, first_name, last_name, salary, default_shift="Morning",
                     email=None, phone=None, role_meta_value=None, mfa_code=None, actor_id=None):
        actor_id = actor_id or self.actor_id
        if role not in ROLE_CLASS_MAP:
            raise ValueError(f"Invalid role '{role}'. Valid roles: {list(ROLE_CLASS_MAP)}")
        salary_value = float(salary)
        if salary_value <= 0:
            raise ValueError("salary must be greater than 0")

        full_profile = email is not None or phone is not None or role_meta_value is not None
        if full_profile:
            self._verify_mfa(actor_id, mfa_code)

        emp_id = self._next_emp_id()
        cls = ROLE_CLASS_MAP[role]
        kwargs = dict(emp_id=emp_id, first_name=first_name, last_name=last_name,
                      salary=salary_value, default_shift=default_shift,
                      status="Active", email=email or "", phone=phone or "")
        if cls is Manager:
            emp = Manager(department=role_meta_value or "Administration", **kwargs)
        elif cls is Cook:
            emp = Cook(cert_expiry=role_meta_value or "2027-12-31", **kwargs)
        elif cls is Attendant:
            emp = Attendant(workstation=role_meta_value or "Front Counter", **kwargs)
        else:
            emp = Mechanic(toolset_id=role_meta_value or "TOOL-A01", **kwargs)

        emp.add_audit_entry(actor_id, "create", "", emp_id)
        self.__employees.append(emp)
        self._save()
        return emp

    # --- Overloaded Method #2: search_employee ----------------------------
    @overload
    def search_employee(self, emp_id: str) -> Optional[Employee]: ...
    @overload
    def search_employee(self, first_name: str, last_name: str) -> List[Employee]: ...
    @overload
    def search_employee(self, role: Optional[str] = None, shift: Optional[str] = None) -> List[Employee]: ...
    def search_employee(self, *args, **kwargs):
        if len(args) == 1 and isinstance(args[0], str) and not kwargs:
            return self.get_employee_by_id(args[0])
        if len(args) == 2:
            first, last = str(args[0]).lower(), str(args[1]).lower()
            return [e for e in self.__employees
                    if e.first_name.lower() == first and e.last_name.lower() == last]
        role = kwargs.get("role")
        shift = kwargs.get("shift")
        results = list(self.__employees)
        if role:
            results = [e for e in results if e.role == role]
        if shift:
            results = [e for e in results if e.default_shift == shift]
        return results

    # --- Overloaded Method #3: modify_employee ----------------------------
    @overload
    def modify_employee(self, emp_id: str, *, new_salary: float, mfa_code: str) -> Employee: ...
    @overload
    def modify_employee(self, emp_id: str, *, new_shift: str) -> Employee: ...
    @overload
    def modify_employee(self, emp_id: str, *, email: str, phone: str) -> Employee: ...
    def modify_employee(self, emp_id, new_salary=None, mfa_code=None, new_shift=None,
                        email=None, phone=None, actor_id=None):
        actor_id = actor_id or self.actor_id
        emp = self.get_employee_by_id(emp_id)
        if emp is None:
            raise KeyError(f"Employee {emp_id} not found")

        if new_salary is not None:
            self._verify_mfa(actor_id, mfa_code)
            emp.update_salary(new_salary, actor_id)
        elif new_shift is not None:
            emp.update_shift(new_shift, actor_id)
        elif email is not None or phone is not None:
            emp.update_contact(email if email is not None else emp.email,
                               phone if phone is not None else emp.phone,
                               actor_id)
        else:
            raise ValueError("No modification fields provided")

        self._save()
        return emp

    # --- CRUD: delete (soft) ----------------------------------------------
    def deactivate_employee(self, emp_id, actor_id=None):
        actor_id = actor_id or self.actor_id
        emp = self.get_employee_by_id(emp_id)
        if emp is None:
            raise KeyError(f"Employee {emp_id} not found")
        emp.deactivate(actor_id)
        self._save()
        return emp

    # --- Shared read contracts ---------------------------------------------
    def get_all_employees(self):
        return list(self.__employees)

    def get_active_employees(self):
        return [e for e in self.__employees if e.status == "Active"]

    def get_employee_by_id(self, emp_id):
        if emp_id is None:
            return None
        target = str(emp_id).strip().upper()
        for emp in self.__employees:
            if emp.emp_id.upper() == target:
                return emp
        return None

    def get_employees_by_role(self, role):
        return [e for e in self.__employees if e.role == role]


class _FallbackAuthService:
    """Used only when no AuthService is injected (standalone Module 1 usage/tests)."""

    def validate_mfa_code(self, user_id, code):
        return str(code) == "123456"
