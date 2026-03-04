import enum
from sqlalchemy import Column, String, Date, Boolean, Float, ForeignKey, Text, Integer, Enum as SAEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from api.core.database import Base
from api.models.base import UUIDPrimaryKey, AuditMixin


class LeaveApplicationStatus(str, enum.Enum):
    OPEN      = "Open"
    APPROVED  = "Approved"
    REJECTED  = "Rejected"
    CANCELLED = "Cancelled"


class LeaveType(Base, UUIDPrimaryKey, AuditMixin):
    __tablename__ = "leave_types"
    name                            = Column(String(100), nullable=False, unique=True)
    max_days_allowed                = Column(Float, nullable=True)
    applicable_after_working_days   = Column(Integer, default=0)
    is_carry_forward                = Column(Boolean, default=False)
    max_carry_forwarded_days        = Column(Float, nullable=True)
    is_earned_leave                 = Column(Boolean, default=False)
    allow_negative                  = Column(Boolean, default=False)
    include_holidays                = Column(Boolean, default=False)
    is_active                       = Column(Boolean, default=True)
    color                           = Column(String(20), nullable=True)
    description                     = Column(Text, nullable=True)


class LeaveAllocation(Base, UUIDPrimaryKey, AuditMixin):
    __tablename__ = "leave_allocations"
    employee_id              = Column(UUID(as_uuid=True), ForeignKey("employees.id"),   nullable=False, index=True)
    leave_type_id            = Column(UUID(as_uuid=True), ForeignKey("leave_types.id"), nullable=False)
    from_date                = Column(Date, nullable=False)
    to_date                  = Column(Date, nullable=False)
    new_leaves_allocated     = Column(Float, default=0)
    carry_forwarded_leaves   = Column(Float, default=0)
    total_leaves_allocated   = Column(Float, default=0)
    leaves_taken             = Column(Float, default=0)
    status                   = Column(String(20), default="Active")
    employee                 = relationship("Employee")
    leave_type               = relationship("LeaveType")


class LeaveApplication(Base, UUIDPrimaryKey, AuditMixin):
    __tablename__ = "leave_applications"
    employee_id         = Column(UUID(as_uuid=True), ForeignKey("employees.id"),   nullable=False, index=True)
    leave_type_id       = Column(UUID(as_uuid=True), ForeignKey("leave_types.id"), nullable=False)
    from_date           = Column(Date, nullable=False)
    to_date             = Column(Date, nullable=False)
    half_day            = Column(Boolean, default=False)
    half_day_date       = Column(Date, nullable=True)
    total_leave_days    = Column(Float, nullable=False)
    reason              = Column(Text, nullable=True)
    status              = Column(SAEnum(LeaveApplicationStatus), default=LeaveApplicationStatus.OPEN)
    leave_approver_id   = Column(UUID(as_uuid=True), ForeignKey("employees.id"), nullable=True)
    rejection_reason    = Column(Text, nullable=True)
    posting_date        = Column(Date, nullable=True)
    follow_via_email    = Column(Boolean, default=True)
    employee            = relationship("Employee", back_populates="leave_applications", foreign_keys=[employee_id])
    leave_type          = relationship("LeaveType")
    leave_approver      = relationship("Employee", foreign_keys=[leave_approver_id])
