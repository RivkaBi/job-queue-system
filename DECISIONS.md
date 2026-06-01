# Design Decisions

## 1. Job Pickup Strategy

### Approach chosen

Database-driven job claiming with row locking.

Workers claim jobs from the database ordered by:

- Priority DESC
- Created At ASC

The claim operation updates the job state from `PENDING` to `PROCESSING` and assigns ownership using:

- locked_by
- locked_until
- heartbeat_at

The implementation includes:

```sql
FOR UPDATE SKIP LOCKED
```

for PostgreSQL compatibility.

### Why

This prevents multiple workers from processing the same job simultaneously and keeps PostgreSQL as the source of truth.

### Trade-offs

Advantages:

- Simple architecture
- Strong consistency
- Easy recovery implementation
- Supports multiple workers

Disadvantages:

- Requires database locking
- Higher database load compared to queue-only solutions

---

## 2. Worker Crash Recovery

### Approach chosen

Lease-based ownership.

Each claimed job receives:

- locked_by
- locked_until

If a worker crashes and the lease expires, the recovery process detects the stale job and either:

- retries it
- marks it as failed when max attempts are reached

### Why

Jobs must never remain in `PROCESSING` forever.

### What happens if a worker crashes mid-job

1. Worker claims job.
2. Job enters `PROCESSING`.
3. Worker crashes.
4. Lease expires.
5. Recovery loop detects expiration.
6. Job is returned to execution flow or marked failed.

---

## 3. Priority Queue Implementation

### Approach chosen

Database ordering:

```sql
ORDER BY priority DESC, created_at ASC
```

### Why

Higher priority jobs should execute first while preserving FIFO ordering within the same priority level.

---

## 4. Retry Backoff Strategy

### Approach chosen

Fixed backoff schedule.

### Timing

- Attempt 1 failure → retry after 10 seconds
- Attempt 2 failure → retry after 30 seconds
- Attempt 3 failure → permanently FAILED

### Why

Simple, predictable, and sufficient for this assignment.

---

## 5. One Thing I Would Do Differently With More Time

If given more time I would:

- Complete PostgreSQL migration
- Add full Alembic migration workflow
- Add concurrency stress tests
- Add Redis wake-up optimization
- Add structured JSON logging
- Add production-ready Docker setup
- Replace naive UTC timestamps with timezone-aware UTC timestamps