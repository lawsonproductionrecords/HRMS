from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from uuid import UUID
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional
from pydantic import BaseModel

from api.core.database import get_db
from api.core.auth import get_current_employee, require_hr_admin
from api.models.hr.employee import Employee, UserRole
from api.models.payroll.payroll import (
    SalarySlip, SalaryStructure, SalaryStructureAssignment,
    SalaryStructureComponent, SalaryComponent, SalaryComponentType,
    PayrollEntry
)
from api.models.hr.attendance import Attendance, AttendanceStatus

router = APIRouter(prefix="/payroll", tags=["Payroll"])


class GenerateSlipRequest(BaseModel):
    employee_id: UUID
    start_date: date
    end_date: date
    payroll_entry_id: Optional[UUID] = None


async def _calculate_slip(db: AsyncSession, employee_id: UUID, start_date: date, end_date: date, payroll_entry_id=None) -> SalarySlip:
    # Get active salary structure assignment
    assign = (await db.execute(
        select(SalaryStructureAssignment)
        .where(SalaryStructureAssignment.employee_id == employee_id,
               SalaryStructureAssignment.from_date <= start_date,
               SalaryStructureAssignment.is_active == True)
        .order_by(SalaryStructureAssignment.from_date.desc())
        .limit(1)
    )).scalar_one_or_none()
    if not assign:
        raise HTTPException(400, f"No active salary structure for employee {employee_id}")

    base = Decimal(str(assign.base))
    total_days = (end_date - start_date).days + 1

    # Count absences
    absences = len((await db.execute(
        select(Attendance).where(
            Attendance.employee_id == employee_id,
            Attendance.attendance_date >= start_date,
            Attendance.attendance_date <= end_date,
            Attendance.status == AttendanceStatus.ABSENT,
        )
    )).scalars().all())
    payment_days = max(0, total_days - absences)

    struct = (await db.execute(select(SalaryStructure).where(SalaryStructure.id == assign.salary_structure_id))).scalar_one()
    components = (await db.execute(
        select(SalaryStructureComponent)
        .where(SalaryStructureComponent.salary_structure_id == struct.id)
        .order_by(SalaryStructureComponent.idx)
    )).scalars().all()

    earnings, deductions = [], []
    gross = Decimal("0")
    ctx = {"base": float(base), "payment_days": payment_days, "total_working_days": total_days}

    for sc in components:
        comp = (await db.execute(select(SalaryComponent).where(SalaryComponent.id == sc.salary_component_id))).scalar_one()
        formula = sc.formula or comp.formula
        override = sc.amount or comp.amount
        if formula:
            try:
                amount = Decimal(str(eval(formula, {"__builtins__": {}}, {k: float(v) for k, v in ctx.items()}))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            except Exception:
                continue
        elif override:
            amount = Decimal(str(override))
        else:
            continue
        if comp.depends_on_payment_days and total_days > 0:
            amount = (amount * payment_days / total_days).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        entry = {"component": comp.name, "amount": float(amount)}
        if comp.type == SalaryComponentType.EARNING:
            earnings.append(entry)
            gross += amount
            ctx["gross"] = float(gross)
        else:
            deductions.append(entry)

    total_ded = Decimal(str(sum(d["amount"] for d in deductions)))
    slip = SalarySlip(
        employee_id=employee_id, payroll_entry_id=payroll_entry_id,
        payroll_frequency=struct.payroll_frequency,
        start_date=start_date, end_date=end_date,
        total_working_days=total_days, payment_days=payment_days,
        gross_pay=gross, total_deduction=total_ded, net_pay=gross - total_ded,
        currency=struct.currency, earnings=earnings, deductions=deductions, status="Draft",
    )
    db.add(slip)
    await db.flush()
    return slip


@router.post("/generate-slip", status_code=201)
async def generate_slip(data: GenerateSlipRequest, db: AsyncSession = Depends(get_db), _: Employee = Depends(require_hr_admin)):
    return await _calculate_slip(db, data.employee_id, data.start_date, data.end_date, data.payroll_entry_id)


@router.get("/slips/me")
async def my_slips(db: AsyncSession = Depends(get_db), current: Employee = Depends(get_current_employee)):
    return (await db.execute(select(SalarySlip).where(SalarySlip.employee_id == current.id).order_by(SalarySlip.start_date.desc()))).scalars().all()


@router.get("/slips/{employee_id}")
async def employee_slips(employee_id: UUID, db: AsyncSession = Depends(get_db), _: Employee = Depends(require_hr_admin)):
    return (await db.execute(select(SalarySlip).where(SalarySlip.employee_id == employee_id).order_by(SalarySlip.start_date.desc()))).scalars().all()


@router.get("/structures")
async def list_structures(db: AsyncSession = Depends(get_db), _: Employee = Depends(require_hr_admin)):
    return (await db.execute(select(SalaryStructure).where(SalaryStructure.is_active == True))).scalars().all()
