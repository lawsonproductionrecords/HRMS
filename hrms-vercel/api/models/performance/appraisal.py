import enum
from sqlalchemy import Column, String, Date, Float, Boolean, ForeignKey, Text, Enum as SAEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from api.core.database import Base
from api.models.base import UUIDPrimaryKey, AuditMixin


class AppraisalStatus(str, enum.Enum):
    DRAFT       = "Draft"
    IN_PROGRESS = "In Progress"
    COMPLETED   = "Completed"
    CANCELLED   = "Cancelled"


class KRA(Base, UUIDPrimaryKey, AuditMixin):
    __tablename__ = "kras"
    title       = Column(String(200), nullable=False, unique=True)
    description = Column(Text, nullable=True)


class AppraisalTemplate(Base, UUIDPrimaryKey, AuditMixin):
    __tablename__ = "appraisal_templates"
    name        = Column(String(200), nullable=False, unique=True)
    description = Column(Text, nullable=True)
    goals       = relationship("AppraisalTemplateGoal", back_populates="template", cascade="all, delete-orphan")


class AppraisalTemplateGoal(Base, UUIDPrimaryKey):
    __tablename__ = "appraisal_template_goals"
    template_id = Column(UUID(as_uuid=True), ForeignKey("appraisal_templates.id"), nullable=False)
    kra_id      = Column(UUID(as_uuid=True), ForeignKey("kras.id"), nullable=False)
    weightage   = Column(Float, default=0)
    template    = relationship("AppraisalTemplate", back_populates="goals")
    kra         = relationship("KRA")


class AppraisalCycle(Base, UUIDPrimaryKey, AuditMixin):
    __tablename__ = "appraisal_cycles"
    name                         = Column(String(200), nullable=False)
    start_date                   = Column(Date, nullable=False)
    end_date                     = Column(Date, nullable=False)
    appraisal_template_id        = Column(UUID(as_uuid=True), ForeignKey("appraisal_templates.id"), nullable=True)
    status                       = Column(String(30), default="Active")
    goal_score_percentage        = Column(Float, default=0)
    self_score_percentage        = Column(Float, default=0)
    avg_feedback_score_percentage = Column(Float, default=0)
    appraisals                   = relationship("Appraisal", back_populates="cycle")


class Appraisal(Base, UUIDPrimaryKey, AuditMixin):
    __tablename__ = "appraisals"
    employee_id        = Column(UUID(as_uuid=True), ForeignKey("employees.id"),         nullable=False, index=True)
    cycle_id           = Column(UUID(as_uuid=True), ForeignKey("appraisal_cycles.id"),  nullable=False)
    template_id        = Column(UUID(as_uuid=True), ForeignKey("appraisal_templates.id"), nullable=True)
    status             = Column(SAEnum(AppraisalStatus), default=AppraisalStatus.DRAFT)
    goal_score         = Column(Float, nullable=True)
    self_score         = Column(Float, nullable=True)
    avg_feedback_score = Column(Float, nullable=True)
    final_score        = Column(Float, nullable=True)
    start_date         = Column(Date, nullable=True)
    end_date           = Column(Date, nullable=True)
    reflections        = Column(Text, nullable=True)
    remarks            = Column(Text, nullable=True)
    employee           = relationship("Employee")
    cycle              = relationship("AppraisalCycle", back_populates="appraisals")
    kra_ratings        = relationship("AppraisalKRAEntry", back_populates="appraisal", cascade="all, delete-orphan")
    goals              = relationship("Goal", back_populates="appraisal", cascade="all, delete-orphan")
    feedback_entries   = relationship("EmployeePerformanceFeedback", back_populates="appraisal")


class AppraisalKRAEntry(Base, UUIDPrimaryKey):
    __tablename__ = "appraisal_kra_entries"
    appraisal_id = Column(UUID(as_uuid=True), ForeignKey("appraisals.id"), nullable=False)
    kra_id       = Column(UUID(as_uuid=True), ForeignKey("kras.id"),       nullable=False)
    weightage    = Column(Float, default=0)
    score        = Column(Float, nullable=True)
    appraisal    = relationship("Appraisal", back_populates="kra_ratings")
    kra          = relationship("KRA")


class Goal(Base, UUIDPrimaryKey, AuditMixin):
    __tablename__ = "goals"
    appraisal_id = Column(UUID(as_uuid=True), ForeignKey("appraisals.id"),  nullable=False)
    employee_id  = Column(UUID(as_uuid=True), ForeignKey("employees.id"),   nullable=False)
    title        = Column(String(300), nullable=False)
    description  = Column(Text, nullable=True)
    due_date     = Column(Date, nullable=True)
    status       = Column(String(30), default="In Progress")
    progress     = Column(Float, default=0)
    score        = Column(Float, nullable=True)
    appraisal    = relationship("Appraisal", back_populates="goals")
    employee     = relationship("Employee")


class EmployeePerformanceFeedback(Base, UUIDPrimaryKey, AuditMixin):
    __tablename__ = "employee_performance_feedback"
    appraisal_id  = Column(UUID(as_uuid=True), ForeignKey("appraisals.id"), nullable=False)
    reviewer_id   = Column(UUID(as_uuid=True), ForeignKey("employees.id"),  nullable=False)
    total_score   = Column(Float,  nullable=True)
    feedback      = Column(Text,   nullable=True)
    is_submitted  = Column(Boolean, default=False)
    appraisal     = relationship("Appraisal", back_populates="feedback_entries")
    reviewer      = relationship("Employee")
