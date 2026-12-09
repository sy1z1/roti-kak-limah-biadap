import csv
import os
from abc import ABC, abstractmethod
from datetime import datetime

# UML RELATIONSHIPS (Module 3):
#   Inheritance:  BaseReport <|-- AccountingReport / StaffingReport
#   Association:  BaseReport --> Employee          (reports read Employee objects)
#   Association:  AccountingReport --> AttendanceRecord (overtime hours per employee)
#   Association:  EmployeeController --> AuthService / ReportController --> AuthService


# ******
# Class AuthService
# Implemented by Harry Lyster anak Jeoffery (110124)
# Association: EmployeeController / ReportController --> AuthService
# ******
class AuthService:
    def __init__(self):
        self.__valid_totp_codes = {"HR-001": "123456", "MGR-001": "654321"}
        self.__failed_attempts = {}
        self.__max_attempts = 5
        self.__locked_users = set()

    @property
    def max_attempts(self):
        return self.__max_attempts

    def generate_mfa_challenge(self, user_id):
        user_id = str(user_id).strip().upper()
        if self.is_locked(user_id):
            raise PermissionError(f"User {user_id} is locked after {self.__max_attempts} failed attempts")
        code = self.__valid_totp_codes.get(user_id)
        if code is None:
            raise KeyError(f"No MFA profile for user {user_id}")
        return {"user_id": user_id, "challenge": f"Enter the 6-digit MFA code for {user_id}"}

    # SHARED CONTRACT: validate_mfa_code(user_id, code) -> bool
    def validate_mfa_code(self, user_id, code):
        user_id = str(user_id).strip().upper()
        if self.is_locked(user_id):
            return False
        expected = self.__valid_totp_codes.get(user_id)
        if expected is not None and str(code).strip() == expected:
            self.__failed_attempts[user_id] = 0
            return True
        attempts = self.__failed_attempts.get(user_id, 0) + 1
        self.__failed_attempts[user_id] = attempts
        if attempts >= self.__max_attempts:
            self.__locked_users.add(user_id)
        return False

    def is_locked(self, user_id):
        return str(user_id).strip().upper() in self.__locked_users

    def failed_attempts(self, user_id):
        return self.__failed_attempts.get(str(user_id).strip().upper(), 0)

    def reset_attempts(self, user_id):
        user_id = str(user_id).strip().upper()
        self.__failed_attempts[user_id] = 0
        self.__locked_users.discard(user_id)
        return True


def _write_simple_pdf(filepath, lines):
    """Minimal pure-Python PDF 1.4 writer (text only, no external deps)."""
    def esc(text):
        return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    content_lines = ["BT", "/F1 11 Tf", "50 800 Td", "14 TL"]
    for line in lines:
        content_lines.append(f"({esc(str(line))}) Tj")
        content_lines.append("T*")
    content_lines.append("ET")
    stream = "\n".join(content_lines).encode("latin-1", errors="replace")

    objects = []
    objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    objects.append(b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>")
    objects.append(b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
                   b"/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>")
    objects.append(b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream")
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Courier >>")

    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for i, obj in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf += f"{i} 0 obj\n".encode() + obj + b"\nendobj\n"
    xref_pos = len(pdf)
    pdf += f"xref\n0 {len(objects) + 1}\n".encode()
    pdf += b"0000000000 65535 f \n"
    for off in offsets[1:]:
        pdf += f"{off:010d} 00000 n \n".encode()
    pdf += (f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref_pos}\n%%EOF\n").encode()
    with open(filepath, "wb") as fh:
        fh.write(bytes(pdf))


# ******
# Class BaseReport
# Implemented by Harry Lyster anak Jeoffery (110124)
# Inheritance: BaseReport <|-- AccountingReport / StaffingReport
# Association: BaseReport --> Employee
# ******
class BaseReport(ABC):
    def __init__(self, report_id, title, generated_by="HR-001", generated_at=None, notes=""):
        self.__report_id = str(report_id).strip()
        self.__title = str(title).strip() or "Untitled Report"
        self.__generated_by = str(generated_by).strip() or "HR-001"
        self.__generated_at = generated_at or datetime.now().isoformat(timespec="seconds")
        self.__notes = str(notes or "")
        self.__is_exported = False

    @property
    def report_id(self):
        return self.__report_id

    @property
    def title(self):
        return self.__title

    @property
    def generated_by(self):
        return self.__generated_by

    @property
    def generated_at(self):
        return self.__generated_at

    @property
    def notes(self):
        return self.__notes

    @property
    def is_exported(self):
        return self.__is_exported

    def get_metadata(self):
        return {
            "report_id": self.__report_id,
            "title": self.__title,
            "generated_by": self.__generated_by,
            "generated_at": self.__generated_at,
            "notes": self.__notes,
            "is_exported": self.__is_exported,
            "report_type": self.__class__.__name__,
        }

    def update_notes(self, new_notes):
        self.__notes = str(new_notes or "")
        return self.__notes

    def export_as(self, file_format, filepath):
        file_format = str(file_format).upper()
        directory = os.path.dirname(filepath)
        if directory:
            os.makedirs(directory, exist_ok=True)
        lines = self.format_output().splitlines()
        if file_format == "CSV":
            with open(filepath, "w", newline="", encoding="utf-8") as fh:
                writer = csv.writer(fh)
                for line in lines:
                    writer.writerow([line])
        elif file_format == "PDF":
            _write_simple_pdf(filepath, lines)
        else:
            raise ValueError("file_format must be 'CSV' or 'PDF'")
        self.__is_exported = True
        return filepath

    def to_dict(self):
        meta = self.get_metadata()
        meta["report_type"] = self.__class__.__name__
        return meta

    @abstractmethod
    def generate(self, employees, overtime_map=None):
        pass

    @abstractmethod
    def format_output(self):
        pass


# ******
# Class AccountingReport
# Implemented by Harry Lyster anak Jeoffery (110124)
# Inheritance: BaseReport <|-- AccountingReport
# Association: AccountingReport --> AttendanceRecord (via overtime_map)
# ******
class AccountingReport(BaseReport):
    def __init__(self, report_id, title="Accounting Report", generated_by="HR-001",
                 generated_at=None, notes="", pay_period="2026-11"):
        super().__init__(report_id, title, generated_by, generated_at, notes)
        self.__pay_period = str(pay_period)
        self.__gross_payroll = 0.0
        self.__cost_by_role = {}
        self.__cost_by_shift = {}
        self.__salary_lines = []

    @property
    def pay_period(self):
        return self.__pay_period

    @property
    def gross_payroll(self):
        return self.__gross_payroll

    @property
    def cost_by_role(self):
        return dict(self.__cost_by_role)

    @property
    def cost_by_shift(self):
        return dict(self.__cost_by_shift)

    @property
    def salary_lines(self):
        return list(self.__salary_lines)

    # Overridden Method #1
    def generate(self, employees, overtime_map=None):
        overtime_map = overtime_map or {}
        self.__salary_lines = []
        self.__cost_by_role = {}
        self.__cost_by_shift = {}
        self.__gross_payroll = 0.0
        for emp in employees:
            if getattr(emp, "status", "Active") == "Terminated":
                continue
            ot = float(overtime_map.get(emp.emp_id, 0.0))
            self.add_salary_line(emp, ot)
        self.calculate_totals()
        return self

    def add_salary_line(self, emp, ot_hours):
        pay = emp.calculate_monthly_pay(ot_hours)
        line = {
            "emp_id": emp.emp_id,
            "name": emp.get_full_name(),
            "role": emp.role,
            "shift": emp.default_shift,
            "base_salary": emp.salary,
            "overtime_hours": round(float(ot_hours), 2),
            "gross_pay": pay,
        }
        self.__salary_lines.append(line)
        return line

    def calculate_totals(self):
        self.__gross_payroll = round(sum(line["gross_pay"] for line in self.__salary_lines), 2)
        self.__cost_by_role = {}
        self.__cost_by_shift = {}
        for line in self.__salary_lines:
            self.__cost_by_role[line["role"]] = round(self.__cost_by_role.get(line["role"], 0.0) + line["gross_pay"], 2)
            self.__cost_by_shift[line["shift"]] = round(self.__cost_by_shift.get(line["shift"], 0.0) + line["gross_pay"], 2)
        return self.__gross_payroll

    # Overridden Method #2
    def format_output(self):
        lines = [
            f"Accounting Report - {self.__pay_period}",
            f"Report ID: {self.report_id} | Generated: {self.generated_at} by {self.generated_by}",
            "-" * 60,
            f"{'ID':<10}{'Name':<22}{'Role':<12}{'Shift':<11}{'Gross (RM)':>10}",
        ]
        for line in self.__salary_lines:
            lines.append(f"{line['emp_id']:<10}{line['name']:<22}{line['role']:<12}{line['shift']:<11}{line['gross_pay']:>10.2f}")
        lines.append("-" * 60)
        lines.append(f"Gross Payroll: RM{self.__gross_payroll:.2f}")
        lines.append("Cost by Role: " + ", ".join(f"{k}=RM{v:.2f}" for k, v in self.__cost_by_role.items()))
        lines.append("Cost by Shift: " + ", ".join(f"{k}=RM{v:.2f}" for k, v in self.__cost_by_shift.items()))
        return "\n".join(lines)

    # Overridden Method #3
    def to_dict(self):
        data = super().to_dict()
        data.update({
            "pay_period": self.__pay_period,
            "gross_payroll": self.__gross_payroll,
            "cost_by_role": dict(self.__cost_by_role),
            "cost_by_shift": dict(self.__cost_by_shift),
            "salary_lines": list(self.__salary_lines),
        })
        return data

    @classmethod
    def from_dict(cls, data):
        report = cls(data["report_id"], data.get("title", "Accounting Report"),
                     data.get("generated_by", "HR-001"), data.get("generated_at"),
                     data.get("notes", ""), data.get("pay_period", "2026-11"))
        report._set_state(data.get("gross_payroll", 0.0), data.get("cost_by_role", {}),
                          data.get("cost_by_shift", {}), data.get("salary_lines", []))
        return report

    def _set_state(self, gross, by_role, by_shift, lines):
        self.__gross_payroll = float(gross)
        self.__cost_by_role = dict(by_role)
        self.__cost_by_shift = dict(by_shift)
        self.__salary_lines = list(lines)


# ******
# Class StaffingReport
# Implemented by Harry Lyster anak Jeoffery (110124)
# Inheritance: BaseReport <|-- StaffingReport
# Association: BaseReport --> Employee
# ******
class StaffingReport(BaseReport):
    def __init__(self, report_id, title="Staffing Report", generated_by="HR-001",
                 generated_at=None, notes="", scope="Current"):
        super().__init__(report_id, title, generated_by, generated_at, notes)
        self.__scope = str(scope)
        self.__total_headcount = 0
        self.__headcount_by_role = {}
        self.__headcount_by_shift = {}
        self.__role_shift_matrix = {}

    @property
    def scope(self):
        return self.__scope

    @property
    def total_headcount(self):
        return self.__total_headcount

    @property
    def headcount_by_role(self):
        return dict(self.__headcount_by_role)

    @property
    def headcount_by_shift(self):
        return dict(self.__headcount_by_shift)

    @property
    def role_shift_matrix(self):
        return {role: dict(shifts) for role, shifts in self.__role_shift_matrix.items()}

    # Overridden Method #1
    def generate(self, employees, overtime_map=None):
        self.__headcount_by_role = {}
        self.__headcount_by_shift = {}
        self.__role_shift_matrix = {}
        self.__total_headcount = 0
        for emp in employees:
            if getattr(emp, "status", "Active") != "Active":
                continue  # strictly exclude Terminated (and any non-active) staff
            self.__total_headcount += 1
            self.__headcount_by_role[emp.role] = self.__headcount_by_role.get(emp.role, 0) + 1
            self.__headcount_by_shift[emp.default_shift] = self.__headcount_by_shift.get(emp.default_shift, 0) + 1
            self.tally_role_shift(emp.role, emp.default_shift)
        return self

    def tally_role_shift(self, role, shift):
        matrix = self.__role_shift_matrix.setdefault(role, {})
        matrix[shift] = matrix.get(shift, 0) + 1
        return matrix[shift]

    def build_matrix(self):
        return self.role_shift_matrix

    # Overridden Method #2
    def format_output(self):
        lines = [
            f"Staffing Report - {self.__scope}",
            f"Report ID: {self.report_id} | Generated: {self.generated_at} by {self.generated_by}",
            "-" * 60,
            f"Total Headcount (Active): {self.__total_headcount}",
            "Headcount by Role: " + ", ".join(f"{k}={v}" for k, v in self.__headcount_by_role.items()),
            "Headcount by Shift: " + ", ".join(f"{k}={v}" for k, v in self.__headcount_by_shift.items()),
            "Role x Shift Matrix:",
        ]
        for role, shifts in self.__role_shift_matrix.items():
            detail = ", ".join(f"{s}={c}" for s, c in shifts.items())
            lines.append(f"  {role}: {detail}")
        return "\n".join(lines)

    # Overridden Method #3
    def to_dict(self):
        data = super().to_dict()
        data.update({
            "scope": self.__scope,
            "total_headcount": self.__total_headcount,
            "headcount_by_role": dict(self.__headcount_by_role),
            "headcount_by_shift": dict(self.__headcount_by_shift),
            "role_shift_matrix": {r: dict(s) for r, s in self.__role_shift_matrix.items()},
        })
        return data

    @classmethod
    def from_dict(cls, data):
        report = cls(data["report_id"], data.get("title", "Staffing Report"),
                     data.get("generated_by", "HR-001"), data.get("generated_at"),
                     data.get("notes", ""), data.get("scope", "Current"))
        report._set_state(data.get("total_headcount", 0), data.get("headcount_by_role", {}),
                          data.get("headcount_by_shift", {}), data.get("role_shift_matrix", {}))
        return report

    def _set_state(self, headcount, by_role, by_shift, matrix):
        self.__total_headcount = int(headcount)
        self.__headcount_by_role = dict(by_role)
        self.__headcount_by_shift = dict(by_shift)
        self.__role_shift_matrix = {r: dict(s) for r, s in matrix.items()}
