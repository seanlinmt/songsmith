# job-queue Specification

## Purpose

Defines the persisted asynchronous job system: SQLite-backed job rows, an in-process asyncio worker pool with a fixed concurrency cap, polling-based claiming, progress reporting, restart semantics, and the job polling API. It fixes durability, concurrency, and interruption behavior that the generation pipeline relies on.

## Requirements

### Requirement: Persisted job queue with bounded workers
The system SHALL persist jobs in the `jobs` table, SHALL run an in-process asyncio worker pool capped at `MAX_CONCURRENCY = 2`, and SHALL claim queued jobs by polling the table every 0.5 seconds without exceeding the cap.

**ID**: REQ-job-queue-001
**Class**: state
**Verification**: `server/queue.py`

#### Scenario: Queued job is claimed
- **WHEN** a `queued` job exists and fewer than two jobs are running
- **THEN** a worker claims it, marks it `running`, and begins processing

#### Scenario: Concurrency cap is respected - failure
- **WHEN** two jobs are already running
- **THEN** no third job is claimed until one finishes

### Requirement: Restart interruption handling
The system SHALL, on startup, mark any job left in `running` state from a previous process as `error` with message `interrupted by restart`, and SHALL mark the owning songs accordingly, because there is no in-process resume.

**ID**: REQ-job-queue-002
**Class**: state
**Verification**: `server/queue.py`

#### Scenario: Stale running job is failed on boot
- **WHEN** the server starts with a job still marked `running`
- **THEN** that job and its song are marked `error` with the interruption message

#### Scenario: No stale jobs is a no-op - failure
- **WHEN** the server starts with no `running` jobs
- **THEN** no rows are modified

### Requirement: Job progress reporting
The system SHALL update job `progress`, `message`, and `updated_at` as pipeline stages advance, and SHALL expose jobs through `GET /api/jobs` (optionally filtered by `group`) and `GET /api/jobs/active` for queued/running jobs.

**ID**: REQ-job-queue-003
**Class**: io
**Verification**: `server/routes/jobs.py`

#### Scenario: Active jobs are listed
- **WHEN** a client requests `/api/jobs/active`
- **THEN** only queued and running jobs are returned in creation order

#### Scenario: Group filter narrows results - failure
- **WHEN** a client passes an unknown `group`
- **THEN** an empty list is returned rather than an error

## Constraints

- C6 — In-process asyncio worker pool, SQLite-backed jobs with WAL mode and per-call connections, no external broker, and no in-process resume (a restart interrupts running jobs).

## Known Gaps

- Job claiming is best-effort polling; there is no transactional claim lock beyond the in-memory `_running` set.
