import json
import os
import glob
from typing import List
from typing import overload

from models.report_models import (
    BaseReport,
    AccountingReport,
    StaffingReport,
    AuthService,
)

# SHARED INTEGRATION CONTRACT (Module 3):
#   ReportController(employee_controller, schedule_controller, auth_service)
#   AuthService.validate_mfa_code(user_id, code) -> bool


# ******
# Class ReportController
# Implemented by Harry Lyster anak Jeoffery (110124)
# Association: ReportController --> AuthService
# ******
class ReportController:
    def __init__(self, employee_controller, schedule_controller, auth_service,
                 data_file="data/reports.json", export_dir="exports"):
        self.employee_controller = employee_controller
        self.schedule_controller = schedule_controller
        self.auth_service = auth_service
        self.data_file = data_file
        self.export_dir = export_dir
        self.__reports = []
        self._load()
        if not self.__reports and not os.path.exists(self.data_file):
            self.seed_default_data()

    # --- persistence -------------------------------------------------------
    def _load(self):
        if not os.path.exists(self.data_file):
            return
        try:
            with open(self.data_file, "r", encoding="utf-8") as fh:
                raw = json.load(fh)
        except (json.JSONDecodeError, OSError):
            return
        self.__reports = [self._from_dict(item) for item in raw]

    def _save(self):
        directory = os.path.dirname(self.data_file)
        if directory:
            os.makedirs(directory, exist_ok=True)
        tmp_path = self.data_file + ".tmp"
        with open(tmp_path, "w", encoding="utf-8") as fh:
            json.dump([r.to_dict() for r in self.__reports], fh, indent=2)
        os.replace(tmp_path, self.data_file)

    @staticmethod
    def _from_dict(item):
        if item.get("report_type") == "AccountingReport":
            return AccountingReport.from_dict(item)
        return StaffingReport.from_dict(item)

    def reset_data(self, seeded=True):
        self.__reports = []
        if seeded:
            self.seed_default_data()
        else:
            self._save()

    def seed_default_data(self):
        employees = self.employee_controller.get_active_employees()
        overtime = self.schedule_controller.get_overtime_by_employee()
        acc = AccountingReport("REP-1001", "Accounting Report 2026-11", "HR-001",
                               notes="Seeded accounting report", pay_period="2026-11")
        acc.generate(employees, overtime)
        staff = StaffingReport("REP-1002", "Staffing Report Current", "HR-001",
                               notes="Seeded staffing report", scope="Current")
        staff.generate(employees)
        archived = AccountingReport("REP-1003", "Accounting Report 2026-10 (Archived)", "HR-001",
                                    notes="Archived period", pay_period="2026-10")
        archived.generate(employees, {})
        self.__reports = [acc, staff, archived]
        self._save()

    def _next_report_id(self):
        highest = 1000
        for report in self.__reports:
            try:
                num = int(str(report.report_id).split("-")[-1])
                highest = max(highest, num)
            except (ValueError, IndexError):
                continue
        return f"REP-{highest + 1}"

    # --- access control helpers -------------------------------------------
    def _require_hr_or_manager(self, actor_role):
        role = str(actor_role or "").strip().lower()
        if role not in ("hr", "manager", "admin"):
            raise PermissionError("Only HR/Manager roles may generate or view accounting reports")

    # --- Overloaded Method #1: generate_report -----------------------------
    @overload
    def generate_report(self, actor_id: str, actor_role: str) -> StaffingReport: ...
    @overload
    def generate_report(self, actor_id: str, actor_role: str, *, pay_period: str,
                        mfa_code: str) -> AccountingReport: ...
    def generate_report(self, actor_id, actor_role, pay_period=None, mfa_code=None):
        if pay_period is None:
            # Staffing report - no MFA required, all authenticated staff may view
            report = StaffingReport(self._next_report_id(), "Staffing Report",
                                    generated_by=actor_id, scope="Current")
            report.generate(self.employee_controller.get_active_employees())
            self.__reports.append(report)
            self._save()
            return report

        # Accounting report - MFA required
        self._require_hr_or_manager(actor_role)
        user_id = str(actor_id).strip().upper()
        if self.auth_service.is_locked(user_id):
            raise PermissionError(f"User {user_id} is locked after too many failed MFA attempts")
        if not self.auth_service.validate_mfa_code(user_id, mfa_code):
            raise PermissionError("MFA verification failed")
        overtime = self.schedule_controller.get_overtime_by_employee()
        report = AccountingReport(self._next_report_id(), f"Accounting Report {pay_period}",
                                  generated_by=user_id, pay_period=pay_period)
        report.generate(self.employee_controller.get_active_employees(), overtime)
        self.__reports.append(report)
        self._save()
        return report

    # --- Overloaded Method #2: export_report --------------------------------
    @overload
    def export_report(self, report_id: str, file_format: str) -> str: ...
    @overload
    def export_report(self, report_id: str, file_format: str, custom_path: str) -> str: ...
    def export_report(self, report_id, file_format, custom_path=None):
        report = self.get_report_by_id(report_id)
        if report is None:
            raise KeyError(f"Report {report_id} not found")
        fmt = str(file_format).upper()
        if fmt not in ("CSV", "PDF"):
            raise ValueError("file_format must be 'CSV' or 'PDF'")
        if custom_path:
            path = custom_path
        else:
            os.makedirs(self.export_dir, exist_ok=True)
            path = os.path.join(self.export_dir, f"{report.report_id}.{fmt.lower()}")
        report.export_as(fmt, path)
        self._save()
        return path

    # --- Overloaded Method #3: filter_staffing -------------------------------
    @overload
    def filter_staffing(self, role: str) -> int: ...
    @overload
    def filter_staffing(self, role: str, shift_type: str) -> int: ...
    def filter_staffing(self, role, shift_type=None):
        employees = [e for e in self.employee_controller.get_active_employees()
                     if e.role == role]
        if shift_type is not None:
            employees = [e for e in employees if e.default_shift == shift_type]
        return len(employees)

    # --- CRUD ----------------------------------------------------------------
    def list_reports(self):
        return list(self.__reports)

    def get_report_by_id(self, report_id):
        target = str(report_id).strip().upper()
        for report in self.__reports:
            if report.report_id.upper() == target:
                return report
        return None

    def modify_report_notes(self, report_id, new_notes):
        report = self.get_report_by_id(report_id)
        if report is None:
            raise KeyError(f"Report {report_id} not found")
        report.update_notes(new_notes)
        self._save()
        return report

    def delete_report(self, report_id):
        target = str(report_id).strip().upper()
        before = len(self.__reports)
        self.__reports = [r for r in self.__reports if r.report_id.upper() != target]
        if len(self.__reports) == before:
            raise KeyError(f"Report {report_id} not found")
        self._save()
        return True

    # --- MFA helpers exposed to the view ------------------------------------
    def verify_mfa(self, user_id, code):
        return self.auth_service.validate_mfa_code(user_id, code)

    def is_locked(self, user_id):
        return self.auth_service.is_locked(user_id)

    def reset_mfa(self, user_id):
        return self.auth_service.reset_attempts(user_id)
