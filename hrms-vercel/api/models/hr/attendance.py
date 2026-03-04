import enum
from sqlalchemy import Column, String, Date, DateTime, Boolean, Float, ForeignKey, Text, Integer, Enum as SAEnum, Time
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from api.core.database import Base
from api.models.base import UUIDPrimaryKey, AuditMixin


class AttendanceStatus(str, enum.Enum):
    PRESENT       = "Present"
    ABSENT        = "Absent"
    HALF_DAY      = "Half Day"
    ON_LEAVE      = "On Leave"
    HOLIDAY       = "Holiday"
    WFH           = "Work From Home"


class CheckinType(str, enum.Enum):
    IN  = "IN"
    OUT = "OUT"


class ShiftType(Base, UUIDPrimaryKey, AuditMixin):
    __tablename__ = "shift_types"
    name                      = Column(String(100), nullable=False, unique=True)
    start_time                = Column(Time, nullable=False)
    end_time                  = Column(Time, nullable=False)
    late_entry_grace_period   = Column(Integer, default=0)
    early_exit_grace_period   = Column(Integer, default=0)
    working_hours_threshold   = Column(Float, default=8.0)
    enable_auto_attendance    = Column(Boolean, default=True)
    is_active                 = Column(Boolean, default=True)
    color                     = Column(String(20), nullable=True)


class ShiftAssignment(Base, UUIDPrimaryKey, AuditMixin):
    __tablename__ = "shift_assignments"
    employee_id   = Column(UUID(as_uuid=True), ForeignKey("employees.id"), nullable=False, index=True)
    shift_type_id = Column(UUID(as_uuid=True), ForeignKey("shift_types.id"), nullable=False)
    start_date    = Column(Date, nullable=False)
    end_date      = Column(Date, nullable=True)
    status        = Column(String(20), default="Active")
    employee      = relationship("Employee")
    shift_type    = relationship("ShiftType")


class EmployeeCheckin(Base, UUIDPrimaryKey, AuditMixin):
    __tablename__ = "employee_checkins"
    employee_id             = Column(UUID(as_uuid=True), ForeignKey("employees.id"), nullable=False, index=True)
    log_type                = Column(SAEnum(CheckinType), nullable=False)
    time                    = Column(DateTime(timezone=True), nullable=False)
    device_id               = Column(String(100), nullable=True)
    location                = Column(String(300), nullable=True)
    latitude                = Column(Float, nullable=True)
    longitude               = Column(Float, nullable=True)
    skip_auto_attendance    = Column(Boolean, default=False)
    employee                = relationship("Employee")


class Attendance(Base, UUIDPrimaryKey, AuditMixin):
    __tablename__ = "attendance"
    employee_id          = Column(UUID(as_uuid=True), ForeignKey("employees.id"), nullable=False, index=True)
    attendance_date      = Column(Date, nullable=False, index=True)
    status               = Column(SAEnum(AttendanceStatus), nullable=False)
    shift_type_id        = Column(UUID(as_uuid=True), ForeignKey("shift_types.id"), nullable=True)
    in_time              = Column(DateTime(timezone=True), nullable=True)
    out_time             = Column(DateTime(timezone=True), nullable=True)
    working_hours        = Column(Float, nullable=True)
    late_entry           = Column(Boolean, default=False)
    early_exit           = Column(Boolean, default=False)
    leave_type_id        = Column(UUID(as_uuid=True), ForeignKey("leave_types.id"), nullable=True)
    leave_application_id = Column(UUID(as_uuid=True), ForeignKey("leave_applications.id"), nullable=True)
    is_holiday           = Column(Boolean, default=False)
    remarks              = Column(Text, nullable=True)
    employee             = relationship("Employee", back_populates="attendance_records")
    shift_type           = relationship("ShiftType")


class AttendanceRequest(Base, UUIDPrimaryKey, AuditMixin):
    __tablename__ = "attendance_requests"
    employee_id = Column(UUID(as_uuid=True), ForeignKey("employees.id"), nullable=False, index=True)
    from_date   = Column(Date, nullable=False)
    to_date     = Column(Date, nullable=False)
    reason      = Column(Text, nullable=True)
    explanation = Column(Text, nullable=True)
    status      = Column(String(20), default="Open")
    employee    = relationship("Employee")


class HolidayList(Base, UUIDPrimaryKey, AuditMixin):
    __tablename__ = "holiday_lists"
    name        = Column(String(200), nullable=False)
    from_date   = Column(Date, nullable=False)
    to_date     = Column(Date, nullable=False)
    is_default  = Column(Boolean, default=False)
    holidays    = relationship("Holiday", back_populates="holiday_list", cascade="all, delete-orphan")


class Holiday(Base, UUIDPrimaryKey):
    __tablename__ = "holidays"
    holiday_list_id = Column(UUID(as_uuid=True), ForeignKey("holiday_lists.id"), nullable=False)
    holiday_date    = Column(Date, nullable=False)
    description     = Column(String(300), nullable=True)
    weekly_off      = Column(Boolean, default=False)
    holiday_list    = relationship("HolidayList", back_populates="holidays")
