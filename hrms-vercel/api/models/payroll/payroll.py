import enum
from sqlalchemy import Column, String, Date, Boolean, Float, Numeric, ForeignKey, Text, Integer, JSON, Enum as SAEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from api.core.database import Base
from api.models.base import UUIDPrimaryKey, AuditMixin


class SalaryComponentType(str, enum.Enum):
    EARNING   = "Earning"
    DEDUCTION = "Deduction"


class SalaryComponent(Base, UUIDPrimaryKey, AuditMixin):
    __tablename__ = "salary_components"
    name                     = Column(String(100), nullable=False, unique=True)
    abbreviation             = Column(String(20),  nullable=True)
    type                     = Column(SAEnum(SalaryComponentType), nullable=False)
    description              = Column(Text, nullable=True)
    is_taxable               = Column(Boolean, default=True)
    formula                  = Column(Text, nullable=True)
    amount                   = Column(Numeric(15, 2), nullable=True)
    depends_on_payment_days  = Column(Boolean, default=True)
    is_active                = Column(Boolean, default=True)


class SalaryStructure(Base, UUIDPrimaryKey, AuditMixin):
    __tablename__ = "salary_structures"
    name               = Column(String(100), nullable=False, unique=True)
    currency           = Column(String(10), default="USD")
    payroll_frequency  = Column(String(20), default="Monthly")
    is_active          = Column(Boolean, default=True)
    components         = relationship("SalaryStructureComponent", back_populates="salary_structure", cascade="all, delete-orphan")
    assignments        = relationship("SalaryStructureAssignment", back_populates="salary_structure")


class SalaryStructureComponent(Base, UUIDPrimaryKey):
    __tablename__ = "salary_structure_components"
    salary_structure_id  = Column(UUID(as_uuid=True), ForeignKey("salary_structures.id"), nullable=False)
    salary_component_id  = Column(UUID(as_uuid=True), ForeignKey("salary_components.id"), nullable=False)
    amount               = Column(Numeric(15, 2), nullable=True)
    formula              = Column(Text, nullable=True)
    idx                  = Column(Integer, default=0)
    salary_structure     = relationship("SalaryStructure", back_populates="components")
    salary_component     = relationship("SalaryComponent")


class SalaryStructureAssignment(Base, UUIDPrimaryKey, AuditMixin):
    __tablename__ = "salary_structure_assignments"
    employee_id          = Column(UUID(as_uuid=True), ForeignKey("employees.id"),         nullable=False, index=True)
    salary_structure_id  = Column(UUID(as_uuid=True), ForeignKey("salary_structures.id"), nullable=False)
    from_date            = Column(Date, nullable=False)
    base                 = Column(Numeric(15, 2), nullable=False)
    currency             = Column(String(10), default="USD")
    is_active            = Column(Boolean, default=True)
    employee             = relationship("Employee")
    salary_structure     = relationship("SalaryStructure", back_populates="assignments")


class PayrollEntry(Base, UUIDPrimaryKey, AuditMixin):
    __tablename__ = "payroll_entries"
    payroll_frequency = Column(String(20), nullable=False)
    start_date        = Column(Date, nullable=False)
    end_date          = Column(Date, nullable=False)
    payment_date      = Column(Date, nullable=True)
    department_id     = Column(UUID(as_uuid=True), ForeignKey("departments.id"), nullable=True)
    currency          = Column(String(10), default="USD")
    status            = Column(String(20), default="Draft")
    total_amount      = Column(Numeric(15, 2), nullable=True)


class SalarySlip(Base, UUIDPrimaryKey, AuditMixin):
    __tablename__ = "salary_slips"
    employee_id        = Column(UUID(as_uuid=True), ForeignKey("employees.id"),      nullable=False, index=True)
    payroll_entry_id   = Column(UUID(as_uuid=True), ForeignKey("payroll_entries.id"), nullable=True)
    payroll_frequency  = Column(String(20), nullable=False)
    start_date         = Column(Date, nullable=False)
    end_date           = Column(Date, nullable=False)
    payment_date       = Column(Date, nullable=True)
    total_working_days = Column(Float, nullable=True)
    payment_days       = Column(Float, nullable=True)
    leave_without_pay  = Column(Float, default=0)
    gross_pay          = Column(Numeric(15, 2), default=0)
    total_deduction    = Column(Numeric(15, 2), default=0)
    net_pay            = Column(Numeric(15, 2), default=0)
    currency           = Column(String(10), default="USD")
    status             = Column(String(20), default="Draft")
    earnings           = Column(JSON, default=list)
    deductions         = Column(JSON, default=list)
    employee           = relationship("Employee")
    payroll_entry      = relationship("PayrollEntry")
