from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_
from sqlalchemy.orm import selectinload
from uuid import UUID
from datetime import date, timedelta
from typing import Optional
from pydantic import BaseModel

from api.core.database import get_db
from api.core.auth import get_current_employee, require_hr_admin
from api.models.hr.employee import Employee, UserRole
from api.models.hr.leave import LeaveApplication, LeaveApplicationStatus, LeaveType, LeaveAllocation

router = APIRouter(prefix="/leaves", tags=["Leave Management"])


class LeaveApplyRequest(BaseModel):
    leave_type_id: UUID
    from_date: date
    to_date: date
    half_day: bool = False
    half_day_date: Optional[date] = None
    reason: Optional[str] = None
    employee_id: Optional[UUID] = None  # HR can apply on behalf


class LeaveStatusUpdate(BaseModel):
    status: LeaveApplicationStatus
    rejection_reason: Optional[str] = None


@router.get("/types")
async def leave_types(db: AsyncSession = Depends(get_db), _: Employee = Depends(get_current_employee)):
    return (await db.execute(select(LeaveType).where(LeaveType.is_active == True))).scalars().all()


@router.get("/balance/{employee_id}")
async def leave_balance(
    employee_id: UUID,
    year: int = Query(default=date.today().year),
    db: AsyncSession = Depends(get_db),
    current: Employee = Depends(get_current_employee),
):
    if current.id != employee_id and current.role not in [UserRole.HR_ADMIN, UserRole.SUPER_ADMIN, UserRole.MANAGER]:
        raise HTTPException(403, "Access denied")

    start, end = date(year, 1, 1), date(year, 12, 31)
    result = await db.execute(
        select(LeaveAllocation)
        .options(selectinload(LeaveAllocation.leave_type))
        .where(and_(
            LeaveAllocation.employee_id == employee_id,
            LeaveAllocation.from_date >= start,
            LeaveAllocation.to_date <= end,
            LeaveAllocation.status == "Active",
        ))
    )
    return [{
        "leave_type_id": str(a.leave_type_id),
        "leave_type_name": a.leave_type.name,
        "total_allocated": a.total_leaves_allocated,
        "leaves_taken": a.leaves_taken,
        "balance": a.total_leaves_allocated - a.leaves_taken,
        "color": a.leave_type.color,
    } for a in result.scalars().all()]


@router.get("/applications")
async def list_applications(
    status: Optional[LeaveApplicationStatus] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current: Employee = Depends(get_current_employee),
):
    q = (select(LeaveApplication)
         .options(selectinload(LeaveApplication.leave_type), selectinload(LeaveApplication.employee))
         .order_by(LeaveApplication.from_date.desc()))

    if current.role in [UserRole.HR_ADMIN, UserRole.SUPER_ADMIN]:
        pass
    elif current.role == UserRole.MANAGER:
        q = q.join(Employee, LeaveApplication.employee_id == Employee.id).where(
            or_(LeaveApplication.employee_id == current.id, Employee.reports_to_id == current.id)
        )
    else:
        q = q.where(LeaveApplication.employee_id == current.id)

    if status: q = q.where(LeaveApplication.status == status)

    rows = (await db.execute(q.offset((page - 1) * page_size).limit(page_size))).scalars().all()
    return rows


@router.post("/applications", status_code=201)
async def apply_leave(
    data: LeaveApplyRequest,
    db: AsyncSession = Depends(get_db),
    current: Employee = Depends(get_current_employee),
):
    emp_id = data.employee_id or current.id
    delta = data.to_date - data.from_date
    total_days = 0.5 if data.half_day else sum(
        1 for i in range(delta.days + 1)
        if (data.from_date + timedelta(i)).weekday() < 5
    )
    app = LeaveApplication(
        employee_id=emp_id,
        leave_type_id=data.leave_type_id,
        from_date=data.from_date,
        to_date=data.to_date,
        half_day=data.half_day,
        half_day_date=data.half_day_date,
        total_leave_days=total_days,
        reason=data.reason,
        status=LeaveApplicationStatus.OPEN,
        posting_date=date.today(),
    )
    db.add(app)
    await db.flush()
    return app


@router.patch("/applications/{application_id}")
async def update_leave_status(
    application_id: UUID,
    data: LeaveStatusUpdate,
    db: AsyncSession = Depends(get_db),
    current: Employee = Depends(get_current_employee),
):
    result = await db.execute(select(LeaveApplication).where(LeaveApplication.id == application_id))
    app = result.scalar_one_or_none()
    if not app: raise HTTPException(404, "Not found")
    if current.role not in [UserRole.HR_ADMIN, UserRole.SUPER_ADMIN, UserRole.MANAGER]:
        if app.leave_approver_id != current.id:
            raise HTTPException(403, "Not authorised to approve this leave")
    app.status = data.status
    if data.rejection_reason: app.rejection_reason = data.rejection_reason
    await db.flush()
    return app
