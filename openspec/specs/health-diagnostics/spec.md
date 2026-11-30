# health-diagnostics Specification

## Purpose

Defines operational visibility: backend health checks for LocalAI music, image, and LLM services, and an in-memory server log ring buffer with cursor-based polling and severity filtering for the debug panel. It fixes the health payload shape and log cursor semantics.

## Requirements

### Requirement: Backend health checks
The system SHALL expose `GET /api/health` returning per-service status for music/LocalAI, image, and LLM endpoints, SHALL probe each endpoint's `/v1/models`, and SHALL report an `up` boolean plus models or an error string for each.

**ID**: REQ-health-diagnostics-001
**Class**: io
**Verification**: `server/routes/health.py`

#### Scenario: Reachable backends report up
- **WHEN** the endpoints answer `/v1/models`
- **THEN** the health payload reports `up: true` and the model list for each service

#### Scenario: Unreachable backend reports error - failure
- **WHEN** a backend is unreachable
- **THEN** that service reports `up: false` with an error string while others still report independently

### Requirement: Log ring buffer and cursor polling
The system SHALL keep an in-memory log ring buffer of the last 5000 formatted lines with monotonic sequence numbers, SHALL expose `GET /api/logs` returning lines after a `since` cursor, and SHALL support severity filtering and a tail mode for `since=0`.

**ID**: REQ-health-diagnostics-002
**Class**: io
**Verification**: `server/logbuf.py`

#### Scenario: Cursor returns only newer lines
- **WHEN** a client polls with a `since` cursor
- **THEN** only lines with a higher sequence number are returned with the next cursor

#### Scenario: Tail request returns recent lines - failure
- **WHEN** `since=0` is requested
- **THEN** the last `limit` buffered lines are returned and the next cursor reflects the latest sequence

### Requirement: Log buffer clearing
The system SHALL expose `POST /api/logs/clear` to empty the ring buffer and SHALL return the number of cleared lines while preserving the sequence counter.

**ID**: REQ-health-diagnostics-003
**Class**: state
**Verification**: `server/logbuf.py`

#### Scenario: Buffer cleared
- **WHEN** the clear endpoint is called
- **THEN** buffered lines are emptied and the cleared count is returned

#### Scenario: Sequence continues after clear - failure
- **WHEN** new lines arrive after a clear
- **THEN** their sequence numbers continue increasing rather than resetting

## Constraints

- C6 — Health and logs expose local backend status; there is no auth layer.
- C2 — Health probes are short-timeout liveness checks, not generation calls.

## Known Gaps

- The log buffer is per-process and lost on restart.
