import hashlib
import json
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Job
from app.db.session import get_db
from app.schemas.jobs import (
    JobCreate,
    JobResponse,
    JobSummaryResponse,
)
from app.services.state_machine import validate_transition

router = APIRouter(prefix="/jobs", tags=["jobs"])


def build_request_hash(data: JobCreate) -> str:
    raw = data.model_dump(mode="json")
    encoded = json.dumps(raw, sort_keys=True).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


@router.post("", response_model=JobResponse)
async def create_job(
    data: JobCreate,
    db: AsyncSession = Depends(get_db),
):
    request_hash = build_request_hash(data)

    existing_result = await db.execute(
        select(Job).where(Job.idempotency_key == data.idempotency_key)
    )
    existing_job = existing_result.scalar_one_or_none()

    if existing_job is not None:
        if existing_job.request_hash != request_hash:
            raise HTTPException(
                status_code=409,
                detail="Idempotency key already used with different request",
            )

        return existing_job

    now = datetime.utcnow()

    status = (
        "SCHEDULED"
        if data.scheduled_at and data.scheduled_at > now
        else "PENDING"
    )

    next_run_at = (
        data.scheduled_at
        if data.scheduled_at and data.scheduled_at > now
        else now
    )

    job = Job(
        idempotency_key=data.idempotency_key,
        request_hash=request_hash,
        type=data.type,
        payload=data.payload,
        status=status,
        priority=data.priority,
        max_attempts=data.max_attempts,
        scheduled_at=data.scheduled_at,
        next_run_at=next_run_at,
    )

    db.add(job)

    await db.commit()
    await db.refresh(job)

    return job


@router.get("", response_model=list[JobSummaryResponse])
async def list_jobs(
    status: str | None = None,
    type: str | None = None,
    limit: int = 20,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
):
    query = select(Job)

    if status:
        query = query.where(Job.status == status)

    if type:
        query = query.where(Job.type == type)

    query = (
        query
        .order_by(Job.created_at.desc())
        .limit(limit)
        .offset(offset)
    )

    result = await db.execute(query)

    return result.scalars().all()


@router.get("/{job_id}", response_model=JobResponse)
async def get_job(
    job_id: str,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Job).where(Job.id == job_id)
    )

    job = result.scalar_one_or_none()

    if job is None:
        raise HTTPException(
            status_code=404,
            detail="Job not found",
        )

    return job


@router.post("/{job_id}/cancel", response_model=JobResponse)
async def cancel_job(
    job_id: str,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Job).where(Job.id == job_id)
    )

    job = result.scalar_one_or_none()

    if job is None:
        raise HTTPException(
            status_code=404,
            detail="Job not found",
        )

    try:
        validate_transition(job.status, "CANCELLED")
    except ValueError:
        raise HTTPException(
            status_code=409,
            detail="Only SCHEDULED or PENDING jobs can be cancelled",
        )

    job.status = "CANCELLED"
    job.updated_at = datetime.utcnow()

    await db.commit()
    await db.refresh(job)

    return job


@router.post("/{job_id}/retry", response_model=JobResponse)
async def retry_job(
    job_id: str,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Job).where(Job.id == job_id)
    )

    job = result.scalar_one_or_none()

    if job is None:
        raise HTTPException(
            status_code=404,
            detail="Job not found",
        )

    try:
        validate_transition(job.status, "PENDING")
    except ValueError:
        raise HTTPException(
            status_code=409,
            detail="Only FAILED jobs can be retried",
        )

    now = datetime.utcnow()

    job.status = "PENDING"
    job.attempts = 0
    job.error = None
    job.result = None
    job.progress = 0
    job.next_run_at = now
    job.updated_at = now

    await db.commit()
    await db.refresh(job)

    return job