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
uv run pytest -q                          # fast unit tests, no GPU/network
uv run ruff check src
```

## Viewing the knowledge (Quartz)

The only frontend is the Quartz static site in `site/` (a separate git repo, gitignored here).
`scripts/deploy_site.py` copies `data/knowledge/` into `site/content/`; then `npx quartz build --serve` in `site/`.
Q&A is CLI-only (`youtube-rag ask`). Don't add a web app or API server unless asked.

Daily flow: `youtube-rag update` -> `youtube-rag knowledge` -> scripts/ helpers -> `scripts/deploy_site.py`.

## Other pieces

- `scripts/` - Obsidian vault helpers (people notes, indexes). Expect `data/knowledge/videos/*.md` to exist.
- `.cursor/agents/obsidian-knowledge-extractor.md` - prompt used to write `data/knowledge/videos/*.md` by hand/agent.
- `bgutil-ytdlp-pot-provider/` - third-party clone (own git repo, gitignored).

## Conventions

- Windows + PowerShell. Paths come from `config.py`; don't hardcode new ones.
- Required local files (gitignored): `.env`, `cookies.firefox-private.txt`, `ffmpeg-*/bin/ffmpeg.exe`.
- `data/` is generated output and mostly gitignored. Never delete `data/audio` or `data/project.db` without asking:
  re-downloading and re-transcribing is slow.
- GPU: only one local model at a time. Free VRAM (`del model; torch.cuda.empty_cache()`) between stages.
- Content is Chinese; prompts and outputs in the knowledge vault are Chinese.
- Keep changes small. Prefer editing an existing module over adding a new layer or service.
