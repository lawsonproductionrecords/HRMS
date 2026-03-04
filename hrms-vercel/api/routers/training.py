from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from uuid import UUID
from typing import Optional
from pydantic import BaseModel
from datetime import datetime

from api.core.database import get_db
from api.core.auth import get_current_employee, require_hr_admin
from api.models.hr.employee import Employee
from api.models.expense.expense import (
    TrainingProgram, TrainingEvent, TrainingEventEmployee,
    TrainingResult, TrainingEventStatus
)

router = APIRouter(prefix="/training", tags=["Training"])


class ProgramCreate(BaseModel):
    name: str
    description: Optional[str] = None
    trainer: Optional[str] = None
    provider: Optional[str] = None


class EventCreate(BaseModel):
    program_id: UUID
    event_name: str
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    location: Optional[str] = None
    trainer: Optional[str] = None
    seats: Optional[int] = None
    is_mandatory: bool = False


class ResultCreate(BaseModel):
    event_id: UUID
    employee_id: UUID
    grade: Optional[str] = None
    score: Optional[float] = None
    feedback: Optional[str] = None
    is_pass: Optional[bool] = None


@router.get("/programs")
async def list_programs(db: AsyncSession = Depends(get_db), _: Employee = Depends(get_current_employee)):
    return (await db.execute(select(TrainingProgram).where(TrainingProgram.is_active == True))).scalars().all()


@router.post("/programs", status_code=201)
async def create_program(data: ProgramCreate, db: AsyncSession = Depends(get_db), _: Employee = Depends(require_hr_admin)):
    prog = TrainingProgram(**data.model_dump())
    db.add(prog)
    await db.flush()
    return prog


@router.get("/events")
async def list_events(
    program_id: Optional[UUID] = None,
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(get_current_employee),
):
    q = select(TrainingEvent).order_by(TrainingEvent.start_time.desc())
    if program_id: q = q.where(TrainingEvent.program_id == program_id)
    return (await db.execute(q)).scalars().all()


@router.post("/events", status_code=201)
async def create_event(data: EventCreate, db: AsyncSession = Depends(get_db), _: Employee = Depends(require_hr_admin)):
    event = TrainingEvent(**data.model_dump())
    db.add(event)
    await db.flush()
    return event


@router.post("/events/{event_id}/enroll", status_code=201)
async def enroll(event_id: UUID, db: AsyncSession = Depends(get_db), current: Employee = Depends(get_current_employee)):
    # Check not already enrolled
    existing = (await db.execute(
        select(TrainingEventEmployee).where(
            TrainingEventEmployee.event_id == event_id,
            TrainingEventEmployee.employee_id == current.id,
        )
    )).scalar_one_or_none()
    if existing: raise HTTPException(400, "Already enrolled")
    enroll = TrainingEventEmployee(event_id=event_id, employee_id=current.id)
    db.add(enroll)
    await db.flush()
    return enroll


@router.post("/results", status_code=201)
async def record_result(data: ResultCreate, db: AsyncSession = Depends(get_db), _: Employee = Depends(require_hr_admin)):
    result = TrainingResult(**data.model_dump())
    db.add(result)
    await db.flush()
    return result


@router.get("/my-training")
async def my_training(db: AsyncSession = Depends(get_db), current: Employee = Depends(get_current_employee)):
    enrolled = (await db.execute(
        select(TrainingEventEmployee).where(TrainingEventEmployee.employee_id == current.id)
    )).scalars().all()
    return enrolled
