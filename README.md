# Job Queue System

A distributed background job processing system built with FastAPI, SQLAlchemy Async and Worker processes.

## Features

- Job submission
- Job status tracking
- Scheduled jobs
- Retry with backoff
- Job cancellation
- Manual retry
- Worker crash recovery
- Idempotency support
- Priority-based execution
- Health endpoint
- Multiple job types
- Graceful worker shutdown
- Structured worker logging
- Alembic migration setup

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

Components:

- API Service (FastAPI)
- Database (SQLite during development)
- Worker Process
- Scheduler
- Recovery Loop

Flow:

Client -> API -> Database -> Worker -> Result

The database acts as the source of truth for job state.

---

## Running the Project

Create virtual environment:

```bash
python -m venv .venv
```

Activate:

```bash
.venv\Scripts\activate
```

Install dependencies:

```bash
pip install -e .
```

Run API:

```bash
uvicorn app.main:app --reload
```

Run Worker:

```bash
python -m app.worker.worker
```

---

## Running Tests

```bash
python -m pytest
```

---

## Example Job Submission

```http
POST /jobs
```

Request:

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

---

## Health Check

```http
GET /health
```

---

## Current Status

Implemented:

- API endpoints
- Worker processing
- Retry logic
- Recovery logic
- Scheduling
- Idempotency
- Priority ordering
- Health endpoint
- 13 automated tests covering API, scheduling, retry, recovery, priority and worker processing

Planned improvements:

- PostgreSQL migration
- Full Alembic workflow
- Docker deployment
- Additional concurrency testing