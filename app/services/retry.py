from datetime import datetime, timedelta

from app.db.models import Job


def apply_failure_retry(job: Job, error: str) -> None:
    now = datetime.utcnow()

    job.error = error
    job.result = None
    job.locked_by = None
    job.locked_until = None
    job.heartbeat_at = None

    if job.attempts == 1:
        job.status = "PENDING"
        job.next_run_at = now + timedelta(seconds=10)
        job.progress = 0

    elif job.attempts == 2:
        job.status = "PENDING"
        job.next_run_at = now + timedelta(seconds=30)
        job.progress = 0

    else:
        job.status = "FAILED"

    job.updated_at = now