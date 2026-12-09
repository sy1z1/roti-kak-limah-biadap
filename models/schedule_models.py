from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from typing import Dict, List, Optional

# UML RELATIONSHIPS (Module 2):
#   Inheritance:  WorkRecord <|-- ShiftAssignment / AttendanceRecord / LeaveRequest
#   Aggregation:  ShiftRoster o-- ShiftAssignment   (roster holds assignments, does not own their lifecycle)
#   Association:  ShiftRoster --> Employee          (coverage checks reference Employee objects)

VALID_SHIFT_TYPES = ("Morning", "Afternoon")
VALID_LEAVE_TYPES = ("Annual", "Sick", "Unpaid")
VALID_RECORD_STATUSES = ("Scheduled", "Completed", "Pending", "Approved", "Rejected", "Cancelled")
SHIFT_START_TIMES = {"Morning": "08:00", "Afternoon": "14:00"}
STANDARD_SHIFT_HOURS = 8.0


def _parse_date(value, field: str = "date"):
    try:
        return datetime.strptime(str(value), "%Y-%m-%d").date()
    except ValueError:
        raise ValueError(f"{field} must be in YYYY-MM-DD format")


# ******
# Class WorkRecord
# Implemented by Hafiz Aqimi bin Juhaili (110090)
# ******
class WorkRecord(ABC):
    def __init__(self, record_id: str, emp_id: str, record_date: str,
                 status: str = "Scheduled", created_at: Optional[str] = None):
        self.__record_id = str(record_id).strip()
        if not self.__record_id:
            raise ValueError("record_id cannot be empty")
        self.__emp_id = str(emp_id).strip().upper()
        if not self.__emp_id:
            raise ValueError("emp_id cannot be empty")
        self.__record_date = _parse_date(record_date, "record_date").isoformat()
        self.__status = self._validate_status(status)
        self.__created_at = created_at or datetime.now().isoformat(timespec="seconds")

    @staticmethod
    def _validate_status(value: str) -> str:
        if value not in VALID_RECORD_STATUSES:
            raise ValueError(f"status must be one of {VALID_RECORD_STATUSES}")
        return value

    @property
    def record_id(self) -> str:
        return self.__record_id

    @property
    def emp_id(self) -> str:
        return self.__emp_id

    @property
    def record_date(self) -> str:
        return self.__record_date

    @property
    def status(self) -> str:
        return self.__status

    @property
    def created_at(self) -> str:
        return self.__created_at

    def get_record_id(self) -> str:
        return self.__record_id

    def update_status(self, new_status: str) -> str:
        self.__status = self._validate_status(new_status)
        return self.__status

    def matches_employee(self, emp_id: object) -> bool:
        return self.__emp_id == str(emp_id).strip().upper()

    def to_dict(self) -> Dict[str, object]:
        return {
            "record_id": self.__record_id,
            "emp_id": self.__emp_id,
            "record_date": self.__record_date,
            "status": self.__status,
            "created_at": self.__created_at,
            "record_type": self.__class__.__name__,
        }

    @abstractmethod
    def validate(self) -> bool:
        raise NotImplementedError

    @abstractmethod
    def get_summary(self) -> str:
        raise NotImplementedError


# ******
# Class ShiftAssignment
# Implemented by Hafiz Aqimi bin Juhaili (110090)
# Inheritance: WorkRecord <|-- ShiftAssignment
# ******
class ShiftAssignment(WorkRecord):
    def __init__(self, record_id: str, emp_id: str, record_date: str,
                 status: str = "Scheduled", created_at: Optional[str] = None,
                 shift_type: str = "Morning", assigned_by: str = "HR-001",
                 is_swap: bool = False, availability: str = "Scheduled"):
        if shift_type not in VALID_SHIFT_TYPES:
            raise ValueError(f"shift_type must be one of {VALID_SHIFT_TYPES}")
        super().__init__(record_id, emp_id, record_date, status, created_at)
        self.__shift_type = shift_type
        self.__assigned_by = str(assigned_by).strip() or "HR-001"
        self.__is_swap = bool(is_swap)
        self.__availability = self._validate_availability(availability)

    @staticmethod
    def _validate_availability(value: str) -> str:
        if value not in ("Scheduled", "Unavailable"):
            raise ValueError("availability must be 'Scheduled' or 'Unavailable'")
        return value

    @property
    def shift_type(self) -> str:
        return self.__shift_type

    @property
    def assigned_by(self) -> str:
        return self.__assigned_by

    @property
    def is_swap(self) -> bool:
        return self.__is_swap

    @property
    def availability(self) -> str:
        return self.__availability

    # Overridden Method #1
    def validate(self) -> bool:
        if self.shift_type not in VALID_SHIFT_TYPES:
            return False
        if self.availability not in ("Scheduled", "Unavailable"):
            return False
        try:
            _parse_date(self.record_date)
        except ValueError:
            return False
        return True

    # Overridden Method #2
    def get_summary(self) -> str:
        swap = " (SWAP)" if self.__is_swap else ""
        return (f"{self.record_id} | {self.emp_id} | {self.record_date} | "
                f"{self.__shift_type}{swap} | {self.availability} | by {self.__assigned_by}")

    def swap_shift(self, new_shift: str) -> "ShiftAssignment":
        if new_shift not in VALID_SHIFT_TYPES:
            raise ValueError(f"shift_type must be one of {VALID_SHIFT_TYPES}")
        if new_shift == self.__shift_type:
            raise ValueError("new shift is the same as the current shift")
        self.__shift_type = new_shift
        self.__is_swap = True
        return self

    def mark_unavailable(self) -> "ShiftAssignment":
        self.__availability = "Unavailable"
        return self

    # Overridden Method #3
    def to_dict(self) -> Dict[str, object]:
        data = super().to_dict()
        data.update({
            "shift_type": self.__shift_type,
            "assigned_by": self.__assigned_by,
            "is_swap": self.__is_swap,
            "availability": self.__availability,
        })
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "ShiftAssignment":
        return cls(
            record_id=str(data["record_id"]),
            emp_id=str(data["emp_id"]),
            record_date=str(data["record_date"]),
            status=str(data.get("status", "Scheduled")),
            created_at=data.get("created_at"),  # type: ignore[arg-type]
            shift_type=str(data.get("shift_type", "Morning")),
            assigned_by=str(data.get("assigned_by", "HR-001")),
            is_swap=bool(data.get("is_swap", False)),
            availability=str(data.get("availability", "Scheduled")),
        )


# ******
# Class AttendanceRecord
# Implemented by Hafiz Aqimi bin Juhaili (110090)
# Inheritance: WorkRecord <|-- AttendanceRecord
# ******
class AttendanceRecord(WorkRecord):
    SHIFT_START_TIMES = dict(SHIFT_START_TIMES)
    STANDARD_HOURS = STANDARD_SHIFT_HOURS

    def __init__(self, record_id: str, emp_id: str, record_date: str,
                 status: str = "Completed", created_at: Optional[str] = None,
                 shift_type: str = "Morning", clock_in_time: Optional[str] = None,
                 clock_out_time: Optional[str] = None,
                 is_late: bool = False, overtime_hours: float = 0.0):
        if shift_type not in VALID_SHIFT_TYPES:
            raise ValueError(f"shift_type must be one of {VALID_SHIFT_TYPES}")
        super().__init__(record_id, emp_id, record_date, status, created_at)
        self.__shift_type = shift_type
        self.__clock_in_time = self._validate_time(clock_in_time, "clock_in_time") if clock_in_time else None
        self.__clock_out_time = self._validate_time(clock_out_time, "clock_out_time") if clock_out_time else None
        self.__is_late = bool(is_late)
        self.__overtime_hours = max(0.0, float(overtime_hours or 0.0))

    @staticmethod
    def _validate_time(value: object, field: str) -> str:
        try:
            datetime.strptime(str(value), "%H:%M")
        except ValueError:
            raise ValueError(f"{field} must be in HH:MM format")
        return str(value)

    @property
    def shift_type(self) -> str:
        return self.__shift_type

    @property
    def clock_in_time(self) -> Optional[str]:
        return self.__clock_in_time

    @property
    def clock_out_time(self) -> Optional[str]:
        return self.__clock_out_time

    @property
    def is_late(self) -> bool:
        return self.__is_late

    @property
    def overtime_hours(self) -> float:
        return self.__overtime_hours

    @staticmethod
    def _minutes(hhmm: str) -> int:
        hh, mm = str(hhmm).split(":")
        return int(hh) * 60 + int(mm)

    # Overridden Method #1
    def validate(self) -> bool:
        if self.__shift_type not in VALID_SHIFT_TYPES:
            return False
        if self.__clock_in_time is None:
            return False
        try:
            _parse_date(self.record_date)
            self._validate_time(self.__clock_in_time, "clock_in_time")
            if self.__clock_out_time:
                self._validate_time(self.__clock_out_time, "clock_out_time")
        except ValueError:
            return False
        return True

    # Overridden Method #2
    def get_summary(self) -> str:
        out = self.__clock_out_time or "--:--"
        late = " LATE" if self.__is_late else ""
        return (f"{self.record_id} | {self.emp_id} | {self.record_date} | {self.__shift_type} | "
                f"in {self.__clock_in_time} out {out}{late} | OT {self.__overtime_hours:.2f}h")

    def flag_late(self) -> bool:
        if self.__clock_in_time is None:
            self.__is_late = False
            return self.__is_late
        start = self.SHIFT_START_TIMES.get(self.__shift_type, "08:00")
        self.__is_late = self._minutes(self.__clock_in_time) > self._minutes(start)
        return self.__is_late

    def record_clock_out(self, clock_out_time: str) -> float:
        if self.__clock_in_time is None:
            raise ValueError("cannot clock out before clocking in")
        self.__clock_out_time = self._validate_time(clock_out_time, "clock_out_time")
        worked = (self._minutes(self.__clock_out_time) - self._minutes(self.__clock_in_time)) / 60.0
        if worked < 0:
            raise ValueError("clock_out_time cannot be earlier than clock_in_time")
        self.__overtime_hours = round(max(0.0, worked - self.STANDARD_HOURS), 2)
        self.update_status("Completed")
        return self.__overtime_hours

    # Overridden Method #3
    def to_dict(self) -> Dict[str, object]:
        data = super().to_dict()
        data.update({
            "shift_type": self.__shift_type,
            "clock_in_time": self.__clock_in_time,
            "clock_out_time": self.__clock_out_time,
            "is_late": self.__is_late,
            "overtime_hours": self.__overtime_hours,
        })
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "AttendanceRecord":
        return cls(
            record_id=str(data["record_id"]),
            emp_id=str(data["emp_id"]),
            record_date=str(data["record_date"]),
            status=str(data.get("status", "Completed")),
            created_at=data.get("created_at"),  # type: ignore[arg-type]
            shift_type=str(data.get("shift_type", "Morning")),
            clock_in_time=data.get("clock_in_time"),  # type: ignore[arg-type]
            clock_out_time=data.get("clock_out_time"),  # type: ignore[arg-type]
            is_late=bool(data.get("is_late", False)),
            overtime_hours=float(data.get("overtime_hours", 0.0) or 0.0),  # type: ignore[arg-type]
        )


# ******
# Class LeaveRequest
# Implemented by Hafiz Aqimi bin Juhaili (110090)
# Inheritance: WorkRecord <|-- LeaveRequest
# ******
class LeaveRequest(WorkRecord):
    def __init__(self, record_id: str, emp_id: str, record_date: str,
                 status: str = "Pending", created_at: Optional[str] = None,
                 leave_type: str = "Annual", end_date: Optional[str] = None,
                 days_requested: Optional[int] = None, decision_reason: str = ""):
        if leave_type not in VALID_LEAVE_TYPES:
            raise ValueError(f"leave_type must be one of {VALID_LEAVE_TYPES}")
        super().__init__(record_id, emp_id, record_date, status, created_at)
        self.__leave_type = leave_type
        end = end_date or record_date
        self.__end_date = _parse_date(end, "end_date").isoformat()
        days = int(days_requested) if days_requested is not None else self._compute_days(record_date, self.__end_date)
        self.__days_requested = max(1, days)
        self.__decision_reason = str(decision_reason or "")

    @staticmethod
    def _compute_days(start: str, end: str) -> int:
        start_d = _parse_date(start)
        end_d = _parse_date(end)
        return (end_d - start_d).days + 1

    @property
    def leave_type(self) -> str:
        return self.__leave_type

    @property
    def end_date(self) -> str:
        return self.__end_date

    @property
    def days_requested(self) -> int:
        return self.__days_requested

    @property
    def decision_reason(self) -> str:
        return self.__decision_reason

    # Overridden Method #1
    def validate(self) -> bool:
        if self.__leave_type not in VALID_LEAVE_TYPES:
            return False
        try:
            start_d = _parse_date(self.record_date)
            end_d = _parse_date(self.__end_date)
        except ValueError:
            return False
        return end_d >= start_d and self.__days_requested >= 1

    # Overridden Method #2
    def get_summary(self) -> str:
        return (f"{self.record_id} | {self.emp_id} | {self.__leave_type} | "
                f"{self.record_date} -> {self.__end_date} ({self.__days_requested}d) | {self.status}")

    def approve(self, manager_id: str) -> "LeaveRequest":
        self.update_status("Approved")
        self.__decision_reason = f"Approved by {manager_id}"
        return self

    def reject(self, manager_id: str, reason: str) -> "LeaveRequest":
        self.update_status("Rejected")
        self.__decision_reason = f"Rejected by {manager_id}: {reason}"
        return self

    def modify_dates(self, new_start: str, new_end: str) -> "LeaveRequest":
        start_d = _parse_date(new_start, "new_start")
        end_d = _parse_date(new_end, "new_end")
        if end_d < start_d:
            raise ValueError("new_end cannot be before new_start")
        # record_date is stored by the base class; rebuild through the private slot
        self._WorkRecord__record_date = start_d.isoformat()
        self.__end_date = end_d.isoformat()
        self.__days_requested = (end_d - start_d).days + 1
        return self

    # Overridden Method #3
    def to_dict(self) -> Dict[str, object]:
        data = super().to_dict()
        data.update({
            "leave_type": self.__leave_type,
            "end_date": self.__end_date,
            "days_requested": self.__days_requested,
            "decision_reason": self.__decision_reason,
        })
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "LeaveRequest":
        return cls(
            record_id=str(data["record_id"]),
            emp_id=str(data["emp_id"]),
            record_date=str(data["record_date"]),
            status=str(data.get("status", "Pending")),
            created_at=data.get("created_at"),  # type: ignore[arg-type]
            leave_type=str(data.get("leave_type", "Annual")),
            end_date=data.get("end_date"),  # type: ignore[arg-type]
            days_requested=data.get("days_requested"),  # type: ignore[arg-type]
            decision_reason=str(data.get("decision_reason", "")),
        )


# ******
# Class ShiftRoster
# Implemented by Hafiz Aqimi bin Juhaili (110090)
# Aggregation: ShiftRoster o-- ShiftAssignment
# Association: ShiftRoster --> Employee (coverage checks read Employee.role / status)
# ******
class ShiftRoster:
    def __init__(self, roster_id: str = "ROSTER-DEFAULT",
                 min_roles_required: Optional[Dict[str, int]] = None):
        self.__roster_id = str(roster_id)
        self.__assignments: List[ShiftAssignment] = []
        self.__unavailable_dates: Dict[str, List[str]] = {}
        self.__min_roles_required = dict(min_roles_required) if min_roles_required else {"Cook": 1}

    @property
    def roster_id(self) -> str:
        return self.__roster_id

    @property
    def assignments(self) -> List[ShiftAssignment]:
        return list(self.__assignments)

    @property
    def unavailable_dates(self) -> Dict[str, List[str]]:
        return {k: list(v) for k, v in self.__unavailable_dates.items()}

    @property
    def min_roles_required(self) -> Dict[str, int]:
        return dict(self.__min_roles_required)

    def has_assignment(self, emp_id: object, date_str: str) -> bool:
        emp_key = str(emp_id).strip().upper()
        return any(a.matches_employee(emp_key) and a.record_date == date_str
                   for a in self.__assignments)

    def is_unavailable(self, emp_id: object, date_str: str) -> bool:
        return str(date_str) in self.__unavailable_dates.get(str(emp_id).strip().upper(), [])

    def add_assignment(self, assignment: ShiftAssignment) -> ShiftAssignment:
        if not isinstance(assignment, ShiftAssignment):
            raise ValueError("assignment must be a ShiftAssignment")
        self.__assignments.append(assignment)
        return assignment

    def remove_assignment(self, record_id: str) -> bool:
        before = len(self.__assignments)
        self.__assignments = [a for a in self.__assignments if a.record_id != record_id]
        return len(self.__assignments) < before

    def mark_unavailable(self, emp_id: object, start_date: str, end_date: str) -> List[str]:
        start_d = _parse_date(start_date, "start_date")
        end_d = _parse_date(end_date, "end_date")
        if end_d < start_d:
            raise ValueError("end_date cannot be before start_date")
        emp_key = str(emp_id).strip().upper()
        days = self.__unavailable_dates.setdefault(emp_key, [])
        current = start_d
        while current <= end_d:
            iso = current.isoformat()
            if iso not in days:
                days.append(iso)
            current += timedelta(days=1)
        return days

    def clear_unavailable(self, emp_id: object) -> None:
        self.__unavailable_dates.pop(str(emp_id).strip().upper(), None)

    def check_role_coverage(self, date_str: str, shift_type: str, employees: List[object]) -> List[str]:
        warnings: List[str] = []
        for role, minimum in self.__min_roles_required.items():
            count = 0
            for assignment in self.__assignments:
                if assignment.record_date != date_str or assignment.shift_type != shift_type:
                    continue
                if assignment.availability != "Scheduled":
                    continue
                emp = next((e for e in employees if getattr(e, "emp_id", None) == assignment.emp_id), None)
                if emp is not None and getattr(emp, "role", None) == role and getattr(emp, "status", None) == "Active":
                    count += 1
            if count < minimum:
                warnings.append(
                    f"WARNING: No {role} scheduled on {date_str} {shift_type} shift"
                    if count == 0 else
                    f"WARNING: Only {count} {role} scheduled on {date_str} {shift_type} shift (minimum {minimum})"
                )
        return warnings
