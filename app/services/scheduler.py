from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Job


async def promote_scheduled_jobs(db: AsyncSession) -> int:
    now = datetime.utcnow()

    result = await db.execute(
        select(Job)
        .where(Job.status == "SCHEDULED")
        .where(Job.scheduled_at <= now)
    )

    jobs = result.scalars().all()

    for job in jobs:
        job.status = "PENDING"
        job.next_run_at = now
        job.updated_at = now

    await db.commit()

    return len(jobs)