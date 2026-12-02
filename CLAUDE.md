# CLAUDE.md

Personal hobby project. It turns a Chinese-language YouTube channel (default `@zrzjpl`) into
transcripts, a searchable vector DB, and an Obsidian-style knowledge vault. The goal is to **keep it simple**:
one user, runs locally on Windows, no production concerns.

## Core pipeline (the part that matters)

```
yt-dlp MP3 -> faster-whisper transcript -> LLM clean -> ChromaDB index -> knowledge/
```

Each video moves through stages stored in SQLite (`data/project.db`):
`downloaded -> transcribed -> cleaned -> [summarized] -> indexed`.
`run_pipeline()` in `src/youtube_rag/main.py` processes whatever is waiting at each stage, so you
can re-run commands safely after a failure.

| File | Job |
|---|---|
| `src/youtube_rag/main.py` | CLI (`youtube-rag update / add / ask / knowledge`) |
| `src/youtube_rag/core/config.py` | All paths, model names, providers (env-overridable) |
| `src/youtube_rag/core/database.py` | SQLite stage tracking |
| `src/youtube_rag/pipeline/ingest.py` | Channel sync + MP3 download |
| `src/youtube_rag/pipeline/transcribe.py` | Whisper on GPU (RTX 3060 Ti, 8GB VRAM) |
| `src/youtube_rag/pipeline/preprocess.py` | LLM transcript cleaning |
| `src/youtube_rag/pipeline/summarize.py` | Optional outline summaries (`--summarize`) |
| `src/youtube_rag/pipeline/knowledge.py` | Builds `data/knowledge/site_index.json` + graph |
| `src/youtube_rag/rag/` | Chunking, ChromaDB indexing, `ask_question()` |

## Commands

```powershell
uv sync --extra dev                       # install (uv only, never pip)
uv run youtube-rag update                 # sync channel + process all pending
uv run youtube-rag add --video-url URL    # one video
uv run youtube-rag ask --query "..."      # RAG question
uv run youtube-rag knowledge              # rebuild knowledge index
uv run pytest -q                          # tests (currently broken, see below)
uv run ruff check src
```

## Peripheral pieces (secondary, optional)

- `api.py` - FastAPI wrapper around `ask_question` (`uv run uvicorn api:app --port 8000`).
- `web/` - Next.js app; reads `../data/knowledge/` directly and proxies `/api/ask` to the FastAPI backend.
- `site/` - Quartz static site; `scripts/deploy_site.py` copies `data/knowledge/` into `site/content/`.
- `scripts/` - Obsidian vault helpers (people notes, indexes). Expect `data/knowledge/videos/*.md` to exist.
- `.cursor/agents/obsidian-knowledge-extractor.md` - prompt used to write `data/knowledge/videos/*.md` by hand/agent.

## Known stale / broken things

- `app.py` (Streamlit) imports old module paths (`src.youtube_rag.search_engine`) and streamlit is not a dependency. Dead.
- `tests/` import the old flat layout (`youtube_rag.chunking`, `youtube_rag.vector_db`, ...). They need updating to
  `youtube_rag.rag.*` / `youtube_rag.pipeline.*`.
- `pyproject.toml` lists `src/ytb_channel_bot` as a package; it does not exist.
- `requirements.txt` duplicates `pyproject.toml`; `uv.lock` is the source of truth.
- `python-dotenv` is imported in `config.py` but not declared directly in `pyproject.toml`.
- There are three frontends (Streamlit, Next.js `web/`, Quartz `site/`). Pick one before adding features to any.

## Conventions

- Windows + PowerShell. Paths come from `config.py`; don't hardcode new ones.
- Required local files (gitignored): `.env`, `cookies.firefox-private.txt`, `ffmpeg-*/bin/ffmpeg.exe`.
- `data/` is generated output and mostly gitignored. Never delete `data/audio` or `data/project.db` without asking:
  re-downloading and re-transcribing is slow.
- GPU: only one local model at a time. Free VRAM (`del model; torch.cuda.empty_cache()`) between stages.
- Content is Chinese; prompts and outputs in the knowledge vault are Chinese.
- Keep changes small. Prefer editing an existing module over adding a new layer or service.
