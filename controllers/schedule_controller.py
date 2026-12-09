import json
import os
from datetime import datetime, timedelta
from typing import List, Tuple
from typing import overload

from models.schedule_models import (
    WorkRecord,
    ShiftAssignment,
    AttendanceRecord,
    LeaveRequest,
    ShiftRoster,
    SHIFT_START_TIMES,
)

# SHARED INTEGRATION CONTRACT (Module 2 -> Module 3):
#   get_attendance_records() -> List[AttendanceRecord]
#   get_overtime_by_employee() -> Dict[str, float]

DEFAULT_ANNUAL_LEAVE = 14


# ******
# Class ScheduleController
# Implemented by Hafiz Aqimi bin Juhaili (110090)
# Association: ScheduleController --> EmployeeController (injected)
# ******
class ScheduleController:
    def __init__(self, employee_controller, data_file="data/schedules.json"):
        self.employee_controller = employee_controller
        self.data_file = data_file
        self.roster = ShiftRoster("ROSTER-MAIN")
        self.__assignments = []
        self.__attendance = []
        self.__leave_requests = []
        self.__leave_balances = {}
        self._load()
        if not self._has_any_records() and not os.path.exists(self.data_file):
            self.seed_default_data()

    # --- persistence -------------------------------------------------------
    def _has_any_records(self):
        return bool(self.__assignments or self.__attendance or self.__leave_requests)

    def _load(self):
        if not os.path.exists(self.data_file):
            return
        try:
            with open(self.data_file, "r", encoding="utf-8") as fh:
                raw = json.load(fh)
        except (json.JSONDecodeError, OSError):
            return
        self.roster = ShiftRoster(raw.get("roster_id", "ROSTER-MAIN"),
                                  raw.get("min_roles_required"))
        for emp_id, days in raw.get("unavailable_dates", {}).items():
            if days:
                self.roster.mark_unavailable(emp_id, min(days), max(days))
        self.__assignments = [ShiftAssignment.from_dict(d) for d in raw.get("assignments", [])]
        for a in self.__assignments:
            self.roster.add_assignment(a)
        self.__attendance = [AttendanceRecord.from_dict(d) for d in raw.get("attendance", [])]
        self.__leave_requests = [LeaveRequest.from_dict(d) for d in raw.get("leave_requests", [])]
        self.__leave_balances = {k: int(v) for k, v in raw.get("leave_balances", {}).items()}

    def _save(self):
        directory = os.path.dirname(self.data_file)
        if directory:
            os.makedirs(directory, exist_ok=True)
        payload = {
            "roster_id": self.roster.roster_id,
            "min_roles_required": self.roster.min_roles_required,
            "unavailable_dates": self.roster.unavailable_dates,
            "assignments": [a.to_dict() for a in self.__assignments],
            "attendance": [a.to_dict() for a in self.__attendance],
            "leave_requests": [r.to_dict() for r in self.__leave_requests],
            "leave_balances": self.__leave_balances,
        }
        tmp_path = self.data_file + ".tmp"
        with open(tmp_path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2)
        os.replace(tmp_path, self.data_file)

    def reset_data(self, seeded=True):
        self.roster = ShiftRoster("ROSTER-MAIN")
        self.__assignments = []
        self.__attendance = []
        self.__leave_requests = []
        self.__leave_balances = {}
        if seeded:
            self.seed_default_data()
        else:
            self._save()

    # --- seeding -----------------------------------------------------------
    def seed_default_data(self):
        self.__assignments = [
            ShiftAssignment("SHF-1001", "EMP-10002", "2026-12-10", "Scheduled",
                            shift_type="Morning", assigned_by="HR-001"),
            ShiftAssignment("SHF-1002", "EMP-10003", "2026-12-10", "Scheduled",
                            shift_type="Afternoon", assigned_by="HR-001"),
        ]
        for a in self.__assignments:
            self.roster.add_assignment(a)
        self.__attendance = [
            AttendanceRecord("ATT-1001", "EMP-10002", "2026-12-09", "Completed",
                             shift_type="Morning", clock_in_time="08:00",
                             clock_out_time="18:00", is_late=False, overtime_hours=2.0),
        ]
        self.__leave_requests = [
            LeaveRequest("LVE-1001", "EMP-10004", "2026-12-15", "Pending",
                         leave_type="Annual", end_date="2026-12-16", days_requested=2),
        ]
        self._save()

    # --- helpers -----------------------------------------------------------
    def _next_id(self, prefix, items):
        highest = 1000
        for item in items:
            try:
                num = int(str(item.record_id).split("-")[-1])
                highest = max(highest, num)
            except (ValueError, IndexError):
                continue
        return f"{prefix}-{highest + 1}"

    def _get_active_employee(self, emp_id):
        emp = self.employee_controller.get_employee_by_id(emp_id)
        if emp is None:
            raise KeyError(f"Employee {emp_id} not found")
        return emp

    def _ensure_active(self, emp):
        if emp.status != "Active":
            raise ValueError(f"Employee {emp.emp_id} is not Active (status: {emp.status})")

    def get_leave_balance(self, emp_id):
        key = str(emp_id).upper()
        if key not in self.__leave_balances:
            self.__leave_balances[key] = DEFAULT_ANNUAL_LEAVE
        return self.__leave_balances[key]

    def _date_range(self, start, end):
        start_d = datetime.strptime(start, "%Y-%m-%d").date()
        end_d = datetime.strptime(end, "%Y-%m-%d").date()
        if end_d < start_d:
            raise ValueError("end date cannot be before start date")
        current = start_d
        while current <= end_d:
            yield current.isoformat()
            current += timedelta(days=1)

    # --- Overloaded Method #1: assign_shift -------------------------------
    @overload
    def assign_shift(self, emp_id: str, date_str: str, shift_type: str, manager_id: str = "HR-001") -> ShiftAssignment: ...
    @overload
    def assign_shift(self, emp_id: str, start_date: str, end_date: str, shift_type: str,
                     manager_id: str = "HR-001") -> Tuple[List[ShiftAssignment], List[str]]: ...
    def assign_shift(self, emp_id, *args):
        # Signature A: (emp_id, date_str, shift_type, manager_id="HR-001")
        # Signature B: (emp_id, start_date, end_date, shift_type, manager_id="HR-001")
        if len(args) == 4:
            start_date, end_date, shift_type, manager_id = args
            assignments, warnings = [], []
            for day in self._date_range(start_date, end_date):
                try:
                    assignments.append(self._assign_single(emp_id, day, shift_type, manager_id))
                except ValueError as exc:
                    warnings.append(f"{day}: {exc}")
            warnings.extend(self._coverage_warnings_for(assignments))
            self._save()
            return assignments, warnings
        if len(args) == 3:
            first, second, third = args
            if second in ("Morning", "Afternoon"):
                # (date_str, shift_type, manager_id)
                assignment = self._assign_single(emp_id, first, second, third)
                self._save()
                return assignment
            # (start_date, end_date, shift_type)
            start_date, end_date, shift_type = first, second, third
            assignments, warnings = [], []
            for day in self._date_range(start_date, end_date):
                try:
                    assignments.append(self._assign_single(emp_id, day, shift_type, "HR-001"))
                except ValueError as exc:
                    warnings.append(f"{day}: {exc}")
            warnings.extend(self._coverage_warnings_for(assignments))
            self._save()
            return assignments, warnings
        if len(args) == 2:
            date_str, shift_type = args
            assignment = self._assign_single(emp_id, date_str, shift_type, "HR-001")
            self._save()
            return assignment
        raise TypeError("assign_shift expects (emp_id, date, shift_type[, manager_id]) or (emp_id, start, end, shift_type[, manager_id])")

    def _assign_single(self, emp_id, date_str, shift_type, manager_id):
        emp = self._get_active_employee(emp_id)
        self._ensure_active(emp)
        if shift_type not in ("Morning", "Afternoon"):
            raise ValueError("shift_type must be 'Morning' or 'Afternoon'")
        datetime.strptime(date_str, "%Y-%m-%d")
        # Single Shift Rule (FR-SFT-002)
        if self.roster.is_unavailable(emp_id, date_str):
            raise ValueError(f"Employee {emp_id} is Unavailable on {date_str}")
        if self.roster.has_assignment(emp_id, date_str):
            raise ValueError(f"Single Shift Rule violation: {emp_id} already has a shift on {date_str}")
        record_id = self._next_id("SHF", self.__assignments)
        assignment = ShiftAssignment(record_id, emp_id, date_str, "Scheduled",
                                     shift_type=shift_type, assigned_by=manager_id)
        self.__assignments.append(assignment)
        self.roster.add_assignment(assignment)
        return assignment

    def _coverage_warnings_for(self, assignments):
        warnings = []
        employees = self.employee_controller.get_all_employees()
        seen = set()
        for a in assignments:
            key = (a.record_date, a.shift_type)
            if key in seen:
                continue
            seen.add(key)
            warnings.extend(self.roster.check_role_coverage(a.record_date, a.shift_type, employees))
        return warnings

    def check_role_coverage(self, date_str, shift_type):
        employees = self.employee_controller.get_all_employees()
        return self.roster.check_role_coverage(date_str, shift_type, employees)

    def assign_shift_range(self, emp_id, start_date, end_date, shift_type, manager_id="HR-001"):
        return self.assign_shift(emp_id, start_date, end_date, shift_type, manager_id)

    # --- Overloaded Method #2: view_roster --------------------------------
    @overload
    def view_roster(self) -> List[ShiftAssignment]: ...
    @overload
    def view_roster(self, date_str: str) -> List[ShiftAssignment]: ...
    @overload
    def view_roster(self, date_str: str, shift_type: str) -> List[ShiftAssignment]: ...
    def view_roster(self, date_str=None, shift_type=None):
        results = list(self.__assignments)
        if date_str:
            results = [a for a in results if a.record_date == date_str]
        if shift_type:
            results = [a for a in results if a.shift_type == shift_type]
        return results

    # --- Shift CRUD ---------------------------------------------------------
    def modify_shift(self, record_id, new_shift):
        assignment = self._find_assignment(record_id)
        if assignment is None:
            raise KeyError(f"Shift assignment {record_id} not found")
        assignment.swap_shift(new_shift)
        self._save()
        return assignment

    def delete_shift(self, record_id):
        assignment = self._find_assignment(record_id)
        if assignment is None:
            raise KeyError(f"Shift assignment {record_id} not found")
        self.__assignments = [a for a in self.__assignments if a.record_id != record_id]
        self.roster.remove_assignment(record_id)
        self._save()
        return True

    def _find_assignment(self, record_id):
        for a in self.__assignments:
            if a.record_id == record_id:
                return a
        return None

    # --- Clock in / out -----------------------------------------------------
    def clock_in(self, emp_id, date_str, clock_in_time, shift_type=None):
        emp = self._get_active_employee(emp_id)
        self._ensure_active(emp)
        datetime.strptime(date_str, "%Y-%m-%d")
        datetime.strptime(clock_in_time, "%H:%M")

        assignment = next((a for a in self.__assignments
                           if a.matches_employee(emp_id) and a.record_date == date_str), None)
        if assignment is None:
            raise ValueError(f"No shift assigned to {emp_id} on {date_str}")
        shift = shift_type or assignment.shift_type

        existing = next((r for r in self.__attendance
                         if r.matches_employee(emp_id) and r.record_date == date_str), None)
        if existing is not None:
            raise ValueError(f"Duplicate clock-in for {emp_id} on {date_str}")

        record_id = self._next_id("ATT", self.__attendance)
        record = AttendanceRecord(record_id, emp_id, date_str, "Completed",
                                  shift_type=shift, clock_in_time=clock_in_time)
        record.flag_late()
        self.__attendance.append(record)
        self._save()
        return record

    def clock_out(self, emp_id, date_str, clock_out_time):
        datetime.strptime(clock_out_time, "%H:%M")
        record = next((r for r in self.__attendance
                       if r.matches_employee(emp_id) and r.record_date == date_str), None)
        if record is None:
            raise ValueError(f"No clock-in found for {emp_id} on {date_str}")
        if record.clock_out_time is not None:
            raise ValueError(f"Already clocked out for {emp_id} on {date_str}")
        record.record_clock_out(clock_out_time)
        self._save()
        return record

    # --- Leave workflow ------------------------------------------------------
    def submit_leave(self, emp_id, leave_type, start_date, end_date, days_requested=None):
        emp = self._get_active_employee(emp_id)
        self._ensure_active(emp)
        days = days_requested or (datetime.strptime(end_date, "%Y-%m-%d")
                                  - datetime.strptime(start_date, "%Y-%m-%d")).days + 1
        if leave_type == "Annual":
            balance = self.get_leave_balance(emp_id)
            if days > balance:
                raise ValueError(f"Insufficient Annual Leave balance: requested {days}, available {balance}")
        record_id = self._next_id("LVE", self.__leave_requests)
        request = LeaveRequest(record_id, emp_id, start_date, "Pending",
                               leave_type=leave_type, end_date=end_date, days_requested=days)
        if not request.validate():
            raise ValueError("Invalid leave request (check dates and leave type)")
        self.__leave_requests.append(request)
        self._save()
        return request

    # --- Overloaded Method #3: process_leave -------------------------------
    @overload
    def process_leave(self, request_id: str, manager_id: str) -> LeaveRequest: ...
    @overload
    def process_leave(self, request_id: str, manager_id: str, *, reason: str) -> LeaveRequest: ...
    @overload
    def process_leave(self, request_id: str, manager_id: str, *, new_start: str, new_end: str) -> LeaveRequest: ...
    def process_leave(self, request_id, manager_id, reason=None, new_start=None, new_end=None):
        request = self._find_leave(request_id)
        if request is None:
            raise KeyError(f"Leave request {request_id} not found")
        if request.status != "Pending":
            raise ValueError(f"Leave request {request_id} is already {request.status}")

        if new_start is not None and new_end is not None:
            request.modify_dates(new_start, new_end)
            return self._approve_leave(request, manager_id)
        if reason is not None:
            request.reject(manager_id, reason)
            self._save()
            return request
        return self._approve_leave(request, manager_id)

    def _approve_leave(self, request, manager_id):
        if request.leave_type == "Annual":
            key = str(request.emp_id).upper()
            balance = self.get_leave_balance(key)
            if request.days_requested > balance:
                raise ValueError(f"Insufficient Annual Leave balance: {balance} day(s) left")
            self.__leave_balances[key] = balance - request.days_requested
        request.approve(manager_id)
        self.roster.mark_unavailable(request.emp_id, request.record_date, request.end_date)
        self._save()
        return request

    def _find_leave(self, request_id):
        for r in self.__leave_requests:
            if r.record_id == request_id:
                return r
        return None

    def get_leave_requests(self, status=None):
        if status:
            return [r for r in self.__leave_requests if r.status == status]
        return list(self.__leave_requests)

    # --- Shared read contracts ----------------------------------------------
    def get_attendance_records(self):
        return list(self.__attendance)

    def get_overtime_by_employee(self):
        totals = {}
        for record in self.__attendance:
            totals[record.emp_id] = round(totals.get(record.emp_id, 0.0) + record.overtime_hours, 2)
        return totals

    def get_assignments(self):
        return list(self.__assignments)

    def get_all_records(self):
        return {
            "assignments": [a.to_dict() for a in self.__assignments],
            "attendance": [a.to_dict() for a in self.__attendance],
            "leave_requests": [r.to_dict() for r in self.__leave_requests],
        }
