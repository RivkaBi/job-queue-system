from datetime import datetime, timedelta

from app.db.models import Job


BASE_RETRY_DELAY_SECONDS = 10
MAX_RETRY_DELAY_SECONDS = 300


def calculate_retry_delay_seconds(attempts: int) -> int:
    delay = BASE_RETRY_DELAY_SECONDS * (2 ** (attempts - 1))
    return min(delay, MAX_RETRY_DELAY_SECONDS)


def apply_failure_retry(job: Job, error: str) -> None:
    now = datetime.utcnow()

    job.error = error
    job.result = None
    job.locked_by = None
    job.locked_until = None
    job.heartbeat_at = None
    job.updated_at = now

    if job.attempts >= job.max_attempts:
        job.status = "FAILED"
        return

    job.status = "PENDING"
    job.next_run_at = now + timedelta(
        seconds=calculate_retry_delay_seconds(job.attempts)
    )
    job.progress = 0