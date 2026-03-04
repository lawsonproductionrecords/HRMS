from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from uuid import UUID
from datetime import date
from typing import Optional
from pydantic import BaseModel

from api.core.database import get_db
from api.core.auth import get_current_employee, require_hr_admin
from api.models.hr.employee import Employee, UserRole
from api.models.performance.appraisal import (
    Appraisal, AppraisalCycle, AppraisalStatus, Goal,
    KRA, AppraisalTemplate, EmployeePerformanceFeedback
)

router = APIRouter(prefix="/performance", tags=["Performance"])


class GoalCreate(BaseModel):
    appraisal_id: UUID
    title: str
    description: Optional[str] = None
    due_date: Optional[date] = None


class AppraisalCreate(BaseModel):
    employee_id: UUID
    cycle_id: UUID
    template_id: Optional[UUID] = None


class FeedbackCreate(BaseModel):
    appraisal_id: UUID
    feedback: Optional[str] = None
    total_score: Optional[float] = None


@router.get("/cycles")
async def list_cycles(db: AsyncSession = Depends(get_db), _: Employee = Depends(get_current_employee)):
    return (await db.execute(select(AppraisalCycle).order_by(AppraisalCycle.start_date.desc()))).scalars().all()


@router.get("/kras")
async def list_kras(db: AsyncSession = Depends(get_db), _: Employee = Depends(get_current_employee)):
    return (await db.execute(select(KRA))).scalars().all()


@router.get("/appraisals")
async def list_appraisals(
    employee_id: Optional[UUID] = None,
    cycle_id: Optional[UUID] = None,
    db: AsyncSession = Depends(get_db),
    current: Employee = Depends(get_current_employee),
):
    q = select(Appraisal).order_by(Appraisal.created_at.desc())
    if current.role not in [UserRole.HR_ADMIN, UserRole.SUPER_ADMIN]:
        q = q.where(Appraisal.employee_id == current.id)
    elif employee_id:
        q = q.where(Appraisal.employee_id == employee_id)
    if cycle_id:
        q = q.where(Appraisal.cycle_id == cycle_id)
    return (await db.execute(q)).scalars().all()


@router.post("/appraisals", status_code=201)
async def create_appraisal(data: AppraisalCreate, db: AsyncSession = Depends(get_db), _: Employee = Depends(require_hr_admin)):
    ap = Appraisal(**data.model_dump(), status=AppraisalStatus.DRAFT)
    db.add(ap)
    await db.flush()
    return ap


@router.patch("/appraisals/{appraisal_id}/status")
async def update_appraisal_status(
    appraisal_id: UUID, status: AppraisalStatus,
    db: AsyncSession = Depends(get_db), _: Employee = Depends(require_hr_admin),
):
    ap = (await db.execute(select(Appraisal).where(Appraisal.id == appraisal_id))).scalar_one_or_none()
    if not ap: raise HTTPException(404, "Appraisal not found")
    ap.status = status
    await db.flush()
    return ap


@router.get("/goals")
async def list_goals(
    appraisal_id: Optional[UUID] = None,
    db: AsyncSession = Depends(get_db),
    current: Employee = Depends(get_current_employee),
):
    q = select(Goal).where(Goal.employee_id == current.id)
    if appraisal_id: q = q.where(Goal.appraisal_id == appraisal_id)
    return (await db.execute(q)).scalars().all()


@router.post("/goals", status_code=201)
async def create_goal(data: GoalCreate, db: AsyncSession = Depends(get_db), current: Employee = Depends(get_current_employee)):
    goal = Goal(**data.model_dump(), employee_id=current.id)
    db.add(goal)
    await db.flush()
    return goal


@router.patch("/goals/{goal_id}/progress")
async def update_progress(
    goal_id: UUID, progress: float,
    db: AsyncSession = Depends(get_db), current: Employee = Depends(get_current_employee),
):
    goal = (await db.execute(select(Goal).where(Goal.id == goal_id))).scalar_one_or_none()
    if not goal: raise HTTPException(404, "Goal not found")
    if goal.employee_id != current.id: raise HTTPException(403, "Cannot update another's goal")
    goal.progress = min(100, max(0, progress))
    if goal.progress == 100: goal.status = "Completed"
    await db.flush()
    return goal


@router.post("/feedback", status_code=201)
async def submit_feedback(data: FeedbackCreate, db: AsyncSession = Depends(get_db), current: Employee = Depends(get_current_employee)):
    fb = EmployeePerformanceFeedback(**data.model_dump(), reviewer_id=current.id, is_submitted=True)
    db.add(fb)
    await db.flush()
    return fb
