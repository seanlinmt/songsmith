# web-studio-ui Specification

## Purpose

Defines the Svelte 5 single-page studio UI: navigation between Create, Library, and Settings views, the creation form with style chips and duration controls, live job progress stages, the song library and song modal with playback and editing, and the settings editor. It fixes the user-facing flows the Playwright suite exercises.

## Requirements

### Requirement: Application shell and navigation
The system SHALL render a single-page studio with a brand header and navigation between Create, Library, and Settings views, and SHALL switch views client-side without a full page reload.

**ID**: REQ-web-studio-ui-001
**Class**: ui
**Verification**: `tests/test_ui.py`

#### Scenario: Navigation switches views
- **WHEN** the user selects a navigation tab
- **THEN** the corresponding view is shown while the brand header remains visible

#### Scenario: Initial view is Create - failure
- **WHEN** the app loads
- **THEN** the Create view is the default and the prompt input is visible

### Requirement: Creation form
The system SHALL provide a prompt input, style chips/presets, a duration selector, an instrumental toggle, and a custom-lyrics toggle, and SHALL submit a generation request carrying the chosen style tags and parameters.

**ID**: REQ-web-studio-ui-002
**Class**: ui
**Verification**: `tests/test_ui.py`

#### Scenario: Generation submitted from the form
- **WHEN** the user enters a prompt and submits
- **THEN** a generation request is sent and progress tracking begins

#### Scenario: Empty prompt is not submitted - failure
- **WHEN** the user submits with an empty prompt
- **THEN** the form prevents submission or surfaces a validation message

### Requirement: Live progress display
The system SHALL display generation progress using stage labels derived from job messages (`writing lyrics`, `naming song`, `generating music`, `generating cover art`), SHALL poll job status, and SHALL show completed songs with playback.

**ID**: REQ-web-studio-ui-003
**Class**: ui
**Verification**: `frontend/src/lib/songs.js`

#### Scenario: Stage advances with job message
- **WHEN** a job reports a known stage message
- **THEN** the progress view highlights the matching stage

#### Scenario: Unknown stage falls back to progress fraction - failure
- **WHEN** a job message does not match a known stage
- **THEN** the stage is inferred from the numeric progress fraction instead of failing

### Requirement: Library and song modal
The system SHALL list generated songs with cover and audio preview, SHALL open a song modal with playback, lyrics, and actions (regenerate, extend, download MP3, delete, regenerate cover), and SHALL gate extend on the reported capability.

**ID**: REQ-web-studio-ui-004
**Class**: ui
**Verification**: `tests/test_ui.py`

#### Scenario: Song modal offers actions
- **WHEN** the user opens a song from the library
- **THEN** playback, lyrics, and available actions are shown

#### Scenario: Extend hidden when unsupported - failure
- **WHEN** the configuration reports `supports_extend: false`
- **THEN** the extend action is hidden or disabled

### Requirement: Settings editor
The system SHALL allow editing endpoints, models, API keys, and the extend override in the Settings view, SHALL persist them via `PATCH /api/config`, and SHALL surface validation errors.

**ID**: REQ-web-studio-ui-005
**Class**: ui
**Verification**: `tests/test_ui.py`

#### Scenario: Settings save applies
- **WHEN** the user saves valid settings
- **THEN** the values persist and are reflected in the UI

#### Scenario: Invalid endpoint shows an error - failure
- **WHEN** the user saves an endpoint without an http(s) scheme
- **THEN** the UI surfaces the validation error and does not silently drop the change

## Constraints

- C6 — The SPA is served at `/` last so `/api` and `/files` win, and there is no authentication layer.
- C4 — Client requests use the snake_case API contract.

## Known Gaps

- Accessibility is not systematically audited.
- Word-level lyric timing is approximated, not karaoke-synchronized.
