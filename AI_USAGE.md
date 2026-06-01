# AI Tool Usage

## Tools I Used

- ChatGPT

## What Helped Most

### Architecture Review

AI helped review the job queue architecture and identify potential race conditions around worker ownership, retries, scheduling, and recovery.

### Test Coverage

AI helped generate and refine API test cases for:

- Job submission
- Idempotency
- Cancellation
- Health endpoint
- Retrieval endpoints

## What I Had to Fix

### Concurrency Concerns

AI suggestions were reviewed critically because concurrency-related code can appear correct while still allowing duplicate job execution.

The claim logic required additional consideration around row locking and worker coordination.

### Database Locking

AI-generated approaches were adjusted to align with PostgreSQL row-locking patterns such as:

```sql
FOR UPDATE SKIP LOCKED
```

which are more appropriate for multi-worker environments.

## What AI Struggled With

AI was helpful for implementation speed but less reliable when reasoning about distributed systems edge cases, especially:

- Worker crash recovery
- Concurrent job claiming
- Race conditions between workers
- Database locking semantics

These areas required manual validation and architectural review.