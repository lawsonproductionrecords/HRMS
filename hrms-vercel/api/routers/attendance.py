from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from uuid import UUID
from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel

from api.core.database import get_db
from api.core.auth import get_current_employee, require_hr_admin
from api.models.hr.employee import Employee, UserRole
from api.models.hr.attendance import EmployeeCheckin, CheckinType, Attendance, AttendanceStatus

router = APIRouter(prefix="/attendance", tags=["Attendance & Shifts"])


class CheckinRequest(BaseModel):
    log_type: CheckinType
    time: Optional[datetime] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    device_id: Optional[str] = None


@router.post("/checkin", status_code=201)
async def checkin(
    data: CheckinRequest,
    db: AsyncSession = Depends(get_db),
    current: Employee = Depends(get_current_employee),
):
    log = EmployeeCheckin(
        employee_id=current.id,
        log_type=data.log_type,
        time=data.time or datetime.utcnow(),
        latitude=data.latitude,
        longitude=data.longitude,
        device_id=data.device_id,
    )
    db.add(log)
    await db.flush()
    return log


@router.get("/my-attendance")
async def my_attendance(
    month: int = Query(default=date.today().month),
    year: int = Query(default=date.today().year),
    db: AsyncSession = Depends(get_db),
    current: Employee = Depends(get_current_employee),
):
    from calendar import monthrange
    start = date(year, month, 1)
    end   = date(year, month, monthrange(year, month)[1])
    result = await db.execute(
        select(Attendance).where(and_(
            Attendance.employee_id == current.id,
            Attendance.attendance_date >= start,
            Attendance.attendance_date <= end,
        )).order_by(Attendance.attendance_date)
    )
    return result.scalars().all()


@router.get("")
async def list_attendance(
    employee_id: Optional[UUID] = None,
    from_date: Optional[date] = None,
    to_date: Optional[date] = None,
    status: Optional[AttendanceStatus] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(require_hr_admin),
):
    q = select(Attendance).order_by(Attendance.attendance_date.desc())
    if employee_id: q = q.where(Attendance.employee_id == employee_id)
    if from_date:   q = q.where(Attendance.attendance_date >= from_date)
    if to_date:     q = q.where(Attendance.attendance_date <= to_date)
    if status:      q = q.where(Attendance.status == status)
    return (await db.execute(q.offset((page - 1) * page_size).limit(page_size))).scalars().all()


@router.get("/summary/{employee_id}")
async def attendance_summary(
    employee_id: UUID,
    month: int = Query(default=date.today().month),
    year: int = Query(default=date.today().year),
    db: AsyncSession = Depends(get_db),
    current: Employee = Depends(get_current_employee),
):
    if current.id != employee_id and current.role not in [UserRole.HR_ADMIN, UserRole.SUPER_ADMIN, UserRole.MANAGER]:
        raise HTTPException(403, "Access denied")
    from calendar import monthrange
    start = date(year, month, 1)
    end   = date(year, month, monthrange(year, month)[1])
    result = await db.execute(
        select(Attendance).where(and_(
            Attendance.employee_id == employee_id,
            Attendance.attendance_date >= start,
            Attendance.attendance_date <= end,
        ))
    )
    records = result.scalars().all()
    summary = {s.value: 0 for s in AttendanceStatus}
    for r in records:
        summary[r.status.value] += 1
    return {"month": month, "year": year, "summary": summary, "total_records": len(records)}
