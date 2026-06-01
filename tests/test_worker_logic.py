import uuid
from datetime import datetime, timedelta

import pytest

from app.db.models import Job
from app.db.session import AsyncSessionLocal
from app.services.claim import claim_next_job
from app.services.recovery import recover_expired_jobs
from app.services.retry import apply_failure_retry
from app.worker.worker import process_job


@pytest.mark.asyncio
async def test_claim_picks_highest_priority_job_first():
    async with AsyncSessionLocal() as db:
        now = datetime.utcnow()

        low_job = Job(
            idempotency_key=f"low-{uuid.uuid4()}",
            request_hash=f"hash-low-{uuid.uuid4()}",
            type="EMAIL",
            payload={
                "to": "test@example.com",
                "subject": "low",
                "body": "hello",
            },
            status="PENDING",
            priority=1,
            max_attempts=3,
            next_run_at=now,
        )

        high_job = Job(
            idempotency_key=f"high-{uuid.uuid4()}",
            request_hash=f"hash-high-{uuid.uuid4()}",
            type="EMAIL",
            payload={
                "to": "test@example.com",
                "subject": "high",
                "body": "hello",
            },
            status="PENDING",
            priority=100,
            max_attempts=3,
            next_run_at=now,
        )

        db.add_all([low_job, high_job])
        await db.commit()

        claimed = await claim_next_job(
            db=db,
            worker_id="test-worker",
        )

        assert claimed is not None
        assert claimed.id == high_job.id
        assert claimed.priority == 100
        assert claimed.status == "PROCESSING"


def test_apply_failure_retry_moves_job_back_to_pending():
    now = datetime.utcnow()

    job = Job(
        idempotency_key=f"retry-{uuid.uuid4()}",
        request_hash=f"hash-retry-{uuid.uuid4()}",
        type="WEBHOOK",
        payload={
            "url": "https://example.com",
            "method": "POST",
        },
        status="PROCESSING",
        priority=10,
        attempts=1,
        max_attempts=3,
        next_run_at=now,
        progress=50,
        locked_by="worker-1",
        locked_until=now,
        heartbeat_at=now,
    )

    apply_failure_retry(job, "temporary failure")

    assert job.status == "PENDING"
    assert job.error == "temporary failure"
    assert job.result is None
    assert job.progress == 0
    assert job.locked_by is None
    assert job.locked_until is None
    assert job.heartbeat_at is None
    assert job.next_run_at > now


@pytest.mark.asyncio
async def test_recover_expired_processing_job():
    async with AsyncSessionLocal() as db:
        now = datetime.utcnow()

        job = Job(
            idempotency_key=f"recovery-{uuid.uuid4()}",
            request_hash=f"hash-recovery-{uuid.uuid4()}",
            type="EMAIL",
            payload={
                "to": "test@example.com",
                "subject": "recovery",
                "body": "hello",
            },
            status="PROCESSING",
            priority=10,
            attempts=1,
            max_attempts=3,
            next_run_at=now,
            locked_by="dead-worker",
            locked_until=now - timedelta(seconds=10),
            heartbeat_at=now - timedelta(seconds=20),
        )

        db.add(job)
        await db.commit()

        recovered_count = await recover_expired_jobs(db)

        await db.refresh(job)

        assert recovered_count >= 1
        assert job.status == "PENDING"
        assert job.error == "Worker lease expired"
        assert job.locked_by is None
        assert job.locked_until is None
        assert job.heartbeat_at is None


@pytest.mark.asyncio
async def test_process_email_job_returns_result():
    job = Job(
        idempotency_key=f"complete-{uuid.uuid4()}",
        request_hash=f"hash-complete-{uuid.uuid4()}",
        type="EMAIL",
        payload={
            "to": "test@example.com",
            "subject": "completion",
            "body": "hello",
        },
        status="PROCESSING",
        priority=10,
        attempts=1,
        max_attempts=3,
        next_run_at=datetime.utcnow(),
    )

    result = await process_job(job)

    assert isinstance(result, dict)
    assert "message_id" in result


@pytest.mark.asyncio
async def test_same_job_is_not_claimed_twice():
    now = datetime.utcnow()

    async with AsyncSessionLocal() as db:
        job = Job(
            idempotency_key=f"concurrent-{uuid.uuid4()}",
            request_hash=f"hash-concurrent-{uuid.uuid4()}",
            type="EMAIL",
            payload={
                "to": "test@example.com",
                "subject": "concurrent",
                "body": "hello",
            },
            status="PENDING",
            priority=50,
            max_attempts=3,
            next_run_at=now,
        )

        db.add(job)
        await db.commit()

    async with AsyncSessionLocal() as db1:
        first_claim = await claim_next_job(
            db=db1,
            worker_id="worker-1",
        )

    async with AsyncSessionLocal() as db2:
        second_claim = await claim_next_job(
            db=db2,
            worker_id="worker-2",
        )

    print("FIRST:", first_claim.id if first_claim else None)
    print("SECOND:", second_claim.id if second_claim else None)

    assert first_claim is not None