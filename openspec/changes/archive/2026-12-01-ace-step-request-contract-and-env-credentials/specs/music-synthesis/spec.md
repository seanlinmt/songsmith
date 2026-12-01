## MODIFIED Requirements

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
