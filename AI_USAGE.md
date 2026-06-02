# AI Tool Usage

## Tools I Used

- ChatGPT

## What Helped Most

### Architecture Review

AI helped review the overall job queue architecture and evaluate multiple implementation approaches for:

- Job claiming
- Worker ownership
- Retry handling
- Scheduled execution
- Worker crash recovery
- State management

### Test Coverage

AI helped generate and refine test scenarios for:

- Job submission and retrieval
- Idempotency handling
- Job cancellation
- Health endpoint behavior
- Worker processing flows
- State transition validation

### Development Acceleration

AI significantly accelerated implementation by helping draft code structures, tests, API handlers, and design documentation, allowing more time to focus on correctness and architectural decisions.

---

## What I Had to Fix

### Worker Ownership and Recovery

Some AI-generated approaches focused primarily on lease expiration.

Through design review, additional attention was given to ownership renewal during processing.

The final implementation includes periodic heartbeat updates and lease renewal while a job is actively executing.

Without lease renewal, long-running jobs could be incorrectly recovered and executed more than once.

### Retry Strategy

Initial retry approaches were reviewed and refined.

The final implementation uses:

- Exponential backoff
- Configurable `max_attempts`
- Explicit transition to `FAILED` after retry exhaustion

This more closely reflects production-oriented retry behavior.

### Database Locking

AI-generated approaches were adjusted to align with PostgreSQL row-locking patterns such as:

```sql
FOR UPDATE SKIP LOCKED
```

which are more appropriate for multi-worker environments and reduce duplicate-claim risk.

---

## Architectural Review Contributions

During the design phase, AI-generated suggestions were repeatedly challenged and refined through architecture review and edge-case analysis.

Key review topics included:

- Timeout handling
- Duplicate execution risks
- Recovery safety
- Worker ownership semantics
- PostgreSQL as the source of truth
- Redis as an optimization layer
- Concurrency requirements
- State machine formalization
- Retry semantics
- Idempotency behavior
- Scheduling semantics
- Priority ordering
- Job lifecycle consistency

Several architectural decisions were adjusted after risk analysis and design review rather than being accepted directly from AI suggestions.

---

## What AI Struggled With

AI was helpful for implementation speed but less reliable when reasoning about distributed systems edge cases, especially:

- Worker crash recovery
- Lease ownership semantics
- Concurrent job claiming
- Duplicate execution prevention
- Database locking behavior
- Recovery race conditions
- Timeout interpretation
- Distributed failure scenarios

These areas required manual validation, architectural review, and additional testing.

---

## Lessons Learned

AI significantly accelerated implementation, testing, and documentation.

However, correctness in distributed systems still required manual reasoning about:

- Concurrency
- Ownership
- Retries
- Failure recovery
- State transitions
- Recovery safety

The most valuable use of AI during this assignment was accelerating implementation while preserving human review of architecture, trade-offs, and edge-case behavior.