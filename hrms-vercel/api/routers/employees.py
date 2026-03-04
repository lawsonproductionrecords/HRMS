from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from sqlalchemy.orm import selectinload
from uuid import UUID
from typing import Optional
from pydantic import BaseModel, EmailStr, field_validator
from datetime import date

from api.core.database import get_db
from api.core.auth import get_current_employee, require_hr_admin
from api.models.hr.employee import Employee, Department, Designation, EmploymentType, EmployeeStatus, Gender, UserRole

router = APIRouter(prefix="/employees", tags=["Employees"])


# ─── Schemas ────────────────────────────────────────────────────────────────

class EmployeeCreate(BaseModel):
    employee_number: str
    first_name: str
    last_name: str
    middle_name: Optional[str] = None
    date_of_birth: Optional[date] = None
    gender: Optional[Gender] = None
    personal_email: Optional[EmailStr] = None
    company_email: Optional[EmailStr] = None
    mobile: Optional[str] = None
    date_of_joining: date
    employment_type_id: Optional[UUID] = None
    department_id: Optional[UUID] = None
    designation_id: Optional[UUID] = None
    reports_to_id: Optional[UUID] = None
    branch: Optional[str] = None
    grade: Optional[str] = None
    nationality: Optional[str] = None

    @field_validator("employee_number")
    @classmethod
    def fmt(cls, v): return v.strip().upper()


class EmployeeUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    middle_name: Optional[str] = None
    mobile: Optional[str] = None
    department_id: Optional[UUID] = None
    designation_id: Optional[UUID] = None
    reports_to_id: Optional[UUID] = None
    branch: Optional[str] = None
    grade: Optional[str] = None
    status: Optional[EmployeeStatus] = None
    date_of_leaving: Optional[date] = None
    address_line1: Optional[str] = None
    city: Optional[str] = None
    country: Optional[str] = None
    bank_name: Optional[str] = None
    bank_account_number: Optional[str] = None
    emergency_contact_name: Optional[str] = None
    emergency_contact_phone: Optional[str] = None
    photo_url: Optional[str] = None


# ─── Routes ─────────────────────────────────────────────────────────────────

@router.get("")
async def list_employees(
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    search: Optional[str] = None,
    department_id: Optional[UUID] = None,
    status: Optional[EmployeeStatus] = None,
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(get_current_employee),
):
    q = select(Employee).options(
        selectinload(Employee.dept),
        selectinload(Employee.designation_rel),
    ).order_by(Employee.first_name)

    if search:
        t = f"%{search}%"
        q = q.where(or_(
            Employee.first_name.ilike(t), Employee.last_name.ilike(t),
            Employee.employee_number.ilike(t), Employee.company_email.ilike(t),
        ))
    if department_id: q = q.where(Employee.department_id == department_id)
    if status:        q = q.where(Employee.status == status)

    total = (await db.execute(select(func.count()).select_from(q.subquery()))).scalar_one()
    rows  = (await db.execute(q.offset((page - 1) * page_size).limit(page_size))).scalars().all()
    return {
        "items": rows, "total": total, "page": page,
        "page_size": page_size, "total_pages": (total + page_size - 1) // page_size,
    }


@router.get("/me")
async def get_me(current: Employee = Depends(get_current_employee)):
    return current


@router.get("/org-chart")
async def org_chart(db: AsyncSession = Depends(get_db), _: Employee = Depends(get_current_employee)):
    result = await db.execute(
        select(Employee.id, Employee.first_name, Employee.last_name,
               Employee.reports_to_id, Employee.designation_id,
               Employee.department_id, Employee.photo_url)
        .where(Employee.status == EmployeeStatus.ACTIVE)
    )
    return [{"id": str(r.id), "name": f"{r.first_name} {r.last_name}",
             "parent_id": str(r.reports_to_id) if r.reports_to_id else None,
             "photo_url": r.photo_url} for r in result.all()]


@router.get("/{employee_id}")
async def get_employee(
    employee_id: UUID, db: AsyncSession = Depends(get_db),
    _: Employee = Depends(get_current_employee),
):
    result = await db.execute(
        select(Employee)
        .options(selectinload(Employee.dept), selectinload(Employee.designation_rel))
        .where(Employee.id == employee_id)
    )
    emp = result.scalar_one_or_none()
    if not emp: raise HTTPException(404, "Employee not found")
    return emp


@router.post("", status_code=201)
async def create_employee(
    data: EmployeeCreate,
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(require_hr_admin),
):
    existing = (await db.execute(select(Employee).where(Employee.employee_number == data.employee_number))).scalar_one_or_none()
    if existing: raise HTTPException(400, "Employee number already exists")
    emp = Employee(**data.model_dump())
    db.add(emp)
    await db.flush()
    await db.refresh(emp)
    return emp


@router.patch("/{employee_id}")
async def update_employee(
    employee_id: UUID, data: EmployeeUpdate,
    db: AsyncSession = Depends(get_db),
    current: Employee = Depends(get_current_employee),
):
    if current.id != employee_id and current.role not in [UserRole.HR_ADMIN, UserRole.SUPER_ADMIN]:
        raise HTTPException(403, "Cannot update another employee's profile")
    result = await db.execute(select(Employee).where(Employee.id == employee_id))
    emp = result.scalar_one_or_none()
    if not emp: raise HTTPException(404, "Employee not found")
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(emp, k, v)
    await db.flush()
    return emp


@router.get("/{employee_id}/direct-reports")
async def direct_reports(
    employee_id: UUID, db: AsyncSession = Depends(get_db),
    _: Employee = Depends(get_current_employee),
):
    result = await db.execute(select(Employee).where(Employee.reports_to_id == employee_id))
    return result.scalars().all()


# ─── Departments & Designations ──────────────────────────────────────────────

@router.get("/meta/departments")
async def list_departments(db: AsyncSession = Depends(get_db), _: Employee = Depends(get_current_employee)):
    return (await db.execute(select(Department).where(Department.is_active == True))).scalars().all()


@router.get("/meta/designations")
async def list_designations(db: AsyncSession = Depends(get_db), _: Employee = Depends(get_current_employee)):
    return (await db.execute(select(Designation).where(Designation.is_active == True))).scalars().all()


@router.get("/meta/employment-types")
async def list_employment_types(db: AsyncSession = Depends(get_db), _: Employee = Depends(get_current_employee)):
    return (await db.execute(select(EmploymentType).where(EmploymentType.is_active == True))).scalars().all()
