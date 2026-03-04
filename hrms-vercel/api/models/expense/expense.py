import enum
from sqlalchemy import Column, String, Date, DateTime, Boolean, Float, Numeric, ForeignKey, Text, Integer, Enum as SAEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from api.core.database import Base
from api.models.base import UUIDPrimaryKey, AuditMixin


class ExpenseClaimStatus(str, enum.Enum):
    DRAFT       = "Draft"
    PENDING     = "Pending Approval"
    APPROVED    = "Approved"
    REJECTED    = "Rejected"
    PAID        = "Paid"
    CANCELLED   = "Cancelled"


class TrainingEventStatus(str, enum.Enum):
    PLANNED     = "Planned"
    IN_PROGRESS = "In Progress"
    COMPLETED   = "Completed"
    CANCELLED   = "Cancelled"


# ─── EXPENSES ────────────────────────────────────────────────────────────────

class ExpenseClaimType(Base, UUIDPrimaryKey, AuditMixin):
    __tablename__ = "expense_claim_types"
    name              = Column(String(100), nullable=False, unique=True)
    description       = Column(Text,        nullable=True)
    max_claim_amount  = Column(Numeric(15, 2), nullable=True)
    is_active         = Column(Boolean, default=True)


class ExpenseClaim(Base, UUIDPrimaryKey, AuditMixin):
    __tablename__ = "expense_claims"
    employee_id              = Column(UUID(as_uuid=True), ForeignKey("employees.id"), nullable=False, index=True)
    expense_approver_id      = Column(UUID(as_uuid=True), ForeignKey("employees.id"), nullable=True)
    posting_date             = Column(Date, nullable=True)
    status                   = Column(SAEnum(ExpenseClaimStatus), default=ExpenseClaimStatus.DRAFT)
    total_claimed_amount     = Column(Numeric(15, 2), default=0)
    total_sanctioned_amount  = Column(Numeric(15, 2), default=0)
    grand_total              = Column(Numeric(15, 2), default=0)
    is_paid                  = Column(Boolean, default=False)
    remark                   = Column(Text, nullable=True)
    currency                 = Column(String(10), default="USD")
    employee                 = relationship("Employee", foreign_keys=[employee_id])
    expense_approver         = relationship("Employee", foreign_keys=[expense_approver_id])
    expense_details          = relationship("ExpenseClaimDetail", back_populates="expense_claim", cascade="all, delete-orphan")


class ExpenseClaimDetail(Base, UUIDPrimaryKey):
    __tablename__ = "expense_claim_details"
    expense_claim_id  = Column(UUID(as_uuid=True), ForeignKey("expense_claims.id"),      nullable=False)
    expense_type_id   = Column(UUID(as_uuid=True), ForeignKey("expense_claim_types.id"), nullable=False)
    expense_date      = Column(Date, nullable=False)
    description       = Column(Text, nullable=True)
    amount            = Column(Numeric(15, 2), nullable=False)
    sanctioned_amount = Column(Numeric(15, 2), nullable=True)
    receipt_url       = Column(String(500), nullable=True)
    expense_claim     = relationship("ExpenseClaim", back_populates="expense_details")
    expense_type      = relationship("ExpenseClaimType")


# ─── TRAINING ────────────────────────────────────────────────────────────────

class TrainingProgram(Base, UUIDPrimaryKey, AuditMixin):
    __tablename__ = "training_programs"
    name        = Column(String(200), nullable=False, unique=True)
    description = Column(Text, nullable=True)
    trainer     = Column(String(200), nullable=True)
    provider    = Column(String(200), nullable=True)
    is_active   = Column(Boolean, default=True)
    events      = relationship("TrainingEvent", back_populates="program")


class TrainingEvent(Base, UUIDPrimaryKey, AuditMixin):
    __tablename__ = "training_events"
    program_id    = Column(UUID(as_uuid=True), ForeignKey("training_programs.id"), nullable=False)
    event_name    = Column(String(300), nullable=False)
    event_status  = Column(SAEnum(TrainingEventStatus), default=TrainingEventStatus.PLANNED)
    start_time    = Column(DateTime(timezone=True), nullable=True)
    end_time      = Column(DateTime(timezone=True), nullable=True)
    location      = Column(String(300), nullable=True)
    trainer       = Column(String(200), nullable=True)
    introduction  = Column(Text, nullable=True)
    seats         = Column(Integer, nullable=True)
    is_mandatory  = Column(Boolean, default=False)
    program       = relationship("TrainingProgram", back_populates="events")
    attendees     = relationship("TrainingEventEmployee", back_populates="event", cascade="all, delete-orphan")
    results       = relationship("TrainingResult", back_populates="event")


class TrainingEventEmployee(Base, UUIDPrimaryKey):
    __tablename__ = "training_event_employees"
    event_id    = Column(UUID(as_uuid=True), ForeignKey("training_events.id"), nullable=False)
    employee_id = Column(UUID(as_uuid=True), ForeignKey("employees.id"),       nullable=False)
    attendance  = Column(String(20), nullable=True)
    event       = relationship("TrainingEvent", back_populates="attendees")
    employee    = relationship("Employee")


class TrainingResult(Base, UUIDPrimaryKey, AuditMixin):
    __tablename__ = "training_results"
    event_id    = Column(UUID(as_uuid=True), ForeignKey("training_events.id"), nullable=False)
    employee_id = Column(UUID(as_uuid=True), ForeignKey("employees.id"),       nullable=False)
    grade       = Column(String(10), nullable=True)
    score       = Column(Float,      nullable=True)
    feedback    = Column(Text,       nullable=True)
    is_pass     = Column(Boolean,    nullable=True)
    event       = relationship("TrainingEvent", back_populates="results")
    employee    = relationship("Employee")
