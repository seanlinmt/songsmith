# ACE-Step request contract and .env credentials

## Why

Two verified wire-level problems were fixed and need to be recorded as spec
changes rather than silently overwritten in the canonical specs.

1. **Music request contract.** Live probing of takahe LocalAI showed
   `/v1/sound-generation` binds to `ElevenLabsSoundGenerationRequest`. The fields
   the app had been sending were not the ones the backend reads: `model` is
   ignored (so LocalAI falls back to whichever `sound_generation` model is first
   in its list), `prompt` is not the style field (`caption` is), and `seed` /
   `negative_prompt` are not on the schema at all. The app therefore sent a style
   prompt the backend discarded and a model selector it ignored. The request
   shape is corrected to `model_id` + `caption` + `duration_seconds`, with
   `lyrics` still omitted for instrumental songs.
2. **Credential source.** API keys were persisted in `data/settings.json`, which
   works but couples credentials to the mutable data directory and makes the
   Settings page the only place to set them. The gitignored project `.env` is now
   an accepted credential source, loaded with `python-dotenv` at config import,
   with precedence settings.json → env/`.env` → default. This lets deployments
   supply keys without touching tracked files or the data dir.

Alongside these, the repo now carries the ACE-Step model YAMLs mirrored from the
live instance (`gallery/ace-step-turbo.yaml` was absent; `gallery/acestep-xl.yaml`
had drifted) and documents that bowed-string timbre is decided by the model YAML
(`shift=3.0` for turbo checkpoints) and caption/section-tag prompting, not by the
`music_model` setting alone.

## What Changes

- `server/music.py` — sound-generation payload becomes `model_id`, `caption`,
  `duration_seconds` (+ `lyrics` only when not instrumental). `seed` is no longer
  a parameter or payload field; the bounded NaN retry now relies on the backend's
  own `seed=-1` random sampling. Negative tags have no schema channel either, so
  they are folded into `caption` as an "avoid …" clause instead of being dropped.
- `server/queue.py` — drops the now-unused `seed` argument from both
  `music.generate` call sites (generation and extend).
- `server/config.py` — loads the gitignored project `.env` via `python-dotenv`
  with `override=False` (real env vars win) and resolves keys as
  settings.json → env/`.env` → empty. `MUSIC_API_KEY`/`IMAGE_API_KEY` fall back to
  `LOCALAI_API_KEY`. A blank `PORT`/`DATA_DIR` now falls back to the default
  instead of raising `ValueError` or relocating data into the repo root.
- `start.sh` — reads `.env` textually for its own bootstrap values (rather than
  `set -a; . ./.env`), so exported variables win, and quotes/spaces/inline
  comments in `.env` cannot abort the launcher.
- `.env.example` — documents the four key variables as placeholders; no real
  secrets.
- `gallery/ace-step-turbo.yaml` (new), `gallery/acestep-xl.yaml` — mirrored from
  `GET /api/models/config-json/<name>` on the live instance.
- `README.md`, `AGENTS.md`, `docs/api-notes.md`, `docs/capabilities.md` — the
  corrected request contract, the `.env` credential boundary, and an ACE-Step
  model-configuration section covering string timbre.

## Impact

- Affected specs: `music-synthesis`, `configuration-management`
- Affected code:
  - `server/music.py`
  - `server/config.py`
  - `start.sh`
  - `.env.example`
  - `gallery/ace-step-turbo.yaml` (new)
  - `gallery/acestep-xl.yaml`
  - `README.md`
  - `AGENTS.md`
  - `docs/api-notes.md`
  - `docs/capabilities.md`
- **BREAKING**: none
