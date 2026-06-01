from datetime import datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Job


async def claim_next_job(
    db: AsyncSession,
    worker_id: str,
    lease_seconds: int = 60,
) -> Job | None:
    now = datetime.utcnow()

    result = await db.execute(
        select(Job.id)
        .where(Job.status == "PENDING")
        .where(Job.next_run_at <= now)
        .order_by(Job.priority.desc(), Job.created_at.asc())
        .with_for_update(skip_locked=True)
        .limit(1)
    )

    job_id = result.scalar_one_or_none()

    if job_id is None:
        return None

    locked_until = now + timedelta(seconds=lease_seconds)

    update_result = await db.execute(
        update(Job)
        .where(Job.id == job_id)
        .where(Job.status == "PENDING")
        .values(
            status="PROCESSING",
            attempts=Job.attempts + 1,
            locked_by=worker_id,
            locked_until=locked_until,
            heartbeat_at=now,
            updated_at=now,
            started_at=now,
        )
    )

    if update_result.rowcount != 1:
        await db.rollback()
        return None

    await db.commit()

    claimed_result = await db.execute(
        select(Job).where(Job.id == job_id)
    )

    return claimed_result.scalar_one()