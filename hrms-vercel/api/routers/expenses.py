from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from uuid import UUID
from datetime import date
from decimal import Decimal
from typing import Optional
from pydantic import BaseModel

from api.core.database import get_db
from api.core.auth import get_current_employee, require_hr_admin
from api.models.hr.employee import Employee, UserRole
from api.models.expense.expense import (
    ExpenseClaim, ExpenseClaimDetail, ExpenseClaimType, ExpenseClaimStatus
)

router = APIRouter(prefix="/expenses", tags=["Expense Claims"])


class ExpenseDetailIn(BaseModel):
    expense_type_id: UUID
    expense_date: date
    description: Optional[str] = None
    amount: Decimal
    receipt_url: Optional[str] = None


class ExpenseClaimCreate(BaseModel):
    expense_details: list[ExpenseDetailIn]
    remark: Optional[str] = None
    currency: str = "USD"


@router.get("/types")
async def expense_types(db: AsyncSession = Depends(get_db), _: Employee = Depends(get_current_employee)):
    return (await db.execute(select(ExpenseClaimType).where(ExpenseClaimType.is_active == True))).scalars().all()


@router.get("")
async def list_claims(
    status: Optional[ExpenseClaimStatus] = None,
    db: AsyncSession = Depends(get_db),
    current: Employee = Depends(get_current_employee),
):
    q = (select(ExpenseClaim)
         .options(selectinload(ExpenseClaim.expense_details))
         .order_by(ExpenseClaim.created_at.desc()))
    if current.role not in [UserRole.HR_ADMIN, UserRole.SUPER_ADMIN]:
        q = q.where(ExpenseClaim.employee_id == current.id)
    if status: q = q.where(ExpenseClaim.status == status)
    return (await db.execute(q)).scalars().all()


@router.post("", status_code=201)
async def submit_claim(
    data: ExpenseClaimCreate,
    db: AsyncSession = Depends(get_db),
    current: Employee = Depends(get_current_employee),
):
    total = sum(d.amount for d in data.expense_details)
    claim = ExpenseClaim(
        employee_id=current.id,
        total_claimed_amount=total,
        grand_total=total,
        remark=data.remark,
        currency=data.currency,
        status=ExpenseClaimStatus.PENDING,
        posting_date=date.today(),
    )
    db.add(claim)
    await db.flush()
    for item in data.expense_details:
        db.add(ExpenseClaimDetail(expense_claim_id=claim.id, **item.model_dump()))
    await db.flush()
    return claim


@router.get("/{claim_id}")
async def get_claim(claim_id: UUID, db: AsyncSession = Depends(get_db), current: Employee = Depends(get_current_employee)):
    claim = (await db.execute(
        select(ExpenseClaim)
        .options(selectinload(ExpenseClaim.expense_details))
        .where(ExpenseClaim.id == claim_id)
    )).scalar_one_or_none()
    if not claim: raise HTTPException(404, "Claim not found")
    if claim.employee_id != current.id and current.role not in [UserRole.HR_ADMIN, UserRole.SUPER_ADMIN]:
        raise HTTPException(403, "Access denied")
    return claim


@router.patch("/{claim_id}/approve")
async def approve_claim(
    claim_id: UUID,
    approved: bool,
    rejection_reason: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(require_hr_admin),
):
    claim = (await db.execute(select(ExpenseClaim).where(ExpenseClaim.id == claim_id))).scalar_one_or_none()
    if not claim: raise HTTPException(404, "Claim not found")
    claim.status = ExpenseClaimStatus.APPROVED if approved else ExpenseClaimStatus.REJECTED
    await db.flush()
    return claim
