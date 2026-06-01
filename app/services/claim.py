from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Job


async def claim_next_job(
    db: AsyncSession,
    worker_id: str,
    lease_seconds: int = 60,
) -> Job | None:
    now = datetime.utcnow()

    result = await db.execute(
        select(Job)
        .where(Job.status == "PENDING")
        .where(Job.next_run_at <= now)
        .order_by(Job.priority.desc(), Job.created_at.asc())
        .with_for_update(skip_locked=True)
        .limit(1)
    )

    job = result.scalar_one_or_none()

    if job is None:
        return None

    job.status = "PROCESSING"
    job.attempts += 1
    job.locked_by = worker_id
    job.locked_until = now + timedelta(seconds=lease_seconds)
    job.heartbeat_at = now
    job.updated_at = now

    if job.started_at is None:
        job.started_at = now

    await db.commit()
    await db.refresh(job)

    return job