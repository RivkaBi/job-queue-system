# Job Queue System

A distributed background job processing system built with FastAPI, SQLAlchemy Async and dedicated Worker processes.

## Features

- Job submission
- Job status tracking
- Scheduled jobs
- Retry with exponential backoff
- Job cancellation
- Manual retry
- Worker crash recovery
- Lease-based worker ownership
- Periodic heartbeat renewal
- Idempotency support
- Priority-based execution
- Explicit job state machine
- Health endpoint with job statistics
- Multiple job types
- Graceful worker shutdown
- Structured worker logging
- Alembic migration setup

---

## Supported Job Types

### EMAIL

Simulates email delivery.

### WEBHOOK

Simulates external webhook invocation.

### REPORT

Simulates report generation.

### BATCH

Processes multiple items while tracking progress.

---

## Architecture

### Components

- API Service (FastAPI)
- Database (SQLite for development, PostgreSQL-ready design)
- Worker Process(es)
- Scheduler
- Recovery Loop

### High-Level Flow

```text
Client
  |
  v
API
  |
  v
Database (Source of Truth)
  |
  +--> Scheduler
  |
  +--> Recovery
  |
  +--> Worker(s)
          |
          v
       Results
```

The database acts as the authoritative source of truth for all job state, ownership, retries, scheduling, and recovery decisions.

Workers claim jobs using database row locking and lease-based ownership to reduce duplicate processing risk in multi-worker environments.

---

## Running the Project

### Create Virtual Environment

```bash
python -m venv .venv
```

### Activate Environment

Windows:

```bash
.venv\Scripts\activate
```

Linux / macOS:

```bash
source .venv/bin/activate
```

### Install Dependencies

```bash
pip install -e .
```

### Run API

```bash
uvicorn app.main:app --reload
```

### Run Worker

```bash
python -m app.worker.worker
```

---

## Running with Docker

Start API and Worker services:

```bash
docker compose up --build
```

API:

```text
http://localhost:8000
```

Swagger UI:

```text
http://localhost:8000/docs
```

---

## Running Tests

```bash
python -m pytest
```

---

## Example Job Submission

### Request

```http
POST /jobs
```

```json
{
  "idempotency_key": "example-key",
  "type": "EMAIL",
  "payload": {
    "to": "test@example.com",
    "subject": "hello",
    "body": "world"
  },
  "priority": 10,
  "max_attempts": 3,
  "scheduled_at": null
}
```

### Example Response

```json
{
  "id": "job-id",
  "status": "PENDING"
}
```

---

## Health Check

### Request

```http
GET /health
```

### Example Response

```json
{
  "status": "ok",
  "total_jobs": 42,
  "jobs": {
    "SCHEDULED": 1,
    "PENDING": 3,
    "PROCESSING": 1,
    "COMPLETED": 34,
    "FAILED": 2,
    "CANCELLED": 1
  }
}
```

---

## Reliability Features

### Job Claiming

Workers claim jobs using:

```sql
FOR UPDATE SKIP LOCKED
```

combined with ownership metadata:

- locked_by
- locked_until
- heartbeat_at

### Worker Crash Recovery

Workers periodically renew ownership while processing.

If a worker crashes:

1. Heartbeats stop.
2. Lease expires.
3. Recovery process detects the stale job.
4. Job is returned for execution or marked failed after retry exhaustion.

### Retry Strategy

Retries use exponential backoff:

```text
delay = 10 * (2 ^ (attempts - 1))
```

Retry attempts continue until `max_attempts` is reached.

### Idempotency

Duplicate requests using the same idempotency key return the existing job instead of creating a new one.

---

## Current Status

### Implemented

- API endpoints
- Worker processing
- Retry logic with exponential backoff
- Lease-based worker ownership
- Periodic heartbeat renewal
- Recovery logic for expired worker leases
- Scheduling
- Idempotency
- Priority ordering
- Explicit job state machine validation
- Health metrics by job status
- Graceful worker shutdown
- Structured worker logging
- Alembic migration setup
- Dockerfile and docker-compose support
- Automated tests covering:
  - API endpoints
  - Scheduling
  - Retry flows
  - Recovery flows
  - State machine validation
  - Health endpoint
  - Priority ordering
  - Worker processing
  - Claim safety scenarios

### Planned Improvements

- PostgreSQL production deployment
- Additional production-grade Alembic migrations
- Extended concurrency testing
- Audit/event log table (`job_logs`)
- Monitoring and metrics integration
- Dead-letter queue support

---

## Production Considerations

The current implementation focuses on correctness, reliability, and recovery behavior while keeping the architecture intentionally simple.

The following sections describe operational and production-oriented considerations that would guide future evolution of the system.

---

## Observability

The worker emits logs for key lifecycle events, including:

- Worker startup and shutdown
- Job claim events
- Job completion
- Job failures with exception details
- Scheduled job promotion
- Recovery of expired leases
- Retry execution

These logs provide operational visibility and help diagnose worker, scheduling, and recovery issues in production environments.

---

## Operational Notes

### Lease Ownership

Workers use lease-based ownership to reduce duplicate processing risk.

Each claimed job receives:

- `locked_by`
- `locked_until`
- `heartbeat_at`

Workers periodically renew ownership while processing.

If a worker crashes and lease renewal stops, the recovery process can safely reclaim the job after lease expiration.

### Execution Guarantees

The system intentionally provides **at-least-once execution semantics**.

Under certain failure scenarios, a job may be executed more than once.

For production usage, handlers that trigger external side effects should be implemented as idempotent whenever possible.

### Dead Letter Queue

A future production version would include a Dead Letter Queue (DLQ) for jobs that permanently fail after retry exhaustion.

Benefits include:

- Isolation of poison messages
- Simplified operational debugging
- Replay capabilities
- Improved visibility into recurring failures

Due to time constraints, permanently failed jobs currently remain in the `FAILED` state and can be manually retried through the API.

### Recommended Metrics

Important production metrics would include:

- Queue depth
- Queue wait time
- Processing latency
- Job execution duration
- Successful completion rate
- Retry rate
- Failure rate
- Worker heartbeat health
- Recovery events
- Expired lease count