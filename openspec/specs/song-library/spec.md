# song-library Specification

## Purpose

Defines the song library and lifecycle management surface: listing and fetching songs, resolving variants, deleting songs with their files, regenerating a variation with a new seed, extending a parent clip when supported, editing lyrics with structured section parsing, and serving MP3 downloads. It fixes the public song representation and the extend gating rule.

## Requirements

### Requirement: Song listing and retrieval
The system SHALL list songs newest-first and fetch a song by id with a public representation that includes audio and cover URLs under `/files`, a cache-busting cover version, parsed tags and negative tags, and the `suno_status`. A missing song SHALL return `404`.

**ID**: REQ-song-library-001
**Class**: io
**Verification**: `server/routes/songs.py`

#### Scenario: Song is fetched with media URLs
- **WHEN** an existing song is requested
- **THEN** the response includes `audio_url`, `cover_url`, parsed tags, and `suno_status`

#### Scenario: Unknown song is a 404 - failure
- **WHEN** a non-existent song id is requested
- **THEN** the endpoint returns `404`

### Requirement: Variant resolution
The system SHALL expose `GET /api/songs/{id}/variants` returning the other songs sharing the same `job_group_id` or descending from the same parent, excluding the queried song.

**ID**: REQ-song-library-002
**Class**: io
**Verification**: `server/routes/songs.py`

#### Scenario: Sibling variations are listed
- **WHEN** a song that is part of a batch is queried for variants
- **THEN** its sibling variations are returned without including the queried song

#### Scenario: Unknown parent is a 404 - failure
- **WHEN** variants are requested for a non-existent song
- **THEN** the endpoint returns `404`

### Requirement: Deletion with file cleanup
The system SHALL delete a song and its jobs and SHALL remove associated audio (`wav`, `flac`, `mp3`) and cover files from the data directory, returning `404` for an unknown song.

**ID**: REQ-song-library-003
**Class**: state
**Verification**: `server/routes/songs.py`

#### Scenario: Song and files removed
- **WHEN** an existing song is deleted
- **THEN** its rows and media files are removed and the endpoint returns success

#### Scenario: Deleting an unknown song - failure
- **WHEN** a non-existent song id is deleted
- **THEN** the endpoint returns `404` and no files are touched

### Requirement: Regeneration with a new seed
The system SHALL create a new queued song derived from an existing song with a fresh seed, preserving its prompt, lyrics, tags, style fields, and duration unless overridden in the request.

**ID**: REQ-song-library-004
**Class**: state
**Verification**: `server/routes/songs.py`

#### Scenario: Regeneration preserves context
- **WHEN** regeneration is requested for an existing song without overrides
- **THEN** a new queued song inherits the source prompt, lyrics, and style and is enqueued for generation

#### Scenario: Regenerating an unknown song - failure
- **WHEN** regeneration targets a non-existent song
- **THEN** the endpoint returns `404`

### Requirement: Extend gated on model support
The system SHALL accept `POST /api/songs/{id}/extend` only when `supports_extend()` is true, SHALL create an `extended` child song referencing the parent, SHALL persist `continue_at`, and SHALL perform full-clip re-extension because `continue_at` is not yet sent to ACE-Step. When unsupported it SHALL return `400`.

**ID**: REQ-song-library-005
**Class**: io
**Verification**: `server/routes/songs.py`

#### Scenario: Extend creates a child clip
- **WHEN** extend is supported and requested for an existing song
- **THEN** an `extended` child referencing the parent is queued with the inherited prompt/lyrics

#### Scenario: Unsupported model rejects extend - failure
- **WHEN** `supports_extend()` is false
- **THEN** the endpoint returns `400` and no child song is created

### Requirement: Lyrics read, edit, and section parsing
The system SHALL expose `GET /api/songs/{id}/lyrics` returning raw lyrics plus parsed sections (known tags lowercased, unknown tags preserved, pre-header lines ignored) and `POST /api/songs/{id}/lyrics` to persist edited lyrics.

**ID**: REQ-song-library-006
**Class**: io
**Verification**: `server/routes/songs.py`

#### Scenario: Lyrics parsed into sections
- **WHEN** a song with tagged lyrics is fetched
- **THEN** the response includes a section list with normalized known tags and preserved unknown tags

#### Scenario: Lyrics update persists - failure
- **WHEN** edited lyrics are posted for an existing song
- **THEN** the stored lyrics are replaced and the updated song is returned; an unknown song returns `404`

### Requirement: MP3 download
The system SHALL serve `GET /api/songs/{id}/mp3`, transcoding the available WAV/FLAC source with `ffmpeg` to a cached MP3, and SHALL return `404` when no audio exists or `500` when transcoding fails.

**ID**: REQ-song-library-007
**Class**: io
**Verification**: `server/routes/songs.py`

#### Scenario: MP3 is produced and served
- **WHEN** an MP3 is requested for a song with audio and `ffmpeg` is available
- **THEN** the MP3 is transcoded, cached, and served as `audio/mpeg` with a title-derived filename

#### Scenario: No audio means 404 - failure
- **WHEN** a song has no audio file
- **THEN** the endpoint returns `404`

## Constraints

- C4 — The public song representation keeps the snake_case wire contract.
- C5 — Extend is gated on `supports_extend()`; `continue_at` is persisted but not yet sent to ACE-Step.
- C6 — Media are served from the local `/files` mount (no auth layer).

## Known Gaps

- Extend performs full-clip re-extension, not true audio splicing.
- Multi-size media variants are not produced.
