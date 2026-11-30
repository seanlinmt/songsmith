# creative-utilities Specification

## Purpose

Defines the LLM-backed creative helper endpoints used by the creation form outside the job pipeline: standalone lyric writing, prompt enhancement, title suggestion, and style expansion. It fixes their request/response shape and their error behavior (502 on LLM failure, tolerant empty title).

## Requirements

### Requirement: Standalone lyric writing
The system SHALL expose `POST /api/lyrics` returning generated lyrics for a prompt and tags, and SHALL return `502` when the LLM is unavailable or returns empty lyrics.

**ID**: REQ-creative-utilities-001
**Class**: io
**Verification**: `server/routes/settings.py`

#### Scenario: Lyrics returned for a prompt
- **WHEN** a valid prompt is posted
- **THEN** the endpoint returns the generated lyrics

#### Scenario: Empty or failed lyric generation - failure
- **WHEN** the LLM raises or returns no lyrics
- **THEN** the endpoint returns `502` with an explanatory message

### Requirement: Prompt enhancement
The system SHALL expose `POST /api/enhance-prompt` expanding a short description into a richer music-model prompt, and SHALL return `502` on LLM failure or an empty result.

**ID**: REQ-creative-utilities-002
**Class**: io
**Verification**: `server/routes/settings.py`

#### Scenario: Prompt enhanced
- **WHEN** a short description is posted
- **THEN** the endpoint returns an expanded description

#### Scenario: Enhancement failure is a 502 - failure
- **WHEN** the LLM is unavailable or returns nothing
- **THEN** the endpoint returns `502`

### Requirement: Title suggestion
The system SHALL expose `POST /api/title` returning a suggested title, SHALL tolerate LLM failure by returning an empty title rather than an error, because the frontend treats empty as failure.

**ID**: REQ-creative-utilities-003
**Class**: io
**Verification**: `server/routes/settings.py`

#### Scenario: Title suggested
- **WHEN** a prompt and lyrics are posted
- **THEN** a short title is returned

#### Scenario: LLM failure yields empty title - failure
- **WHEN** title generation fails internally
- **THEN** the endpoint returns `{"title": ""}` instead of a 5xx

### Requirement: Style expansion endpoint
The system SHALL expose `POST /api/expand-style` returning an expanded `style` and an `avoid` negative-tag list for supplied tags.

**ID**: REQ-creative-utilities-004
**Class**: io
**Verification**: `server/routes/settings.py`

#### Scenario: Style and avoid lists returned
- **WHEN** a prompt and tags are posted
- **THEN** the response carries the expanded style and the avoid list

#### Scenario: Expansion falls back safely - failure
- **WHEN** the LLM expansion fails
- **THEN** the endpoint returns the joined tags as style with an empty avoid list rather than erroring

## Constraints

- C2 — LLM failures must stay distinguishable; endpoints surface them as 502 or empty title.
- C3 — LLM endpoint/model/key come from runtime settings.

## Known Gaps

- These endpoints do not record token usage on any song row (only the pipeline does).
