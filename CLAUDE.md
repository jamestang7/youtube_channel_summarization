# CLAUDE.md

Personal hobby project. It turns a Chinese-language YouTube channel (default `@zrzjpl`) into
transcripts, a searchable vector DB, and an Obsidian-style knowledge vault. The goal is to **keep it simple**:
one user, runs locally on Windows, no production concerns.

## Core pipeline (the part that matters)

```
yt-dlp MP3 -> SenseVoice-Small transcript -> LLM clean -> ChromaDB index -> knowledge/
```

Each video moves through stages stored in SQLite (`data/project.db`):
`downloaded -> transcribed -> cleaned -> [summarized] -> indexed`.
`run_pipeline()` in `src/youtube_rag/main.py` processes whatever is waiting at each stage, so you
can re-run commands safely after a failure. `update`/`add` only download + transcribe
(`TRANSCRIBE_PIPELINE`); `process` runs clean + index (`PROCESS_PIPELINE`).

| File | Job |
|---|---|
| `src/youtube_rag/main.py` | CLI (`youtube-rag update / add / process / ask / knowledge`) |
| `src/youtube_rag/core/config.py` | All paths, model names, providers (env-overridable) |
| `src/youtube_rag/core/database.py` | SQLite stage tracking |
| `src/youtube_rag/pipeline/ingest.py` | Channel sync + MP3 download |
| `src/youtube_rag/pipeline/transcribe.py` | SenseVoice-Small (FunASR) + fsmn-vad on GPU (RTX 3060 Ti, 8GB). Chosen over Whisper via `notebooks/asr_compare.ipynb`; FireRedASR2-AED is the next candidate (better timestamps). |
| `src/youtube_rag/pipeline/preprocess.py` | LLM transcript cleaning |
| `src/youtube_rag/pipeline/summarize.py` | Optional outline summaries (`--summarize`) |
| `src/youtube_rag/pipeline/knowledge.py` | Builds `data/knowledge/site_index.json` + graph |
| `src/youtube_rag/rag/` | Chunking, ChromaDB indexing, `ask_question()` |

## Commands

```powershell
uv sync --extra dev                       # install (uv only, never pip)
uv run youtube-rag update                 # sync channel: download audio + transcribe (GPU), stop
uv run youtube-rag add --video-url URL    # one video: download + transcribe
uv run youtube-rag process                # clean + index (run again after the cleaner agent)
uv run youtube-rag ask --query "..."      # RAG question
uv run youtube-rag knowledge              # rebuild knowledge index
uv run pytest -q                          # fast unit tests, no GPU/network
uv run ruff check src
```

## Viewing the knowledge (Quartz)

The only frontend is the Quartz static site in `site/` (a separate git repo, gitignored here).
`scripts/deploy_site.py --serve` copies `data/knowledge/` into `site/content/`, builds Quartz and serves `site/public` on :8080 (not `quartz build --serve`: its watcher crashes on Windows).
Site design (Apple-minimal): one column, top nav (视频/人物/主题/search), home = newest-video cards (summary = first 核心论点 sentence, injected as `description:` by `deploy_site.py`), video notes fold into sections, graph/backlinks only on person pages. Components: `site/quartz/components/{TopNav,VideoFeed,CollapsibleSections}.tsx`, `PageList.tsx`, skin in `site/quartz/styles/custom.scss`.
Q&A is CLI-only (`youtube-rag ask`). Don't add a web app or API server unless asked.

Daily flow: `youtube-rag update` -> `youtube-rag process` -> cleaner agent -> `youtube-rag process` -> knowledge-extractor agent -> `scripts/publish_site.py` (dates, people notes, indexes, `youtube-rag knowledge`, deploy).

## Other pieces

- `scripts/` - Obsidian vault helpers (people notes, indexes). Expect `data/knowledge/videos/*.md` to exist.
- `.cursor/agents/obsidian-knowledge-extractor.md` - prompt used to write `data/knowledge/videos/*.md` by hand/agent.
  Claude Code copy: `.claude/agents/obsidian-knowledge-extractor.md`.
- Cleaning runs on the Claude subscription, not an API (`LLM_CLEANER=agent`, the default): `preprocess.py` writes
  `data/processed/agent_clean/{id}.raw.NN.txt`, the `.claude/agents/transcript-cleaner.md` subagent writes
  `{id}.clean.NN.txt`, and the next `youtube-rag process` checks lengths, writes `*.cleaned.json` and advances the stage.
  Set `LLM_CLEANER=gemini` (etc.) in `.env` to go back to API cleaning.
- `bgutil-ytdlp-pot-provider/` - third-party clone (own git repo, gitignored).
- `scripts/make_asr_compare_notebook.py` generates `notebooks/asr_compare.ipynb` (notebooks/ is gitignored):
  SenseVoice / Paraformer / FireRedASR2 / Whisper comparison. Needs `uv sync --extra asr-compare` and the
  official FireRedASR2S code + weights in `vendor/FireRedASR2S` (gitignored). Results go to `data/asr_compare/`.

## Conventions

- Windows + PowerShell. Paths come from `config.py`; don't hardcode new ones.
- Required local files (gitignored): `.env`, `cookies.firefox-private.txt`, `ffmpeg-*/bin/ffmpeg.exe`.
- `data/` is generated output and mostly gitignored. Never delete `data/audio` or `data/project.db` without asking:
  re-downloading and re-transcribing is slow.
- GPU: only one local model at a time. Free VRAM (`del model; torch.cuda.empty_cache()`) between stages.
- Content is Chinese; prompts and outputs in the knowledge vault are Chinese.
- Keep changes small. Prefer editing an existing module over adding a new layer or service.
