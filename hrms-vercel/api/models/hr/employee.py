import enum
from sqlalchemy import Column, String, Date, Boolean, Enum as SAEnum, ForeignKey, Text, Numeric
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from api.core.database import Base
from api.models.base import UUIDPrimaryKey, AuditMixin


class UserRole(str, enum.Enum):
    SUPER_ADMIN = "super_admin"
    HR_ADMIN    = "hr_admin"
    MANAGER     = "manager"
    EMPLOYEE    = "employee"


class EmployeeStatus(str, enum.Enum):
    ACTIVE   = "Active"
    INACTIVE = "Inactive"
    LEFT     = "Left"
    ON_LEAVE = "On Leave"


class Gender(str, enum.Enum):
    MALE            = "Male"
    FEMALE          = "Female"
    OTHER           = "Other"
    PREFER_NOT      = "Prefer Not to Say"


class Department(Base, UUIDPrimaryKey, AuditMixin):
    __tablename__ = "departments"
    name                 = Column(String(100), nullable=False, unique=True)
    parent_department_id = Column(UUID(as_uuid=True), ForeignKey("departments.id"), nullable=True)
    head_id              = Column(UUID(as_uuid=True), ForeignKey("employees.id"), nullable=True)
    is_active            = Column(Boolean, default=True)
    employees            = relationship("Employee", back_populates="dept", foreign_keys="Employee.department_id")


class Designation(Base, UUIDPrimaryKey, AuditMixin):
    __tablename__ = "designations"
    name        = Column(String(100), nullable=False, unique=True)
    description = Column(Text, nullable=True)
    is_active   = Column(Boolean, default=True)
    employees   = relationship("Employee", back_populates="designation_rel")


class EmploymentType(Base, UUIDPrimaryKey, AuditMixin):
    __tablename__ = "employment_types"
    name      = Column(String(100), nullable=False, unique=True)
    is_active = Column(Boolean, default=True)


class Employee(Base, UUIDPrimaryKey, AuditMixin):
    __tablename__ = "employees"

    employee_number = Column(String(50),  unique=True, nullable=False, index=True)
    user_id         = Column(String,       unique=True, nullable=True,  index=True)
    role            = Column(SAEnum(UserRole), default=UserRole.EMPLOYEE, nullable=False)

    # Personal
    first_name  = Column(String(100), nullable=False)
    last_name   = Column(String(100), nullable=False)
    middle_name = Column(String(100), nullable=True)
    date_of_birth  = Column(Date, nullable=True)
    gender         = Column(SAEnum(Gender), nullable=True)
    nationality    = Column(String(100), nullable=True)
    photo_url      = Column(String(500), nullable=True)

    # Contact
    personal_email = Column(String(200), nullable=True)
    company_email  = Column(String(200), nullable=True, index=True)
    mobile         = Column(String(30),  nullable=True)

    # Address
    address_line1 = Column(String(300), nullable=True)
    address_line2 = Column(String(300), nullable=True)
    city          = Column(String(100), nullable=True)
    state         = Column(String(100), nullable=True)
    country       = Column(String(100), nullable=True)
    postal_code   = Column(String(20),  nullable=True)

    # Employment
    status              = Column(SAEnum(EmployeeStatus), default=EmployeeStatus.ACTIVE, nullable=False)
    date_of_joining     = Column(Date, nullable=False)
    date_of_leaving     = Column(Date, nullable=True)
    employment_type_id  = Column(UUID(as_uuid=True), ForeignKey("employment_types.id"), nullable=True)
    department_id       = Column(UUID(as_uuid=True), ForeignKey("departments.id"),    nullable=True)
    designation_id      = Column(UUID(as_uuid=True), ForeignKey("designations.id"),   nullable=True)
    reports_to_id       = Column(UUID(as_uuid=True), ForeignKey("employees.id"),      nullable=True)
    branch              = Column(String(100), nullable=True)
    grade               = Column(String(50),  nullable=True)

    # Bank
    bank_name           = Column(String(200), nullable=True)
    bank_account_number = Column(String(100), nullable=True)
    bank_branch         = Column(String(200), nullable=True)

    # Emergency
    emergency_contact_name     = Column(String(200), nullable=True)
    emergency_contact_relation = Column(String(100), nullable=True)
    emergency_contact_phone    = Column(String(30),  nullable=True)

    # Relationships
    dept            = relationship("Department", back_populates="employees", foreign_keys=[department_id])
    designation_rel = relationship("Designation", back_populates="employees")
    reports_to      = relationship("Employee", remote_side="Employee.id", foreign_keys=[reports_to_id])
    leave_applications = relationship("LeaveApplication", back_populates="employee", foreign_keys="LeaveApplication.employee_id")
    attendance_records = relationship("Attendance", back_populates="employee")

    @property
    def full_name(self) -> str:
        return " ".join(p for p in [self.first_name, self.middle_name, self.last_name] if p)
