# Tasks

## 1. Music request contract

- [x] 1.1 Replace the sound-generation payload in `server/music.py` with `model_id` + `caption` + `duration_seconds`, keeping `lyrics` omitted for instrumental songs — REQ-music-synthesis-001
- [x] 1.2 Fold supplied negative tags into `caption` as an "avoid …" clause, since the schema has no negative-prompt field — REQ-music-synthesis-001
- [x] 1.3 Drop `seed` from the payload and from the `request_ace_step`/`generate` signatures, and remove the now-unused `seed` argument at both `queue.py` call sites — REQ-music-synthesis-001
- [x] 1.4 Keep the bounded NaN retry at one attempt, relying on the backend's `seed=-1` sampling instead of resending a seed — REQ-music-synthesis-004
- [x] 1.5 Update `docs/api-notes.md` and `docs/capabilities.md` to record the `ElevenLabsSoundGenerationRequest` binding and the ignored fields

## 2. Credential source

- [x] 2.1 Load the gitignored project `.env` in `server/config.py` via `python-dotenv` with `override=False` — REQ-configuration-management-005
- [x] 2.2 Resolve keys as settings.json → env/`.env` → empty, with `MUSIC_API_KEY`/`IMAGE_API_KEY` falling back to `LOCALAI_API_KEY` — REQ-configuration-management-005
- [x] 2.3 Read `.env` textually in `start.sh` for launcher bootstrap values, so exported variables win and quoting/spaces/comments cannot abort it — REQ-configuration-management-005
- [x] 2.4 Add the four key variables as placeholders to `.env.example`, with no real secrets — REQ-configuration-management-005
- [x] 2.5 Clear the key fields in `data/settings.json` so `.env` is the single credential source
- [x] 2.6 Make a blank `PORT`/`DATA_DIR` fall back to the default instead of raising or relocating data — REQ-configuration-management-005

## 3. Model configuration and documentation

- [x] 3.1 Add `gallery/ace-step-turbo.yaml` and re-mirror `gallery/acestep-xl.yaml` from the live `config-json` endpoint, including `shift:3.0`
- [x] 3.2 Document the `.env` credential boundary in `README.md`, `AGENTS.md` and `docs/capabilities.md`
- [x] 3.3 Add the ACE-Step model-configuration section to `README.md`, covering `shift`, LM guidance and caption/section-tag prompting for string timbre
- [x] 3.4 Record the pre-Ampere fp16 overflow fix in `docs/capabilities.md`

## 4. Verification

- [x] 4.1 Run `pytest tests/test_ui.py` against the live server — REQ-music-synthesis-001
- [x] 4.2 Confirm `/api/config` and `/api/health` report the keys and reachable backends after the `.env` change — REQ-configuration-management-005
- [x] 4.3 Confirm no API key appears in any tracked file (`git grep` for the key value)
- [x] 4.4 Run `./openspec/tools/check_specs.sh` (version pin, change validation, base-spec validation, semantic lint, open-questions gate)
