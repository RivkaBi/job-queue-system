import asyncio
import uuid
from datetime import datetime

from app.db.session import AsyncSessionLocal
from app.services.claim import claim_next_job
from app.services.recovery import recover_expired_jobs
from app.services.retry import apply_failure_retry
from app.services.scheduler import promote_scheduled_jobs
from app.worker.handlers.batch import handle_batch
from app.worker.handlers.email import handle_email
from app.worker.handlers.report import handle_report
from app.worker.handlers.webhook import handle_webhook


async def worker_loop():
    worker_id = str(uuid.uuid4())

    while True:
        async with AsyncSessionLocal() as db:
            promoted_count = await promote_scheduled_jobs(db)

            if promoted_count:
                print(f"promoted scheduled jobs count={promoted_count}")

            recovered_count = await recover_expired_jobs(db)

            if recovered_count:
                print(
                    f"recovered expired jobs count={recovered_count}"
                )

            job = await claim_next_job(
                db=db,
                worker_id=worker_id,
            )

            if job is None:
                await asyncio.sleep(2)
                continue

            print(
                f"claimed job id={job.id} "
                f"type={job.type} "
                f"attempt={job.attempts}"
            )

            try:
                if job.type == "EMAIL":
                    result = await handle_email(job.payload)

                elif job.type == "WEBHOOK":
                    result = await handle_webhook(job.payload)

                elif job.type == "REPORT":
                    result = await handle_report(job.payload)

                elif job.type == "BATCH":
                    result = await handle_batch(job.payload)

                else:
                    raise ValueError(
                        f"Unsupported job type: {job.type}"
                    )

                now = datetime.utcnow()

                job.status = "COMPLETED"
                job.result = result
                job.progress = 100
                job.completed_at = now
                job.updated_at = now
                job.locked_by = None
                job.locked_until = None
                job.heartbeat_at = None

            except Exception as exc:
                apply_failure_retry(job, str(exc))

            await db.commit()

        await asyncio.sleep(0.1)


if __name__ == "__main__":
    asyncio.run(worker_loop())