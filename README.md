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

### At-Least-Once Execution

The system is designed with at-least-once execution semantics.

This means jobs are recoverable after worker crashes, but in rare failure scenarios a job may be executed more than once.

For production usage, job handlers should be designed to be idempotent whenever they trigger external side effects.

### Dead Letter Queue

A future production version would include a Dead Letter Queue for jobs that permanently fail after retry exhaustion.

This would improve debugging, replay workflows, and operational visibility.

### Recommended Metrics

Important production metrics would include:

- Queue depth
- Processing latency
- Retry rate
- Failure rate
- Worker heartbeat health
- Recovery events
- Job execution duration