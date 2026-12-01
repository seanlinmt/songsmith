# Songsmith

Songsmith is a local-first, Suno-style AI music generation studio and web UI. It provides an end-to-end pipeline for lyrics and title generation, style prompt expansion, music synthesis, and album cover art generation backed by an async job queue and SQLite persistence.

![Songsmith Creation Interface](docs/screenshots/create.png)

![Songsmith Library](docs/screenshots/library.png)

### Sample Output

- [Listen: Built in the Bruise (MP3)](docs/samples/built-in-the-bruise.mp3)
- [Listen: Black Dress Dreams (MP3)](docs/samples/black-dress-dreams.mp3)
- [Listen: Strings Rewrite My Heart (MP3)](docs/samples/strings-rewrite-my-heart.mp3) — string-quartet timbre on `ace-step-turbo`, see [ACE-Step model configuration](#ace-step-model-configuration)

---

## Features

- **Full Generation Pipeline**: Prompt-to-lyrics/title (LLM) → Style expansion → Music synthesis (ACE-Step) → Cover art (Flux).
- **Dual Variations**: Generates paired variations per prompt (Suno workflow); ACE-Step's sound-generation schema accepts no seed, so each variation samples independently rather than from a stored seed.
- **Extend & Regenerate**: Continue previous clips or regenerate with preserved prompt context.
- **Svelte 5 Audio Studio**: Web player with real-time job progress, track history, and audio preview.
- **In-App Settings**: Live configuration of endpoints, models, and API keys stored in `data/settings.json`.
- **Resilient Queue**: In-process SQLite-backed async worker queue.

---

## Prerequisites

- **Python**: 3.10+
- **ffmpeg** & **ffprobe**: Required for audio transcoding (FLAC to WAV) and duration probing.
- **Node.js** (optional): Node 18+ / npm to build the frontend (pre-built or auto-built by `./start.sh`).
- **Inference Backends**:
  - **Music & Images**: [LocalAI](https://localai.io) running `ace-step-turbo` and `flux.2-klein-4b` (or compatible endpoints).
  - **Lyrics & Styles**: Any OpenAI-compatible LLM endpoint (e.g., GLM, Ollama, vLLM, or LocalAI).

---

## Quickstart

```bash
./start.sh
```

`./start.sh` handles port cleanup, `.venv` setup, dependency installation, frontend build, and starts uvicorn with auto-reload at [http://127.0.0.1:8788](http://127.0.0.1:8788).

Custom host or port:
```bash
PORT=9000 HOST=0.0.0.0 ./start.sh
```

For frontend UI development with Vite HMR:
```bash
cd frontend && npm run dev   # Runs on http://localhost:5173 (proxies to :8788)
```

---

## Configuration

Service endpoints and model selections can be adjusted directly in the **Settings** view of the web UI or in `data/settings.json`:

| Setting | Default | Purpose |
|---|---|---|
| `localai_url` | `http://127.0.0.1:7777` | Default base endpoint for music and cover art |
| `llm_url` | `http://127.0.0.1:18888` | OpenAI-compatible endpoint for lyrics/styles |
| `llm_model` | `GLM-5.3-Flash-EXL3` | Model name for prompt expansion and lyric generation |
| `music_model` | `ace-step-turbo` | ACE-Step music synthesis model |
| `image_model` | `flux.2-klein-4b` | Cover art generation model |

Process bootstrap overrides (`HOST`, `PORT`, `DATA_DIR`) can be set in `.env` or passed via environment variables.

API keys belong in `.env` (gitignored — copy `.env.example` and fill it in), not in tracked files:

```bash
# .env
LOCALAI_API_KEY=lai-...
LLM_API_KEY=lai-...
```

`LOCALAI_API_KEY` covers music and cover art unless `MUSIC_API_KEY`/`IMAGE_API_KEY` are set. A key saved on the Settings page takes precedence over `.env`; `.env` takes precedence over the built-in default. Endpoints and model names stay on the Settings page and do not belong in `.env`.

### ACE-Step model configuration

The `music_model` setting only selects *which* ACE-Step model LocalAI runs. Timbre
quality — including whether bowed strings sound like real strings rather than a
synthetic pad — is decided by the **model YAML** on the LocalAI host, not by
Songsmith. The app sends the style text and lyrics; the backend's sampling and
diffusion options shape the audio.

`gallery/ace-step-turbo.yaml` mirrors the live config we use (read back from
`GET /api/models/config-json/ace-step-turbo`). The options that matter:

| Option | Value | Why |
|---|---|---|
| `shift` | `3.0` | **Per-checkpoint and not auto-corrected.** Turbo checkpoints require `3.0`; the default `1.0` causes pitched-instrument timbre drift and segmented phrasing — the "cello that does not sound like a cello" failure. Never leave this unset. |
| `inference_steps` | `8` | Turbo checkpoint is 8-step distilled. Higher values cost time without improving timbre. |
| `lm_cfg_scale` | `3.0` | Classifier-free guidance for the 0.6B lyric/metadata LM. Too low flattens arrangement; too high over-literalises the caption. |
| `temperature` / `top_p` (LM) | `0.70` / `0.9` | Lower temperature keeps the LM's instrument choices stable and on-brief across variations. |
| `guidance_scale` | `7.0` | Auto-corrected to `1.0` for turbo by the backend; leave at `7.0` in the YAML. |
| `offload_to_cpu` / `offload_dit_to_cpu` | `true` | Required on pre-Ampere cards running float32 (see `docs/capabilities.md`). |
| `init_lm` / `lm_model_path` | `true` / `acestep-5Hz-lm-0.6B` | The LM expands `[section]` tags into arrangement metadata; disabling it removes instrument steering from lyric tags. |

To make strings (or any specific instrument) come out right, combine the YAML
above with prompting, since the model is caption- and tag-driven:

1. Name the instrument family and playing technique in the caption —
   `"cinematic string quartet, bowed cello and violins, legato and pizzicato,
   dramatic vibrato, wide stereo strings"` — not just the genre.
2. Put the instrument into the section tags in the lyrics, e.g.
   `[Intro - Solo Cello, slow legato]`, `[Chorus - Full string quartet swell]`.
   The 0.6B LM reads these tags when building the arrangement.
3. Keep the request instrumental or pair strings with a restrained vocal; dense
   percussion and synth layers mask bowed timbre.

Apply the YAML on the LocalAI host (typically
`~/.localai/models/ace-step-turbo.yaml`), then reload the model. If timbre still
drifts, check `docs/capabilities.md` — a wrong `shift` is the usual cause.

---

## API Overview

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/songs` | Submit generation job (creates 2 variations) |
| `GET` | `/api/songs` | List generated songs |
| `GET` | `/api/songs/{id}` | Fetch song metadata and audio URL |
| `DELETE` | `/api/songs/{id}` | Delete song and associated files |
| `POST` | `/api/songs/{id}/regenerate` | Queue new variation with a new seed |
| `POST` | `/api/songs/{id}/extend` | Extend track duration |
| `POST` | `/api/lyrics` | Generate title and lyrics from prompt |
| `GET` | `/api/styles` | List preset music styles |
| `POST` | `/api/styles/expand` | Expand a short style prompt into generation tags |
| `GET` | `/api/jobs` | Check generation queue status |
| `GET` | `/api/jobs/active` | Get currently running/queued jobs |
| `GET` | `/api/config` | View active configuration |
| `PATCH` | `/api/config` | Update service endpoints and models |
| `GET` | `/api/health` | Backend connectivity and system health checks |

---

## TODO

- [ ] Extend still does not work correctly
