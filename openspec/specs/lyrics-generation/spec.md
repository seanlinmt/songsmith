# lyrics-generation Specification

## Purpose

Defines the LLM-backed creative text stage: generating song lyrics and a title from a description, sizing lyrics to a requested runtime, expanding short style tags into a rich style plus negative tags, and condensing lyrics into a visual cover scene. It fixes prompt contracts, duration-based lyric sizing, fallback behavior, and the distinct busy/unreachable error vocabulary.

## Requirements

### Requirement: Lyrics and title generation
The system SHALL generate lyrics and a title from a song description, SHALL pass the song's style tags into the lyrics prompt, and SHALL instruct the model to emit `[Verse]`/`[Chorus]`-style section tags. A returned `Title:` line SHALL be split out from the lyrics body.

**ID**: REQ-lyrics-generation-001
**Class**: io
**Verification**: `server/llm.py`

#### Scenario: Genre-aware lyrics with title
- **WHEN** lyrics are generated for a song with style tags
- **THEN** the prompt includes the tags and the reply's `Title:` line is separated from the tagged lyric sections

#### Scenario: Empty lyrics raise a clear error - failure
- **WHEN** the model returns no lyrics body
- **THEN** generation raises an error stating lyrics were empty so the job can surface it

### Requirement: Duration-aware lyric sizing
The system SHALL append a runtime hint to the lyrics prompt when a target duration is supplied, estimating roughly one sung line per 4.5 seconds with a minimum of four lines, and SHALL omit the hint entirely when no duration is given.

**ID**: REQ-lyrics-generation-002
**Class**: io
**Verification**: `tests/test_lyrics_duration.py`

#### Scenario: Duration hint is included
- **WHEN** lyrics are generated with `duration_seconds=240`
- **THEN** the user prompt mentions the target runtime and a rough line count

#### Scenario: No duration means no hint - failure
- **WHEN** lyrics are generated without a duration
- **THEN** the prompt contains no runtime/line-count instruction

### Requirement: LLM failure vocabulary
The system SHALL distinguish an LLM timeout as "LLM busy: request timed out, try again shortly" from a connection failure as "LLM unreachable at <url>", so job errors are actionable.

**ID**: REQ-lyrics-generation-003
**Class**: io
**Verification**: `server/llm.py`

#### Scenario: Timeout is reported as busy
- **WHEN** the LLM request times out
- **THEN** the raised error states the LLM is busy rather than unreachable

#### Scenario: Connection failure is reported as unreachable - failure
- **WHEN** the LLM endpoint cannot be reached
- **THEN** the raised error names the unreachable endpoint URL

### Requirement: Style expansion with safe fallback
The system SHALL expand short style tags into a `Style:` description and an `Avoid:` negative-tag list, SHALL parse the reply case-insensitively, and SHALL fall back to the comma-joined tags with no negative tags when expansion fails or the reply cannot be parsed.

**ID**: REQ-lyrics-generation-004
**Class**: state
**Verification**: `server/llm.py`

#### Scenario: Tags are expanded
- **WHEN** a `Style:`/`Avoid:` reply is returned
- **THEN** the parsed style description and negative tags are returned for the music request

#### Scenario: Expansion failure falls back - failure
- **WHEN** the LLM call raises or the reply lacks a `Style:` line
- **THEN** the joined tags are returned with an empty negative-tag list and the job continues

### Requirement: Cover scene condensation
The system SHALL condense lyrics and description into a short visual scene description for the image model, and SHALL return no scene when both lyrics and description are absent or the call fails.

**ID**: REQ-lyrics-generation-005
**Class**: io
**Verification**: `server/llm.py`

#### Scenario: Scene is described
- **WHEN** lyrics or a description exist
- **THEN** a short visual scene description is returned for the cover prompt

#### Scenario: No input yields no scene - failure
- **WHEN** both lyrics and description are empty, or the LLM call fails
- **THEN** no scene is returned and the cover falls back to title/tags

## Constraints

- C2 — The 900 s LLM timeout is intentional; busy vs unreachable must stay distinct.
- C3 — The LLM endpoint and model come from runtime settings; the API key resolves settings.json → env/.env → default.
- C1 — Section tags emitted here are consumed by ACE-Step.

## Known Gaps

- Word-level lyric timing is approximated, not derived from the audio.
