from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from uuid import UUID
from datetime import date
from typing import Optional
from pydantic import BaseModel, EmailStr

from api.core.database import get_db
from api.core.auth import get_current_employee, require_hr_admin
from api.models.hr.employee import Employee
from api.models.recruitment.recruitment import (
    JobOpening, JobApplicant, Interview, InterviewFeedback,
    JobOffer, ApplicantStatus, JobStatus, InterviewStatus
)

router = APIRouter(prefix="/recruitment", tags=["Recruitment"])


class JobCreate(BaseModel):
    job_title: str
    department_id: Optional[UUID] = None
    designation_id: Optional[UUID] = None
    vacancies: int = 1
    description: Optional[str] = None
    location: Optional[str] = None
    lower_salary: Optional[float] = None
    upper_salary: Optional[float] = None
    closes_on: Optional[date] = None


class ApplicantCreate(BaseModel):
    applicant_name: str
    email: EmailStr
    phone: Optional[str] = None
    job_opening_id: UUID
    source: Optional[str] = None
    cover_letter: Optional[str] = None
    resume_link: Optional[str] = None


class InterviewCreate(BaseModel):
    applicant_id: UUID
    job_opening_id: UUID
    scheduled_on: Optional[date] = None
    interview_round_id: Optional[UUID] = None


class FeedbackCreate(BaseModel):
    result: Optional[str] = None
    rating: Optional[float] = None
    feedback: Optional[str] = None


@router.get("/jobs")
async def list_jobs(
    status: Optional[JobStatus] = None,
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(get_current_employee),
):
    q = select(JobOpening).order_by(JobOpening.created_at.desc())
    if status: q = q.where(JobOpening.status == status)
    return (await db.execute(q)).scalars().all()


@router.post("/jobs", status_code=201)
async def create_job(data: JobCreate, db: AsyncSession = Depends(get_db), _: Employee = Depends(require_hr_admin)):
    job = JobOpening(**data.model_dump(), posted_on=date.today())
    db.add(job)
    await db.flush()
    return job


@router.patch("/jobs/{job_id}")
async def update_job(job_id: UUID, data: JobCreate, db: AsyncSession = Depends(get_db), _: Employee = Depends(require_hr_admin)):
    job = (await db.execute(select(JobOpening).where(JobOpening.id == job_id))).scalar_one_or_none()
    if not job: raise HTTPException(404, "Job not found")
    for k, v in data.model_dump(exclude_unset=True).items(): setattr(job, k, v)
    await db.flush()
    return job


@router.get("/applicants")
async def list_applicants(
    job_opening_id: Optional[UUID] = None,
    status: Optional[ApplicantStatus] = None,
    db: AsyncSession = Depends(get_db),
    _: Employee = Depends(require_hr_admin),
):
    q = select(JobApplicant).order_by(JobApplicant.created_at.desc())
    if job_opening_id: q = q.where(JobApplicant.job_opening_id == job_opening_id)
    if status: q = q.where(JobApplicant.status == status)
    return (await db.execute(q)).scalars().all()


@router.post("/applicants", status_code=201)
async def create_applicant(data: ApplicantCreate, db: AsyncSession = Depends(get_db), _: Employee = Depends(require_hr_admin)):
    app = JobApplicant(**data.model_dump())
    db.add(app)
    await db.flush()
    return app


@router.patch("/applicants/{applicant_id}/status")
async def update_status(applicant_id: UUID, status: ApplicantStatus, db: AsyncSession = Depends(get_db), _: Employee = Depends(require_hr_admin)):
    app = (await db.execute(select(JobApplicant).where(JobApplicant.id == applicant_id))).scalar_one_or_none()
    if not app: raise HTTPException(404, "Applicant not found")
    app.status = status
    await db.flush()
    return app


@router.post("/interviews", status_code=201)
async def create_interview(data: InterviewCreate, db: AsyncSession = Depends(get_db), _: Employee = Depends(require_hr_admin)):
    interview = Interview(**data.model_dump())
    db.add(interview)
    await db.flush()
    return interview


@router.patch("/interviews/{interview_id}/status")
async def update_interview(interview_id: UUID, status: InterviewStatus, db: AsyncSession = Depends(get_db), _: Employee = Depends(require_hr_admin)):
    iv = (await db.execute(select(Interview).where(Interview.id == interview_id))).scalar_one_or_none()
    if not iv: raise HTTPException(404, "Interview not found")
    iv.status = status
    await db.flush()
    return iv


@router.post("/interviews/{interview_id}/feedback", status_code=201)
async def submit_feedback(
    interview_id: UUID, data: FeedbackCreate,
    db: AsyncSession = Depends(get_db),
    current: Employee = Depends(get_current_employee),
):
    from api.models.recruitment.recruitment import InterviewFeedback
    fb = InterviewFeedback(interview_id=interview_id, interviewer_id=current.id, **data.model_dump())
    db.add(fb)
    await db.flush()
    return fb
