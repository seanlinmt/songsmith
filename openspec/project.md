# Songsmith — OpenSpec Project Contract

Durable rules for OpenSpec artifacts in this repository. These are constraints an
agent cannot infer by reading code alone. Keep general documentation in `README.md`
and `docs/`; keep behavior contracts in `openspec/specs/`.

## System Summary

Songsmith is a local-first, Suno-style AI music studio: a FastAPI + SQLite +
asyncio job queue backend (`server/`) with a Svelte SPA frontend (`frontend/`),
backed by LocalAI (ACE-Step music, Flux covers) and an OpenAI-compatible LLM for
lyrics/titles/style expansion. Single app, no CI. Verification is manual plus a
Playwright end-to-end suite against a live server.

## Spec Authoring Contract

- Put normative requirement prose immediately after `### Requirement: <Name>`,
  before `**ID**`, `**Class**`, and `**Verification**`.
- Every requirement carries `**ID**: REQ-<capability>-NNN`, `**Class**` (one of
  `io`, `ui`, `state`, `pure`, `security`, `performance`, `privacy`,
  `observability`, `accessibility`, `compatibility`), and `**Verification**`
  (repo-relative file, `path::suite::test`, or a runnable command).
- Requirements of class `io`, `ui`, `state`, or `security` MUST include at least
  one scenario titled `- failure`.
- Every canonical spec includes a `## Purpose` section (50+ characters) and a
  `## Constraints` section citing this register or `None applicable: <reason>`.
- Do not invent failure scenarios for unimplemented behavior; record gaps under
  `## Known Gaps`.
- Use repo-relative paths only; never absolute workstation paths.

## Constraint Register

- **C1** — ACE-Step music contract: `POST {LOCALAI_URL}/v1/sound-generation`
  returns HTTP 200 with raw **FLAC** bytes (24-bit, 48 kHz stereo), not WAV.
  Instrumental requests MUST omit the `lyrics` key entirely. Duration is probed
  with `ffprobe`; transcoding uses `ffmpeg`; stdlib `wave` MUST NOT be used.
- **C2** — LLM reliability: the shared GLM endpoint can queue for minutes. The
  900 s LLM timeout is intentional and MUST NOT be shortened. Job errors MUST
  distinguish "LLM busy (timeout)" from "LLM unreachable".
- **C3** — Configuration layering: runtime service config (endpoints, models,
  `supports_extend`) lives in `data/settings.json` and is hot-editable via
  `PATCH /api/config`. `.env` carries process bootstrap (`HOST`, `PORT`,
  `DATA_DIR`) plus API keys (`LOCALAI_API_KEY`, `MUSIC_API_KEY`,
  `IMAGE_API_KEY`, `LLM_API_KEY`) and MUST stay gitignored; endpoints and models
  MUST NOT be added to `.env`. Keys resolve settings.json → env/.env → default.
- **C4** — Wire contract: `/api/songs` request models use Suno's snake_case
  `GenParamsSpec` names (`prompt`, `tags`, `negative_tags`, `make_instrumental`,
  `batch_size`, `title`, `vocal_gender`, ...). Keep that contract.
- **C5** — Extend gating: extend is available only when `config.supports_extend()`
  is true (explicit override in `data/settings.json`, else
  `MUSIC_MODEL == "ace-step-turbo"`). Current extend performs full-clip
  re-extension; `continue_at` is persisted but not sent to ACE-Step.
- **C6** — Runtime and persistence invariants: local-first, single-tenant (no
  auth, loopback default); SQLite via raw `sqlite3` with WAL mode, per-call
  connections, and additive `ALTER TABLE` migrations that ignore "column already
  exists"; an in-process asyncio queue with `MAX_CONCURRENCY = 2` and no
  in-process resume (a restart marks `running` jobs `interrupted by restart`);
  cover art is best-effort and MUST NOT fail the audio job; the built SPA is
  mounted at `/` **last** so `/api` and `/files` win.

## OpenSpec Workflow Notes

- Canonical behavior specs live under `openspec/specs/<capability>/spec.md`.
- Feature changes are proposed under `openspec/changes/<change-id>/` on the base
  branch, implemented in an isolated worktree (`.worktrees/<change-id>/` on
  `change/<change-id>`), then archived. Requirement IDs are reserved in
  `.worktrees/registry.json` before authoring `ADDED` requirements.
- This baseline was populated directly from `docs/` and the implementation as a
  point-in-time contract; future behavior changes should arrive as delta specs.
