# persistence-data-model Specification

## Purpose

Defines the SQLite data model and access layer: the `songs`, `jobs`, and `styles` tables, additive column migrations, WAL-mode per-call connections, and the row-to-dict helpers that parse tags. It fixes schema fields, migration behavior, and file path conventions for audio and covers.

## Requirements

### Requirement: Database schema and initialization
The system SHALL create the `songs`, `jobs`, and `styles` tables with the documented columns on startup, SHALL enable WAL mode and foreign keys, and SHALL apply additive `ALTER TABLE` migrations for columns added after initial release while ignoring "column already exists" errors.

**ID**: REQ-persistence-data-model-001
**Class**: state
**Verification**: `server/db.py`

#### Scenario: Schema initialized on boot
- **WHEN** the app starts with a fresh data directory
- **THEN** the three tables and indexes exist and WAL mode is enabled

#### Scenario: Existing DB gains new columns - failure
- **WHEN** an older database lacks a later column
- **THEN** the migration adds it, and a repeated run ignores the duplicate-column error

### Requirement: Song row serialization
The system SHALL convert stored rows to dictionaries with `tags` and `negative_tags` JSON-decoded (defaulting to empty lists on parse failure) and `instrumental` coerced to a boolean.

**ID**: REQ-persistence-data-model-002
**Class**: pure
**Verification**: `server/db.py`

#### Scenario: Tags are decoded
- **WHEN** a stored song row with JSON tags is read
- **THEN** the returned dict carries parsed tag lists and a boolean `instrumental`

#### Scenario: Corrupt tag JSON degrades safely - failure
- **WHEN** a tag column holds invalid JSON
- **THEN** the helper returns an empty list instead of raising

### Requirement: Canonical media paths
The system SHALL resolve audio paths to `data/audio/<song_id>.wav` and cover paths to `data/covers/<song_id>.png` through helper functions, and SHALL create those directories on startup.

**ID**: REQ-persistence-data-model-003
**Class**: pure
**Verification**: `server/db.py`

#### Scenario: Media path helpers
- **WHEN** an audio or cover path is requested for a song id
- **THEN** the helper returns the documented path under the resolved data directory

#### Scenario: Directories created at boot - failure
- **WHEN** the app starts without the audio/covers directories
- **THEN** `ensure_dirs` creates them so writes do not fail

## Constraints

- C6 — Raw `sqlite3`, per-call connections, WAL mode, additive migrations only.
- C3 — The data directory is resolved from `DATA_DIR`/defaults, not hard-coded.

## Known Gaps

- There is no formal migration version table; migrations are best-effort column adds.
