import asyncio
import logging
import signal
import uuid
from datetime import datetime, timedelta

from sqlalchemy import update

from app.db.models import Job
from app.db.session import AsyncSessionLocal
from app.services.claim import claim_next_job
from app.services.recovery import recover_expired_jobs
from app.services.retry import apply_failure_retry
from app.services.scheduler import promote_scheduled_jobs
from app.worker.handlers.batch import handle_batch
from app.worker.handlers.email import handle_email
from app.worker.handlers.report import handle_report
from app.worker.handlers.webhook import handle_webhook


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)

logger = logging.getLogger(__name__)

shutdown_event = asyncio.Event()

HEARTBEAT_INTERVAL_SECONDS = 10
LEASE_SECONDS = 60


def request_shutdown():
    shutdown_event.set()


async def process_job(job):
    if job.type == "EMAIL":
        return await handle_email(job.payload)

    if job.type == "WEBHOOK":
        return await handle_webhook(job.payload)

    if job.type == "REPORT":
        return await handle_report(job.payload)

    if job.type == "BATCH":
        return await handle_batch(job.payload)

    raise ValueError(f"Unsupported job type: {job.type}")


async def heartbeat_job(job_id, worker_id):
    while not shutdown_event.is_set():
        await asyncio.sleep(HEARTBEAT_INTERVAL_SECONDS)

        now = datetime.utcnow()

        async with AsyncSessionLocal() as db:
            await db.execute(
                update(Job)
                .where(Job.id == job_id)
                .where(Job.status == "PROCESSING")
                .where(Job.locked_by == worker_id)
                .values(
                    heartbeat_at=now,
                    locked_until=now + timedelta(seconds=LEASE_SECONDS),
                    updated_at=now,
                )
            )
            await db.commit()


async def worker_loop():
    worker_id = str(uuid.uuid4())

    logger.info("worker started", extra={"worker_id": worker_id})

    while not shutdown_event.is_set():
        async with AsyncSessionLocal() as db:
            promoted_count = await promote_scheduled_jobs(db)
            if promoted_count:
                logger.info(
                    "promoted scheduled jobs",
                    extra={
                        "worker_id": worker_id,
                        "count": promoted_count,
                    },
                )

            recovered_count = await recover_expired_jobs(db)
            if recovered_count:
                logger.info(
                    "recovered expired jobs",
                    extra={
                        "worker_id": worker_id,
                        "count": recovered_count,
                    },
                )

            job = await claim_next_job(
                db=db,
                worker_id=worker_id,
            )

            if job is None:
                try:
                    await asyncio.wait_for(
                        shutdown_event.wait(),
                        timeout=2,
                    )
                except asyncio.TimeoutError:
                    pass
                continue

            logger.info(
                "claimed job",
                extra={
                    "worker_id": worker_id,
                    "job_id": job.id,
                    "job_type": job.type,
                    "attempt": job.attempts,
                },
            )

            heartbeat_task = asyncio.create_task(
                heartbeat_job(job.id, worker_id)
            )

            try:
                result = await process_job(job)
                now = datetime.utcnow()

                job.status = "COMPLETED"
                job.result = result
                job.progress = 100
                job.completed_at = now
                job.updated_at = now
                job.locked_by = None
                job.locked_until = None
                job.heartbeat_at = None

                logger.info(
                    "completed job",
                    extra={
                        "worker_id": worker_id,
                        "job_id": job.id,
                    },
                )

            except Exception as exc:
                apply_failure_retry(job, str(exc))

                logger.exception(
                    "job failed",
                    extra={
                        "worker_id": worker_id,
                        "job_id": job.id,
                    },
                )

            finally:
                heartbeat_task.cancel()
                try:
                    await heartbeat_task
                except asyncio.CancelledError:
                    pass

            await db.commit()

        await asyncio.sleep(0.1)

    logger.info("worker stopped", extra={"worker_id": worker_id})


async def main():
    loop = asyncio.get_running_loop()

    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, request_shutdown)
        except NotImplementedError:
            pass

    await worker_loop()


if __name__ == "__main__":
    asyncio.run(main())