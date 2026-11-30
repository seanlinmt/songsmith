# song-generation Specification

## Purpose

Defines the end-to-end song creation pipeline: accepting a generation request, creating one to four independent variations with distinct seeds, and orchestrating lyrics, title, style expansion, music synthesis, and cover art through the persisted job queue. It fixes batch bounds, stage ordering, and how status and failures surface to the client.

## Requirements

### Requirement: Batched variation creation
The system SHALL accept `POST /api/songs` with a `prompt` and create between one and four song rows, each with its own random seed and a shared `job_group_id`, and SHALL enqueue a `generate` job per variation. A requested `batch_size` SHALL be clamped into the range 1..4.

**ID**: REQ-song-generation-001
**Class**: io
**Verification**: `server/routes/songs.py`

#### Scenario: Requested pair is created
- **WHEN** a client posts a valid prompt with `batch_size: 2`
- **THEN** two queued song rows with distinct seeds and one shared `job_group_id` are returned and two jobs are enqueued

#### Scenario: Batch size out of range - failure
- **WHEN** a client posts `batch_size: 0` or `batch_size: 9`
- **THEN** the batch is clamped to 1 or 4 respectively and no unbounded number of songs is created

### Requirement: Ordered generation pipeline
The system SHALL execute the generation pipeline in the order lyrics (when absent and not instrumental), title, style expansion, music synthesis, then cover art, updating job progress messages that match the client's stage keys (`writing lyrics`, `naming song`, `expanding style`, `generating music`, `generating cover art`).

**ID**: REQ-song-generation-002
**Class**: state
**Verification**: `server/queue.py`

#### Scenario: Full pipeline runs for a vocal request
- **WHEN** a queued `generate` job has no lyrics and is not instrumental
- **THEN** lyrics and title are produced first, style is expanded, music is synthesized, and cover art is attempted last

#### Scenario: Instrumental request skips lyric generation - failure
- **WHEN** the song is instrumental
- **THEN** the LLM lyric call is skipped and the pipeline proceeds to style expansion and music synthesis

### Requirement: Clip status vocabulary
The system SHALL expose a `suno_status` derived from the internal status using the mapping `queued`→`queued`, `running`→`streaming`, `done`→`complete`, `error`→`error`, while preserving the internal `status` field for backward compatibility.

**ID**: REQ-song-generation-003
**Class**: state
**Verification**: `server/routes/songs.py`

#### Scenario: Running song reports streaming
- **WHEN** a song's internal status is `running`
- **THEN** the public representation reports `suno_status: streaming`

#### Scenario: Unknown status falls through unchanged - failure
- **WHEN** a song carries a status not present in the mapping
- **THEN** `suno_status` echoes the unmapped internal value rather than raising

### Requirement: Pipeline failure propagation
The system SHALL record a failed pipeline step on both the job (`status: error`, message) and the owning song (`status: error`, error text), and SHALL keep the raw upstream error body so the cause is visible to the client.

**ID**: REQ-song-generation-004
**Class**: state
**Verification**: `server/queue.py`

#### Scenario: Generation error is persisted
- **WHEN** any pipeline step raises an exception
- **THEN** the job and song are marked `error` with the exception message and the worker remains available for other jobs

#### Scenario: Missing song row fails the job - failure
- **WHEN** a job references a song id that does not exist
- **THEN** the job fails with a "song not found" error rather than hanging

## Constraints

- C4 — `/api/songs` request fields use Suno's snake_case wire names.
- C6 — Generation runs on an in-process asyncio queue with SQLite-persisted jobs; cover art is best-effort and MUST NOT fail the audio job; a restart marks running jobs interrupted.

## Known Gaps

- No Python unit tests cover the pipeline; behavior is verified through the Playwright suite against a live server.
