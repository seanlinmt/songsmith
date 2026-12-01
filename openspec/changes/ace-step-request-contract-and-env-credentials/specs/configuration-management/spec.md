## MODIFIED Requirements

### Requirement: Bootstrap-only environment boundary
The system SHALL read only `HOST`, `PORT`, and `DATA_DIR` from the environment for process bootstrap, SHALL NOT require service endpoints or models from `.env`, and SHALL accept API keys from the gitignored project `.env`. Key resolution precedence SHALL be: an explicit `data/settings.json` value, then the process environment or `.env`, then empty. `.env` SHALL be loaded with `override=False` so real environment variables win, and `MUSIC_API_KEY`/`IMAGE_API_KEY` SHALL fall back to `LOCALAI_API_KEY` when unset.

**ID**: REQ-configuration-management-005
**Class**: state
**Verification**: `server/config.py`

#### Scenario: Boot without service env
- **WHEN** the server starts with only `HOST`/`PORT`/`DATA_DIR` set
- **THEN** it boots with code-default service configuration

#### Scenario: DATA_DIR is honored - failure
- **WHEN** `DATA_DIR` is set to a relative path
- **THEN** it is resolved against the project root and all data files use it

#### Scenario: API key from .env is used
- **WHEN** `.env` supplies `LOCALAI_API_KEY` and `data/settings.json` has no key
- **THEN** music and cover-art requests carry that key as a bearer token

#### Scenario: Settings-page key wins over .env - failure
- **WHEN** `data/settings.json` holds an explicit `llm_api_key`
- **THEN** that value is used instead of the `.env` value

#### Scenario: Real environment overrides .env - failure
- **WHEN** `LLM_API_KEY` is exported in the process environment and `.env` also sets it
- **THEN** the exported value is used
