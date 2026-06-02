from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Job
from app.db.session import get_db

router = APIRouter(tags=["health"])

KNOWN_STATUSES = [
    "SCHEDULED",
    "PENDING",
    "PROCESSING",
    "COMPLETED",
    "FAILED",
    "CANCELLED",
]


@router.get("/health")
async def health(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Job.status, func.count(Job.id))
        .group_by(Job.status)
    )

    counts = {
        status: count
        for status, count in result.all()
    }

    jobs = {
        status: counts.get(status, 0)
        for status in KNOWN_STATUSES
    }

    total_jobs = sum(jobs.values())

    return {
        "status": "ok",
        "total_jobs": total_jobs,
        "jobs": jobs,
    }