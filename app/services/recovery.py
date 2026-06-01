from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Job
from app.services.retry import apply_failure_retry


async def recover_expired_jobs(db: AsyncSession) -> int:
    now = datetime.utcnow()

    result = await db.execute(
        select(Job)
        .where(Job.status == "PROCESSING")
        .where(Job.locked_until < now)
    )

    jobs = result.scalars().all()

    for job in jobs:
        apply_failure_retry(
            job,
            "Worker lease expired",
        )

    await db.commit()

    return len(jobs)