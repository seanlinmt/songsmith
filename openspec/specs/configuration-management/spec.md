# configuration-management Specification

## Purpose

Defines runtime service configuration: code defaults overlaid with persisted `data/settings.json` overrides, hot application via `PATCH /api/config`, per-service endpoints and API keys, the `supports_extend` capability gate, and the bootstrap-only `.env` boundary. It fixes the configuration precedence and validation rules.

## Requirements

### Requirement: Settings precedence and persistence
The system SHALL seed service configuration from code defaults, overlay values from `data/settings.json`, and persist `PATCH /api/config` changes atomically to that file, applying them to live module state without restart.

**ID**: REQ-configuration-management-001
**Class**: state
**Verification**: `server/config.py`

#### Scenario: Overrides apply live
- **WHEN** a valid `PATCH /api/config` updates the music model
- **THEN** the change is written to `settings.json` and takes effect for subsequent generations without restart

#### Scenario: Missing or corrupt settings file falls back - failure
- **WHEN** `settings.json` is absent or contains invalid JSON
- **THEN** code defaults are used and the server still boots

### Requirement: Endpoint validation
The system SHALL reject a service URL that does not start with `http://` or `https://` with `422`, and SHALL strip trailing slashes from accepted URLs.

**ID**: REQ-configuration-management-002
**Class**: io
**Verification**: `server/routes/health.py`

#### Scenario: Valid URL accepted
- **WHEN** a `PATCH /api/config` supplies an `https://` endpoint
- **THEN** it is stored without a trailing slash

#### Scenario: Invalid URL rejected - failure
- **WHEN** an endpoint value lacks an `http`/`https` scheme
- **THEN** the endpoint returns `422` and no change is persisted

### Requirement: Per-service endpoint and key fallback
The system SHALL allow per-service music/image endpoints and API keys, SHALL fall back per-service endpoints to the shared LocalAI URL when unset, and SHALL fall back music/image keys to the shared LocalAI key when unset.

**ID**: REQ-configuration-management-003
**Class**: state
**Verification**: `server/config.py`

#### Scenario: Music endpoint inherits shared URL
- **WHEN** `music_url` is unset but `localai_url` is set
- **THEN** the music endpoint uses the shared LocalAI URL

#### Scenario: Explicit per-service override wins - failure
- **WHEN** `music_url` is set distinctly from `localai_url`
- **THEN** the explicit music endpoint is used instead of the shared URL

### Requirement: Extend capability gate
The system SHALL report `supports_extend` as the explicit override when present in settings, otherwise as true only when `MUSIC_MODEL == "ace-step-turbo"`.

**ID**: REQ-configuration-management-004
**Class**: state
**Verification**: `server/config.py`

#### Scenario: Default model supports extend
- **WHEN** no override is set and the music model is `ace-step-turbo`
- **THEN** `supports_extend()` returns true

#### Scenario: Non-default model without override - failure
- **WHEN** the music model differs from `ace-step-turbo` and no override is set
- **THEN** `supports_extend()` returns false

### Requirement: Bootstrap-only environment boundary
The system SHALL read only `HOST`, `PORT`, and `DATA_DIR` from the environment for process bootstrap, and SHALL NOT require service endpoints, models, or keys from `.env`.

**ID**: REQ-configuration-management-005
**Class**: state
**Verification**: `server/config.py`

#### Scenario: Boot without service env
- **WHEN** the server starts with only `HOST`/`PORT`/`DATA_DIR` set
- **THEN** it boots with code-default service configuration

#### Scenario: DATA_DIR is honored - failure
- **WHEN** `DATA_DIR` is set to a relative path
- **THEN** it is resolved against the project root and all data files use it

## Constraints

- C3 — Runtime service config lives in `data/settings.json`, hot-editable; `.env` is bootstrap only.
- C6 — API keys are stored in `settings.json`; there is no auth layer.

## Known Gaps

- API keys are returned in the config payload unmasked.
