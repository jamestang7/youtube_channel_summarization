# YouTube Channel Summarization

Local pipeline that turns a Chinese-language YouTube channel (default `@zrzjpl`) into transcripts, a searchable ChromaDB index, and an Obsidian-style knowledge vault you can browse as a Quartz website.

```text
yt-dlp MP3 -> SenseVoice transcript -> LLM clean -> ChromaDB index -> knowledge notes -> Quartz site
```

Each video moves through stages stored in `data/project.db`: `downloaded -> transcribed -> cleaned -> indexed`. Every command picks up whatever is waiting, so re-running after a failure is safe.

## Setup

Windows + [uv](https://docs.astral.sh/uv/) only (never pip). NVIDIA GPU recommended for transcription.

```powershell
uv sync --extra dev
```

Other requirements: [Node.js](https://nodejs.org/) (PO-token server and the Quartz site) and [Ollama](https://ollama.com/) only if you use `--summarize`.

Required local files in the project root (not in git). `update` / `add` stop immediately with a "not found" error if any are missing:

- `.env` (see below)
- `cookies.firefox-private.txt`: your YouTube cookies in Netscape format, exported from a **Firefox private window**. Open a private window, log in to YouTube, open `https://www.youtube.com/robots.txt` in that same window, export cookies with a cookies.txt extension, then close the window so YouTube doesn't rotate them. Details: yt-dlp [How do I pass cookies](https://github.com/yt-dlp/yt-dlp/wiki/FAQ#how-do-i-pass-cookies-to-yt-dlp) and [Exporting YouTube cookies](https://github.com/yt-dlp/yt-dlp/wiki/Extractors#exporting-youtube-cookies). Re-export when downloads start failing with sign-in errors.
- `ffmpeg-2026-03-26-git-fd9f1e9c52-essentials_build\bin\ffmpeg.exe` and `ffprobe.exe`: download an ffmpeg "essentials" build from [gyan.dev](https://www.gyan.dev/ffmpeg/builds/), unzip it into the project root, and make sure the folder name matches `FFMPEG_BIN` in `src/youtube_rag/core/config.py` (edit that line if your build has a different name). See yt-dlp's [dependencies list](https://github.com/yt-dlp/yt-dlp#dependencies).

`.env`:

```env
LLM_CLEANER=agent          # agent = clean with Claude Code subagent (no API); or gemini / openai
LLM_PROVIDER=openai        # used by `knowledge` and `ask`
OPENAI_API_KEY=...
GEMINI_API_KEY=...
HF_TOKEN=...               # optional, faster model downloads
```

## Before downloading: start the PO-token server

YouTube downloads use the `mweb` client, which needs a PO token from the [bgutil-ytdlp-pot-provider](https://github.com/Brainicism/bgutil-ytdlp-pot-provider) plugin (see also yt-dlp's [PO Token Guide](https://github.com/yt-dlp/yt-dlp/wiki/PO-Token-Guide)). The plugin is installed by `uv sync`; the server comes from a clone of that repo in the project root (gitignored). Start its server in a separate terminal and leave it running during `update` / `add` (not needed for `process`, `knowledge`, or `ask`):

```powershell
cd bgutil-ytdlp-pot-provider\server
node build/main.js        # listens on 127.0.0.1:4416
```

If downloads fail with 403 or "format not available", check that this server is running.

## Update with new videos

Run these in order whenever the channel has new uploads:

```powershell
# 1. Download new audio and transcribe it locally (SenseVoice on the GPU). Stops here.
#    Needs the PO-token server running in another terminal (see "Before downloading" below).
uv run youtube-rag update

# 2. Export transcripts for cleaning (LLM_CLEANER=agent)
uv run youtube-rag process
#    Then in Claude Code, ask: "clean the pending transcripts with the transcript-cleaner agent".
#    It reads data/processed/agent_clean/*.raw.NN.txt and writes *.clean.NN.txt.

# 3. Finish: merge cleaned text and index into ChromaDB
uv run youtube-rag process

# 4. Write knowledge notes (in Claude Code)
#    Ask: "write knowledge notes for videos that have none" (obsidian-knowledge-extractor agent).
#    List what is missing with:
uv run python scripts/list_unprocessed_knowledge.py

# 5. Rebuild indexes, people notes, entity graph, and sync site/content (one command)
uv run python scripts/publish_site.py --serve
#    Builds the site and previews it at http://localhost:8080 (Ctrl+C to stop).
#    Add --skip-knowledge to skip the entity-graph step (the only one that calls an LLM API).
```

With `LLM_CLEANER=gemini` or `openai`, a single `process` cleans and indexes automatically.

Other ways to ingest:

```powershell
uv run youtube-rag update --channel-url "https://www.youtube.com/@other"   # different channel
uv run youtube-rag add --video-url "https://www.youtube.com/watch?v=ID"     # one video (download + transcribe)
uv run youtube-rag process --summarize                                      # optional outline summaries (needs Ollama)
```

## View the site

```powershell
uv run python scripts/deploy_site.py --serve    # copy notes, build Quartz, preview at http://localhost:8080
```

`site/` is a separate Quartz repo (gitignored here). Quartz draws the graph view from the `[[wikilinks]]` in the notes. The sidebar's 视频索引 is the `videos/` folder, newest first. `--serve` uses a small built-in static server instead of `quartz build --serve`, whose file watcher crashes on Windows. Use `--build` to build without serving. Press Ctrl+C to stop, then re-run after any change.

## Ask questions

```powershell
uv run youtube-rag ask --query "..."
```

## Outputs

```text
data/audio/        MP3s (slow to regenerate, do not delete)
data/transcripts/  raw transcripts with timestamps
data/processed/    cleaned transcripts
data/chroma_db/    vector database
data/knowledge/    notes (videos/, people/, ...), graph data, site_index.json
data/project.db    pipeline state (do not delete)
```

## Troubleshooting

- **Download fails (403 / format not available)**: start the PO-token server (see above); also check cookies, ffmpeg paths, and that the URL opens in your browser.
- **Transcription fails**: check CUDA PyTorch and free VRAM (SenseVoice needs about 2 GB; run one local model at a time).
- **Cleaning fails**: check `LLM_CLEANER`, API keys in `.env`, or that the `*.clean.NN.txt` files exist for `agent` mode.
- **Knowledge output empty**: run `uv run youtube-rag process` first, then check `data/processed/*.cleaned.json`.

## Code map

```text
src/youtube_rag/main.py                 CLI
src/youtube_rag/core/config.py          paths, models, providers
src/youtube_rag/pipeline/               ingest, transcribe, preprocess (cleaning), summarize, knowledge
src/youtube_rag/rag/                    chunking, ChromaDB indexing, ask_question
scripts/                                vault helpers and deploy_site.py
.claude/agents/                         transcript-cleaner, obsidian-knowledge-extractor
```
