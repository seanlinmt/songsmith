# music-synthesis Specification

## Purpose

Defines the ACE-Step music generation contract against LocalAI: the request shape, the raw-FLAC response handling, local master persistence, optional WAV transcoding and duration probing, and the bounded retry for fp16 NaN latents. It fixes the verified wire behavior that the rest of the pipeline depends on.

## Requirements

### Requirement: ACE-Step sound-generation request
The system SHALL call `POST {MUSIC_URL}/v1/sound-generation` with `model_id`, `caption`, and `duration_seconds`, matching LocalAI's `ElevenLabsSoundGenerationRequest` binding, SHALL include `lyrics` only when the song is not instrumental, and SHALL NOT rely on fields that schema ignores (`model`, `prompt`, `seed`, `negative_prompt`). Because the schema exposes no negative-prompt channel, supplied negative tags SHALL be folded into `caption` rather than dropped.

**ID**: REQ-music-synthesis-001
**Class**: io
**Verification**: `server/music.py`

#### Scenario: Vocal request includes lyrics
- **WHEN** a non-instrumental song is generated
- **THEN** the request body carries `model_id`, the style text in `caption`, `duration_seconds`, and the tagged lyrics in `lyrics`

#### Scenario: Instrumental request omits lyrics - failure
- **WHEN** the song is instrumental
- **THEN** the `lyrics` key is omitted entirely rather than sent empty

#### Scenario: Negative tags reach the style channel
- **WHEN** the song carries negative tags
- **THEN** they appear in `caption` as an "avoid …" clause, since the schema has no negative-prompt field

#### Scenario: Style and model survive the wire binding - failure
- **WHEN** the request is sent with `model` or `prompt` instead of `model_id` or `caption`
- **THEN** the backend ignores the model selection and discards the style, so the app MUST use `model_id` and `caption`

### Requirement: FLAC master handling and transcoding
The system SHALL treat a successful response as raw audio, SHALL save FLAC bytes to `data/audio/<song_id>.flac` as the master, SHALL transcode to WAV when `ffmpeg` is on PATH, and SHALL prefer the WAV as the served `audio_path`. When `ffmpeg` is unavailable the FLAC master SHALL be served instead.

**ID**: REQ-music-synthesis-002
**Class**: io
**Verification**: `server/music.py`

#### Scenario: FLAC is transcoded for playback
- **WHEN** ACE-Step returns FLAC bytes and `ffmpeg` is available
- **THEN** the master FLAC is kept and a WAV copy is produced and recorded as `audio_path`

#### Scenario: Missing ffmpeg degrades gracefully - failure
- **WHEN** `ffmpeg` is not on PATH
- **THEN** the FLAC master is retained and served as the audio file without failing the job

#### Scenario: Upstream error surfaces the body - failure
- **WHEN** the endpoint returns HTTP 400 or 500
- **THEN** the job fails with an error message that includes the upstream status and response body

### Requirement: Duration probing
The system SHALL probe the produced file with `ffprobe` to record the real duration and SHALL warn when the produced duration deviates from the request by more than five seconds. When `ffprobe` is unavailable the probed duration SHALL be absent rather than fabricated.

**ID**: REQ-music-synthesis-003
**Class**: io
**Verification**: `server/music.py`

#### Scenario: Duration is measured
- **WHEN** a generated audio file exists and `ffprobe` is available
- **THEN** the measured duration is stored on the song row

#### Scenario: ffprobe failure leaves duration unknown - failure
- **WHEN** `ffprobe` is missing or fails
- **THEN** the duration is reported as unknown and the job still completes

### Requirement: Bounded NaN-latent retry
The system SHALL retry a `500` response containing "NaN"/"nan" at most once, relying on the backend's `seed=-1` random sampling rather than resending an explicit seed, and SHALL NOT loop indefinitely. If the retry still fails the error SHALL be raised.

**ID**: REQ-music-synthesis-004
**Class**: io
**Verification**: `server/music.py`

#### Scenario: NaN response is retried once
- **WHEN** the endpoint returns 500 with a NaN-latent body
- **THEN** one retry is attempted before any error is raised

#### Scenario: Persistent NaN fails the job - failure
- **WHEN** the retried request still returns an error
- **THEN** the job fails with the upstream error body instead of retrying further

## Constraints

- C1 — `/v1/sound-generation` returns raw FLAC, not WAV; instrumental omits `lyrics`; duration via `ffprobe`; transcoding via `ffmpeg`; stdlib `wave` is forbidden.
- C2 — The 900 s generation timeout is intentional and MUST NOT be shortened.
- C5 — Extend reuses this request shape for full-clip re-extension.

## Known Gaps

- The fp16 NaN rate is a server-side condition; the client only mitigates with one retry.
