# Design — ACE-Step request contract and .env credentials

## Context

Songsmith is a single FastAPI app driving LocalAI (`/v1/sound-generation` for
music, `/v1/images/generations` for covers) and an OpenAI-compatible LLM for
lyrics and style expansion. Configuration is deliberately layered: code defaults
are overlaid by `data/settings.json`, which the Settings page edits live through
`PATCH /api/config`. `.env` had been reserved for process bootstrap only
(`HOST`, `PORT`, `DATA_DIR`) and API keys were persisted in `data/settings.json`.

Two problems surfaced from live probing of the takahe LocalAI instance:

- The sound-generation route binds to `ElevenLabsSoundGenerationRequest`. The app
  sent `model` and `prompt`, which the schema ignores — `model` silently made
  LocalAI fall back to its first `sound_generation` model and `prompt` never
  reached the style encoder. `seed` and `negative_prompt` are not on the schema.
- Keys lived only in the mutable `data/` directory, so a deployment had no way to
  supply credentials without editing the Settings page or a gitignored JSON file
  that also carries endpoint/model choices.

This change touches two capabilities (`music-synthesis` wire contract and
`configuration-management` credential layering), so it requires a design
document per the project's spec authoring contract.

## Goals / Non-Goals

**Goals**

- Send the fields the backend actually reads: `model_id`, `caption`,
  `duration_seconds`, with `lyrics` omitted for instrumental songs.
- Keep the bounded NaN retry at exactly one attempt.
- Accept API keys from the gitignored project `.env` without weakening the
  settings.json precedence or letting real environment variables be shadowed.
- Keep endpoints and model names out of `.env` so the Settings page stays the
  single place for hot-editable service config.
- Ensure no credential can land in a tracked file.

**Non-Goals**

- No change to the FLAC handling, transcoding or duration probing paths.
- No change to `supports_extend` gating or the extend mechanism.
- No masking of keys in the `/api/config` payload (existing known gap, out of
  scope here).
- No migration of endpoints/models into `.env`.
- No attempt to fix bowed-string timbre in application code — that is a model
  YAML and prompting concern, documented rather than coded.

## Decisions

- **Use `caption`, not `prompt`, and `model_id`, not `model`.** Verified against
  the live schema; `caption` selects advanced mode so `lyrics` and
  `duration_seconds` survive, whereas `text` would trigger simple sample mode.
- **Fold negative tags into `caption` instead of dropping them.** The schema has
  no negative-prompt field, but `caption` is a free-text style channel. Sending
  `"…, avoid <tags>"` keeps user intent visible to the backend, whereas silently
  discarding it would make the UI's negative-tag control cosmetic.
- **Remove `seed` from the request path entirely.** The schema has no seed field,
  so keeping a `seed` parameter that is never sent is misleading. The per-song
  seed is still generated and stored for display, but `music.generate` no longer
  accepts it and the NaN retry relies on the backend's `seed=-1` default.
- **Load `.env` inside `server/config.py` with `dotenv(..., override=False)`.**
  Loading in config rather than the launcher means keys work under a bare
  `uvicorn server.main:app` invocation too, and `override=False` guarantees a
  real exported variable beats `.env`.
- **Resolve keys settings.json → env/`.env` → empty.** An explicit value saved by
  the Settings page still wins, so hot edits are not silently ignored once a key
  appears in `.env`. `MUSIC_API_KEY`/`IMAGE_API_KEY` fall back to
  `LOCALAI_API_KEY` so one credential covers both services, matching the existing
  fallback semantics.
- **Keep endpoints and models out of `.env`.** Only credentials and bootstrap
  values are environment concerns; endpoints/models stay hot-editable.
- **Replace the shell `set -a; . ./.env` with textual reads.** Sourcing executes
  `.env` as shell, so an unquoted value containing a space, `;` or inline `#`
  becomes a command and hard-aborts the launcher under `set -euo pipefail`. The
  launcher now extracts only the keys it needs with `sed`, matching
  `python-dotenv`'s tolerance and letting exported variables win.
- **Blank the key fields in `data/settings.json`.** With `.env` supplying them,
  leaving duplicates in the data dir would make the credential source ambiguous.
- **Mirror the live model YAMLs into `gallery/`.** `ace-step-turbo.yaml` was
  missing and `acestep-xl.yaml` had drifted (wrong `inference_steps`, missing
  `shift`), so the repo did not reproduce the config that produces acceptable
  audio. `shift:3.0` is the documented turbo requirement.

## Risks / Trade-offs

- **Silent fallback if `.env` is absent.** A missing `.env` degrades to empty keys
  rather than an error, so an unauthenticated endpoint surfaces as a 401 from the
  upstream service instead of a config error. Accepted: the app must still boot
  without credentials, matching the existing "boots without config" contract.
- **`python-dotenv` import failure.** Guarded with `try/except ImportError`, so a
  partial install degrades to env-only rather than crashing the server.
- **Precedence confusion.** Three sources for one value invites mistakes; the
  README, AGENTS.md and the constraint register all state the order explicitly to
  keep it discoverable.
- **`data/settings.json` is gitignored.** Blanking its key fields is a local
  action, not a tracked change, so a fresh clone relies on `.env` being created
  from `.env.example`.
- **Model YAML drift recurs.** `gallery/*.yaml` are copies, not the source of
  truth; the live instance can drift again. Mitigated by a comment in each YAML
  recording the endpoint and date it was mirrored from.

## Migration Plan

1. Deploy the code change; existing `data/settings.json` keys keep working because
   an explicit settings.json value still wins.
2. Create `.env` from `.env.example` and fill in `LOCALAI_API_KEY` (and
   `LLM_API_KEY` if the LLM endpoint needs auth).
3. Optionally clear the key fields in `data/settings.json` so `.env` is the single
   source; this is not required for correctness.
4. Copy `gallery/ace-step-turbo.yaml` to the LocalAI host's model directory if the
   host config has drifted, and reload the model.

Rollback: revert the payload in `server/music.py` and the config loader in
`server/config.py`; keys in `data/settings.json` remain valid throughout.

## Open Questions

- Deferred: whether `/api/config` should mask API keys in its response. This is a
  pre-existing gap recorded in the base spec's Known Gaps and is out of scope for
  this change.
