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

for PostgreSQL compatibility and conditional updates to reduce duplicate-claim risk.

### Why

This prevents multiple workers from processing the same job simultaneously and keeps the database as the source of truth.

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
- heartbeat_at

Workers periodically renew ownership while processing by updating:

- heartbeat_at
- locked_until

This prevents long-running jobs from being incorrectly recovered while still actively executing.

If a worker crashes and the lease expires, the recovery process detects the stale job and either:

- retries it
- marks it as failed when max attempts are reached

### Why

Jobs must never remain in `PROCESSING` forever while also avoiding duplicate execution of healthy long-running jobs.

### What happens if a worker crashes mid-job

1. Worker claims job.
2. Job enters `PROCESSING`.
3. Worker periodically renews its lease.
4. Worker crashes.
5. Heartbeats stop.
6. Lease eventually expires.
7. Recovery loop detects expiration.
8. Job is returned to execution flow or marked failed.

---

## 2.1 Operational Assumptions

The recovery and ownership model relies on the following assumptions:

- Heartbeat renewal occurs more frequently than lease expiration.
- The current implementation renews ownership every 10 seconds with a 60 second lease duration.
- If a worker crashes before committing a transaction, the transaction is rolled back and the job remains claimable.
- If a worker crashes after committing `PROCESSING` ownership but before completion, lease expiration and recovery return the job to the execution flow.
- Recovery prioritizes availability and progress over exactly-once execution guarantees.
- External job handlers should be designed to be idempotent whenever they interact with external systems.

### Failure Scenarios Considered

#### Worker crashes before claiming

The job remains `PENDING` and is available for another worker.

#### Worker crashes after claiming

The job remains in `PROCESSING` until the lease expires. Recovery then returns it to the execution flow or marks it as permanently failed.

#### Worker crashes during execution

The lease eventually expires and recovery handles the job according to retry policy.

#### Worker crashes during completion

The outcome depends on the transaction boundary and may result in re-execution. This is one of the reasons the system explicitly adopts at-least-once execution semantics.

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

Exponential backoff with configurable maximum attempts.

### Timing

Delay is calculated using:

```text
delay = 10 * (2 ^ (attempts - 1))
```

Examples:

- Attempt 1 failure → retry after 10 seconds
- Attempt 2 failure → retry after 20 seconds
- Attempt 3 failure → retry after 40 seconds

Retries continue until `max_attempts` is reached.

After the final allowed attempt, the job is marked as `FAILED`.

### Why

Exponential backoff reduces pressure on external systems, avoids retry storms, and provides a more production-oriented retry strategy.

---

## 5. Explicit State Machine

### Approach chosen

All job state transitions are validated through a centralized state machine.

Supported transitions:

```text
SCHEDULED  -> PENDING, CANCELLED
PENDING    -> PROCESSING, CANCELLED
PROCESSING -> COMPLETED, FAILED
FAILED     -> PENDING
COMPLETED  -> terminal
CANCELLED  -> terminal
```

### Why

This prevents invalid state transitions and keeps workflow rules centralized and testable.

---

## 6. SQLite vs PostgreSQL

### Approach chosen

SQLite was used for development and testing speed.

The design targets PostgreSQL as the intended production database.

### Why

SQLite provides a lightweight setup for local development while PostgreSQL offers stronger concurrency guarantees and full support for row-level locking.

### Trade-offs

Advantages:

- Fast local setup
- No external dependencies

Disadvantages:

- Limited concurrency behavior compared to PostgreSQL
- Different locking semantics

---

## 7. Redis

### Approach chosen

Redis was intentionally not used as the source of truth.

The database remains authoritative for job state.

### Why

Keeping a single source of truth simplifies correctness and recovery.

Redis can later be added as an optimization layer for worker wake-up notifications.

---

## 8. Deferred Features

### Job Event Log

A dedicated `job_logs` table was considered for storing lifecycle events such as:

- Job created
- Job claimed
- Job retried
- Job failed
- Job completed

Due to time constraints, this feature was not implemented.

For a production system, an append-only audit log would improve debugging, observability, and operational analysis.

---

## 9. What I Would Do With More Time

- Complete PostgreSQL production deployment
- Add additional database migrations
- Add concurrency stress testing
- Add audit/event logging (`job_logs`)
- Add structured JSON logging
- Add monitoring and metrics integration
- Migrate all timestamps to timezone-aware UTC

---

## 10. Accepted Tradeoff: At-Least-Once Execution

This system intentionally provides at-least-once execution semantics.

Under certain failure scenarios, such as worker crashes, lease expiration races, or retry after partial external side effects, a job may be executed more than once.

The design prioritizes recovery, availability, and operational simplicity over exactly-once execution, which would require significantly more coordination and complexity.

In production, business operations triggered by jobs should therefore be implemented as idempotent whenever possible.

---

## 11. Future Improvement: Dead Letter Queue

In a production system, jobs that permanently fail after exhausting all retry attempts would be moved to a dedicated Dead Letter Queue (DLQ).

Benefits:

- Prevents repeated processing of poison messages
- Allows manual investigation and replay
- Improves operational visibility
- Separates transient failures from permanently problematic jobs

Due to time constraints, permanently failed jobs remain in the `FAILED` state and can be manually retried through the API.

---

## 12. Production Metrics

If this system were deployed to production, I would monitor:

- Queue depth
- Queue wait time
- Processing latency
- Job execution duration
- Successful completion rate
- Retry rate
- Failure rate
- Recovery events
- Worker heartbeat health
- Number of expired leases
- Jobs stuck in PROCESSING
- Dead-lettered jobs