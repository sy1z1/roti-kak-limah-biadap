import re
from abc import ABC, abstractmethod
from datetime import datetime

# UML RELATIONSHIPS (Module 1):
#   Inheritance:  Employee <|-- Manager / Cook / Attendant / Mechanic
#   Composition:  Employee *-- AuditLog   (Employee owns its audit log list; logs die with the employee object)
#   Association:  EmployeeController --> AuthService (injected, defined in Module 3)

STANDARD_MONTHLY_HOURS = 160.0


# ******
# Class AuditLog
# Implemented by Muhammad Danish Syazwi bin Syaifullizan (113237)
# ******
class AuditLog:
    def __init__(self, log_id, timestamp, actor_id, record_id, field_changed, old_value, new_value):
        self.__log_id = log_id
        self.__timestamp = timestamp
        self.__actor_id = actor_id
        self.__record_id = record_id
        self.__field_changed = field_changed
        self.__old_value = old_value
        self.__new_value = new_value

    @property
    def log_id(self):
        return self.__log_id

    @property
    def timestamp(self):
        return self.__timestamp

    @property
    def actor_id(self):
        return self.__actor_id

    @property
    def record_id(self):
        return self.__record_id

    @property
    def field_changed(self):
        return self.__field_changed

    @property
    def old_value(self):
        return self.__old_value

    @property
    def new_value(self):
        return self.__new_value

    def format_log(self):
        return (f"[{self.__timestamp}] {self.__actor_id} changed {self.__field_changed} "
                f"on {self.__record_id}: '{self.__old_value}' -> '{self.__new_value}'")

    def get_diff(self):
        return {"field": self.__field_changed, "old": self.__old_value, "new": self.__new_value}

    def matches_record(self, target_id):
        return self.__record_id == target_id

    def to_dict(self):
        return {
            "log_id": self.__log_id,
            "timestamp": self.__timestamp,
            "actor_id": self.__actor_id,
            "record_id": self.__record_id,
            "field_changed": self.__field_changed,
            "old_value": self.__old_value,
            "new_value": self.__new_value,
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            data.get("log_id"),
            data.get("timestamp"),
            data.get("actor_id"),
            data.get("record_id"),
            data.get("field_changed"),
            data.get("old_value"),
            data.get("new_value"),
        )


# ******
# Class Employee
# Implemented by Muhammad Danish Syazwi bin Syaifullizan (113237)
# ******
class Employee(ABC):
    VALID_SHIFTS = ("Morning", "Afternoon")
    VALID_STATUSES = ("Active", "On-Leave", "Suspended", "Terminated")
    STANDARD_MONTHLY_HOURS = STANDARD_MONTHLY_HOURS

    def __init__(self, emp_id, first_name, last_name, salary, default_shift="Morning",
                 status="Active", email="", phone="", role="Employee"):
        self.__emp_id = emp_id
        self.__first_name = self._validate_name(first_name, "first_name")
        self.__last_name = self._validate_name(last_name, "last_name")
        self.__salary = self._validate_salary(salary)
        self.__default_shift = self._validate_shift(default_shift)
        self.__status = self._validate_status(status)
        self.__email = self._validate_email(email)
        self.__phone = str(phone).strip()
        self.__role = role
        self.__audit_logs = []  # Composition: Employee owns AuditLog list

    @staticmethod
    def _validate_name(value, field):
        if value is None or not str(value).strip():
            raise ValueError(f"{field} must be a non-empty string")
        return str(value).strip()

    @staticmethod
    def _validate_salary(value):
        try:
            salary = float(value)
        except (TypeError, ValueError):
            raise ValueError("salary must be a number")
        if salary <= 0:
            raise ValueError("salary must be greater than 0")
        return salary

    @classmethod
    def _validate_shift(cls, value):
        if value not in cls.VALID_SHIFTS:
            raise ValueError(f"shift must be one of {cls.VALID_SHIFTS}")
        return value

    @classmethod
    def _validate_status(cls, value):
        if value not in cls.VALID_STATUSES:
            raise ValueError(f"status must be one of {cls.VALID_STATUSES}")
        return value

    @staticmethod
    def _validate_email(value):
        value = str(value or "").strip()
        if value and not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", value):
            raise ValueError("email format is invalid")
        return value

    @property
    def emp_id(self):
        return self.__emp_id

    @property
    def first_name(self):
        return self.__first_name

    @first_name.setter
    def first_name(self, value):
        self.__first_name = self._validate_name(value, "first_name")

    @property
    def last_name(self):
        return self.__last_name

    @last_name.setter
    def last_name(self, value):
        self.__last_name = self._validate_name(value, "last_name")

    @property
    def salary(self):
        return self.__salary

    @salary.setter
    def salary(self, value):
        self.__salary = self._validate_salary(value)

    @property
    def default_shift(self):
        return self.__default_shift

    @default_shift.setter
    def default_shift(self, value):
        self.__default_shift = self._validate_shift(value)

    @property
    def status(self):
        return self.__status

    @status.setter
    def status(self, value):
        self.__status = self._validate_status(value)

    @property
    def email(self):
        return self.__email

    @email.setter
    def email(self, value):
        self.__email = self._validate_email(value)

    @property
    def phone(self):
        return self.__phone

    @phone.setter
    def phone(self, value):
        self.__phone = str(value).strip()

    @property
    def role(self):
        return self.__role

    @property
    def is_active(self):
        return self.__status == "Active"

    def get_full_name(self):
        return f"{self.__first_name} {self.__last_name}"

    def add_audit_entry(self, actor_id, field_changed, old_value, new_value):
        entry = AuditLog(
            f"LOG-{datetime.now().strftime('%Y%m%d%H%M%S%f')}",
            datetime.now().isoformat(timespec="seconds"),
            actor_id,
            self.__emp_id,
            field_changed,
            str(old_value),
            str(new_value),
        )
        self.__audit_logs.append(entry)
        return entry

    def get_audit_logs(self):
        return list(self.__audit_logs)

    def set_audit_logs(self, logs):
        self.__audit_logs = list(logs)

    def update_salary(self, new_salary, actor_id):
        old = self.__salary
        self.__salary = self._validate_salary(new_salary)
        self.add_audit_entry(actor_id, "salary", old, self.__salary)

    def update_shift(self, new_shift, actor_id):
        old = self.__default_shift
        self.__default_shift = self._validate_shift(new_shift)
        self.add_audit_entry(actor_id, "default_shift", old, self.__default_shift)

    def update_contact(self, email, phone, actor_id):
        old_email, old_phone = self.__email, self.__phone
        self.__email = self._validate_email(email)
        self.__phone = str(phone).strip()
        self.add_audit_entry(actor_id, "contact", f"{old_email}|{old_phone}", f"{self.__email}|{self.__phone}")

    def update_status(self, new_status, actor_id):
        old = self.__status
        self.__status = self._validate_status(new_status)
        self.add_audit_entry(actor_id, "status", old, self.__status)

    def deactivate(self, actor_id):
        if self.__status == "Terminated":
            raise ValueError(f"Employee {self.__emp_id} is already Terminated")
        old = self.__status
        self.__status = "Terminated"
        self.add_audit_entry(actor_id, "status", old, "Terminated")

    @abstractmethod
    def calculate_monthly_pay(self, overtime_hours=0.0):
        pass

    @abstractmethod
    def get_role_summary(self):
        pass

    def to_dict(self):
        return {
            "role": self.__role,
            "emp_id": self.__emp_id,
            "first_name": self.__first_name,
            "last_name": self.__last_name,
            "salary": self.__salary,
            "default_shift": self.__default_shift,
            "status": self.__status,
            "email": self.__email,
            "phone": self.__phone,
            "audit_logs": [log.to_dict() for log in self.__audit_logs],
        }


# ******
# Class Manager
# Implemented by Muhammad Danish Syazwi bin Syaifullizan (113237)
# Inheritance: Employee <|-- Manager
# ******
class Manager(Employee):
    SUPERVISORY_ALLOWANCE = 500.00

    def __init__(self, emp_id, first_name, last_name, salary, default_shift="Morning",
                 status="Active", email="", phone="", department="Administration"):
        super().__init__(emp_id, first_name, last_name, salary, default_shift, status, email, phone, "Manager")
        self.__department = str(department).strip() or "Administration"

    @property
    def department(self):
        return self.__department

    @department.setter
    def department(self, value):
        value = str(value).strip()
        if not value:
            raise ValueError("department cannot be empty")
        self.__department = value

    # Overridden Method #1
    def calculate_monthly_pay(self, overtime_hours=0.0):
        return round(self.salary + self.SUPERVISORY_ALLOWANCE, 2)

    # Overridden Method #2
    def get_role_summary(self):
        return f"Manager - {self.get_full_name()} | Dept: {self.__department} | Allowance: RM{self.SUPERVISORY_ALLOWANCE:.2f}"

    # Overridden Method #3
    def to_dict(self):
        data = super().to_dict()
        data["department"] = self.__department
        return data


# ******
# Class Cook
# Implemented by Muhammad Danish Syazwi bin Syaifullizan (113237)
# Inheritance: Employee <|-- Cook
# ******
class Cook(Employee):
    OVERTIME_MULTIPLIER = 1.5

    def __init__(self, emp_id, first_name, last_name, salary, default_shift="Morning",
                 status="Active", email="", phone="", cert_expiry="2027-12-31"):
        super().__init__(emp_id, first_name, last_name, salary, default_shift, status, email, phone, "Cook")
        self.__cert_expiry = self._validate_date(cert_expiry)

    @staticmethod
    def _validate_date(value):
        try:
            datetime.strptime(str(value), "%Y-%m-%d")
        except ValueError:
            raise ValueError("cert_expiry must be in YYYY-MM-DD format")
        return str(value)

    @property
    def cert_expiry(self):
        return self.__cert_expiry

    @cert_expiry.setter
    def cert_expiry(self, value):
        self.__cert_expiry = self._validate_date(value)

    def _hourly_rate(self):
        return self.salary / self.STANDARD_MONTHLY_HOURS

    # Overridden Method #1
    def calculate_monthly_pay(self, overtime_hours=0.0):
        overtime_hours = max(0.0, float(overtime_hours or 0.0))
        return round(self.salary + overtime_hours * self._hourly_rate() * self.OVERTIME_MULTIPLIER, 2)

    # Overridden Method #2
    def get_role_summary(self):
        return f"Cook - {self.get_full_name()} | Cert Expiry: {self.__cert_expiry} | OT x{self.OVERTIME_MULTIPLIER}"

    # Overridden Method #3
    def to_dict(self):
        data = super().to_dict()
        data["cert_expiry"] = self.__cert_expiry
        return data


# ******
# Class Attendant
# Implemented by Muhammad Danish Syazwi bin Syaifullizan (113237)
# Inheritance: Employee <|-- Attendant
# ******
class Attendant(Employee):
    OVERTIME_MULTIPLIER = 1.5

    def __init__(self, emp_id, first_name, last_name, salary, default_shift="Afternoon",
                 status="Active", email="", phone="", workstation="Front Counter"):
        super().__init__(emp_id, first_name, last_name, salary, default_shift, status, email, phone, "Attendant")
        self.__workstation = str(workstation).strip() or "Front Counter"

    @property
    def workstation(self):
        return self.__workstation

    @workstation.setter
    def workstation(self, value):
        value = str(value).strip()
        if not value:
            raise ValueError("workstation cannot be empty")
        self.__workstation = value

    def _hourly_rate(self):
        return self.salary / self.STANDARD_MONTHLY_HOURS

    # Overridden Method #1
    def calculate_monthly_pay(self, overtime_hours=0.0):
        overtime_hours = max(0.0, float(overtime_hours or 0.0))
        return round(self.salary + overtime_hours * self._hourly_rate() * self.OVERTIME_MULTIPLIER, 2)

    # Overridden Method #2
    def get_role_summary(self):
        return f"Attendant - {self.get_full_name()} | Station: {self.__workstation} | OT x{self.OVERTIME_MULTIPLIER}"

    # Overridden Method #3
    def to_dict(self):
        data = super().to_dict()
        data["workstation"] = self.__workstation
        return data


# ******
# Class Mechanic
# Implemented by Muhammad Danish Syazwi bin Syaifullizan (113237)
# Inheritance: Employee <|-- Mechanic
# ******
class Mechanic(Employee):
    HAZARD_ALLOWANCE = 150.00
    OVERTIME_MULTIPLIER = 1.75

    def __init__(self, emp_id, first_name, last_name, salary, default_shift="Afternoon",
                 status="Active", email="", phone="", toolset_id="TOOL-A01"):
        super().__init__(emp_id, first_name, last_name, salary, default_shift, status, email, phone, "Mechanic")
        self.__toolset_id = str(toolset_id).strip() or "TOOL-A01"

    @property
    def toolset_id(self):
        return self.__toolset_id

    @toolset_id.setter
    def toolset_id(self, value):
        value = str(value).strip()
        if not value:
            raise ValueError("toolset_id cannot be empty")
        self.__toolset_id = value

    def _hourly_rate(self):
        return self.salary / self.STANDARD_MONTHLY_HOURS

    # Overridden Method #1
    def calculate_monthly_pay(self, overtime_hours=0.0):
        overtime_hours = max(0.0, float(overtime_hours or 0.0))
        return round(self.salary + self.HAZARD_ALLOWANCE + overtime_hours * self._hourly_rate() * self.OVERTIME_MULTIPLIER, 2)

    # Overridden Method #2
    def get_role_summary(self):
        return f"Mechanic - {self.get_full_name()} | Toolset: {self.__toolset_id} | Hazard: RM{self.HAZARD_ALLOWANCE:.2f} | OT x{self.OVERTIME_MULTIPLIER}"

    # Overridden Method #3
    def to_dict(self):
        data = super().to_dict()
        data["toolset_id"] = self.__toolset_id
        return data


ROLE_CLASS_MAP = {
    "Manager": Manager,
    "Cook": Cook,
    "Attendant": Attendant,
    "Mechanic": Mechanic,
}


def employee_from_dict(data):
    role = data.get("role", "Employee")
    cls = ROLE_CLASS_MAP.get(role)
    if cls is None:
        raise ValueError(f"Unknown employee role: {role}")
    common = dict(
        emp_id=data["emp_id"],
        first_name=data["first_name"],
        last_name=data["last_name"],
        salary=data["salary"],
        default_shift=data.get("default_shift", "Morning"),
        status=data.get("status", "Active"),
        email=data.get("email", ""),
        phone=data.get("phone", ""),
    )
    if cls is Manager:
        emp = Manager(department=data.get("department", "Administration"), **common)
    elif cls is Cook:
        emp = Cook(cert_expiry=data.get("cert_expiry", "2027-12-31"), **common)
    elif cls is Attendant:
        emp = Attendant(workstation=data.get("workstation", "Front Counter"), **common)
    else:
        emp = Mechanic(toolset_id=data.get("toolset_id", "TOOL-A01"), **common)
    logs = [AuditLog.from_dict(item) for item in data.get("audit_logs", [])]
    emp.set_audit_logs(logs)
    return emp
