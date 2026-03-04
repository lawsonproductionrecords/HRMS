import enum
from sqlalchemy import Column, String, Date, Boolean, Float, ForeignKey, Text, Integer, Enum as SAEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from api.core.database import Base
from api.models.base import UUIDPrimaryKey, AuditMixin


class JobStatus(str, enum.Enum):
    OPEN   = "Open"
    CLOSED = "Closed"
    HOLD   = "On Hold"


class ApplicantStatus(str, enum.Enum):
    OPEN     = "Open"
    REPLIED  = "Replied"
    ACCEPTED = "Accepted"
    REJECTED = "Rejected"
    HOLD     = "Hold"


class InterviewStatus(str, enum.Enum):
    PENDING       = "Pending"
    UNDER_REVIEW  = "Under Review"
    CLEARED       = "Cleared"
    NOT_CLEARED   = "Not Cleared"
    CANCELLED     = "Cancelled"


class JobOpening(Base, UUIDPrimaryKey, AuditMixin):
    __tablename__ = "job_openings"
    job_title            = Column(String(200), nullable=False)
    department_id        = Column(UUID(as_uuid=True), ForeignKey("departments.id"),   nullable=True)
    designation_id       = Column(UUID(as_uuid=True), ForeignKey("designations.id"),  nullable=True)
    status               = Column(SAEnum(JobStatus), default=JobStatus.OPEN)
    vacancies            = Column(Integer, default=1)
    description          = Column(Text, nullable=True)
    posted_on            = Column(Date, nullable=True)
    closes_on            = Column(Date, nullable=True)
    employment_type_id   = Column(UUID(as_uuid=True), ForeignKey("employment_types.id"), nullable=True)
    location             = Column(String(200), nullable=True)
    lower_salary         = Column(Float, nullable=True)
    upper_salary         = Column(Float, nullable=True)
    currency             = Column(String(10), default="USD")
    is_published         = Column(Boolean, default=False)
    publish_salary_range = Column(Boolean, default=False)
    applicants           = relationship("JobApplicant", back_populates="job_opening")


class JobApplicant(Base, UUIDPrimaryKey, AuditMixin):
    __tablename__ = "job_applicants"
    applicant_name  = Column(String(200), nullable=False)
    email           = Column(String(200), nullable=False, index=True)
    phone           = Column(String(30),  nullable=True)
    job_opening_id  = Column(UUID(as_uuid=True), ForeignKey("job_openings.id"), nullable=False, index=True)
    status          = Column(SAEnum(ApplicantStatus), default=ApplicantStatus.OPEN)
    source          = Column(String(100), nullable=True)
    cover_letter    = Column(Text, nullable=True)
    resume_url      = Column(String(500), nullable=True)
    resume_link     = Column(String(500), nullable=True)
    rating          = Column(Float, nullable=True)
    lower_salary    = Column(Float, nullable=True)
    upper_salary    = Column(Float, nullable=True)
    notes           = Column(Text, nullable=True)
    job_opening     = relationship("JobOpening", back_populates="applicants")
    interviews      = relationship("Interview", back_populates="applicant")


class InterviewRound(Base, UUIDPrimaryKey, AuditMixin):
    __tablename__ = "interview_rounds"
    name        = Column(String(100), nullable=False, unique=True)
    description = Column(Text, nullable=True)


class Interview(Base, UUIDPrimaryKey, AuditMixin):
    __tablename__ = "interviews"
    applicant_id       = Column(UUID(as_uuid=True), ForeignKey("job_applicants.id"),  nullable=False, index=True)
    job_opening_id     = Column(UUID(as_uuid=True), ForeignKey("job_openings.id"),    nullable=False)
    interview_round_id = Column(UUID(as_uuid=True), ForeignKey("interview_rounds.id"), nullable=True)
    scheduled_on       = Column(Date, nullable=True)
    status             = Column(SAEnum(InterviewStatus), default=InterviewStatus.PENDING)
    overall_rating     = Column(Float, nullable=True)
    notes              = Column(Text, nullable=True)
    applicant          = relationship("JobApplicant", back_populates="interviews")
    feedback           = relationship("InterviewFeedback", back_populates="interview", cascade="all, delete-orphan")
    interviewers       = relationship("InterviewDetail",   back_populates="interview", cascade="all, delete-orphan")


class InterviewDetail(Base, UUIDPrimaryKey):
    __tablename__ = "interview_details"
    interview_id   = Column(UUID(as_uuid=True), ForeignKey("interviews.id"),  nullable=False)
    interviewer_id = Column(UUID(as_uuid=True), ForeignKey("employees.id"),   nullable=False)
    interview      = relationship("Interview", back_populates="interviewers")
    interviewer    = relationship("Employee")


class InterviewFeedback(Base, UUIDPrimaryKey, AuditMixin):
    __tablename__ = "interview_feedback"
    interview_id   = Column(UUID(as_uuid=True), ForeignKey("interviews.id"), nullable=False)
    interviewer_id = Column(UUID(as_uuid=True), ForeignKey("employees.id"),  nullable=False)
    result         = Column(String(50),  nullable=True)
    rating         = Column(Float,       nullable=True)
    feedback       = Column(Text,        nullable=True)
    interview      = relationship("Interview", back_populates="feedback")
    interviewer    = relationship("Employee")


class JobOffer(Base, UUIDPrimaryKey, AuditMixin):
    __tablename__ = "job_offers"
    applicant_id    = Column(UUID(as_uuid=True), ForeignKey("job_applicants.id"), nullable=False)
    job_opening_id  = Column(UUID(as_uuid=True), ForeignKey("job_openings.id"),  nullable=False)
    offer_date      = Column(Date, nullable=True)
    status          = Column(String(50), default="Awaiting Response")
    designation_id  = Column(UUID(as_uuid=True), ForeignKey("designations.id"),  nullable=True)
    department_id   = Column(UUID(as_uuid=True), ForeignKey("departments.id"),   nullable=True)
    date_of_joining = Column(Date, nullable=True)
    applicant       = relationship("JobApplicant")
