# styles-library Specification

## Purpose

Defines the style catalog and saved-style management: a curated list of preset styles mirroring Suno's recommended styles, and a SQLite-backed set of user-saved styles with uniqueness enforcement. It fixes the preset shape, the save/delete behavior, and the recommendation payload.

## Requirements

### Requirement: Curated style presets
The system SHALL expose a curated list of style presets, each with a `name`, a `tags` list, and a rich `prompt` description, through `GET /api/styles` alongside the user's saved styles.

**ID**: REQ-styles-library-001
**Class**: io
**Verification**: `server/routes/styles.py`

#### Scenario: Presets and saved styles returned
- **WHEN** a client requests the styles endpoint
- **THEN** the response contains the curated presets and the saved styles list

#### Scenario: Presets are read-only - failure
- **WHEN** a client attempts to delete a curated preset by id
- **THEN** the endpoint returns `404` because only saved styles are deletable

### Requirement: Saved style creation
The system SHALL persist a user style with a non-empty name, `tags`, and `prompt`, SHALL reject an empty name with `400`, and SHALL reject a duplicate name (case-insensitive) with `409`.

**ID**: REQ-styles-library-002
**Class**: io
**Verification**: `server/routes/styles.py`

#### Scenario: Style is saved
- **WHEN** a valid new style is posted
- **THEN** it is stored and returned with an id and creation time

#### Scenario: Duplicate name is rejected - failure
- **WHEN** a style whose name matches an existing saved style (case-insensitive) is posted
- **THEN** the endpoint returns `409`

#### Scenario: Empty name is rejected - failure
- **WHEN** a style with a blank name is posted
- **THEN** the endpoint returns `400`

### Requirement: Saved style deletion
The system SHALL delete a saved style by id and SHALL return `404` for an unknown style.

**ID**: REQ-styles-library-003
**Class**: state
**Verification**: `server/routes/styles.py`

#### Scenario: Saved style removed
- **WHEN** an existing saved style is deleted
- **THEN** its row is removed and the endpoint returns success

#### Scenario: Deleting an unknown style - failure
- **WHEN** a non-existent style id is deleted
- **THEN** the endpoint returns `404`

## Constraints

- C4 — Style payloads follow the project's JSON contract (`name`, `tags`, `prompt`).
- C6 — Saved styles are stored in the SQLite `styles` table (raw sqlite3, WAL mode).

## Known Gaps

- The curated list is static; it is not configurable at runtime.
