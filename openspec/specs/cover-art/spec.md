# cover-art Specification

## Purpose

Defines album cover generation via LocalAI: how the image prompt is built from a condensed visual scene plus title and genre tags, how URL or base64 responses are saved to the covers directory, and the rule that cover failures never fail the audio job. It also covers the standalone cover-regeneration endpoint.

## Requirements

### Requirement: Cover image request
The system SHALL build a cover prompt from an LLM-condensed scene (or title/tags when no scene exists), SHALL call `POST {IMAGE_URL}/v1/images/generations` with the configured image model at 512x512, and SHALL save the returned image to `data/covers/<song_id>.png`.

**ID**: REQ-cover-art-001
**Class**: io
**Verification**: `server/image.py`

#### Scenario: Cover saved from URL response
- **WHEN** the image endpoint returns a `url` (absolute or relative)
- **THEN** the image is downloaded and written to the song's cover path

#### Scenario: Empty image response fails clearly - failure
- **WHEN** the response contains neither `b64_json` nor `url`, or an empty `data` list
- **THEN** cover generation raises a descriptive error

### Requirement: Best-effort cover in the pipeline
The system SHALL treat cover generation as best-effort: a failure SHALL be logged and SHALL NOT mark the song as failed, and the song SHALL retain its audio with no cover path.

**ID**: REQ-cover-art-002
**Class**: state
**Verification**: `server/queue.py`

#### Scenario: Audio completes without a cover
- **WHEN** cover generation raises during a generation job
- **THEN** the song remains `done` with its audio and an absent cover

#### Scenario: Cover failure is isolated - failure
- **WHEN** the image endpoint is unavailable
- **THEN** the exception is swallowed at the pipeline boundary and the job still completes

### Requirement: Standalone cover regeneration
The system SHALL expose `POST /api/songs/{id}/cover` to regenerate only the cover, SHALL leave audio and job state untouched, and SHALL return `502` when cover generation fails.

**ID**: REQ-cover-art-003
**Class**: io
**Verification**: `server/routes/songs.py`

#### Scenario: Cover regenerated in place
- **WHEN** cover regeneration succeeds for an existing song
- **THEN** the cover file is overwritten and the updated song is returned

#### Scenario: Cover regeneration failure is a 502 - failure
- **WHEN** the image call fails
- **THEN** the endpoint returns `502` and the existing audio is unaffected

## Constraints

- C6 — Cover generation is best-effort and MUST NOT fail the audio job; images are served from the local `/files` mount.
- C3 — Image endpoint, model, and API key come from runtime settings.

## Known Gaps

- Multi-size cover variants are not produced; a single 512x512 image is stored.
