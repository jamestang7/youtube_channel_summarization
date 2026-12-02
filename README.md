# YouTube Channel Summarization

Simple local pipeline for turning YouTube videos into audio, transcripts, cleaned text, ChromaDB search data, and knowledge artifacts for an Obsidian-style vault. Summaries are optional and off by default.

## Pipeline

```text
YouTube channel/video
  -> download MP3 audio
  -> transcribe with faster-whisper
  -> clean transcript with LLM
  -> index cleaned transcript into ChromaDB
  -> generate knowledge graph/site index
  -> optionally update Obsidian helper notes from scripts/
```

## Setup

Use `uv` only.

```powershell
uv venv
.\.venv\Scripts\activate
uv sync
```

Required local files in the project root:

```text
cookies.firefox-private.txt
ffmpeg-2026-03-26-git-fd9f1e9c52-essentials_build\bin\ffmpeg.exe
ffmpeg-2026-03-26-git-fd9f1e9c52-essentials_build\bin\ffprobe.exe
```

Create `.env`:

```env
HF_TOKEN=your_huggingface_token
LLM_CLEANER=gemini
LLM_PROVIDER=openai
OPENAI_API_KEY=your_openai_key
GEMINI_API_KEY=your_gemini_key
```

If you opt into summaries with `--summarize`, start Ollama and pull the model configured in `src/youtube_rag/core/config.py`:

```powershell
ollama pull llama3.1:8b
```

## Run everything

### Default channel

```powershell
uv run youtube-rag update
uv run youtube-rag knowledge
```

### Specific channel

```powershell
uv run youtube-rag update --channel-url "https://www.youtube.com/@your-channel"
uv run youtube-rag knowledge
```

### One video

```powershell
uv run youtube-rag add --video-url "https://www.youtube.com/watch?v=VIDEO_ID"
uv run youtube-rag knowledge
```

`update` or `add` runs the main stages automatically. By default, summaries are skipped:

```text
downloaded -> transcribed -> cleaned -> indexed
```

If you want outline summaries, add `--summarize`:

```powershell
uv run youtube-rag update --summarize
uv run youtube-rag add --video-url "https://www.youtube.com/watch?v=VIDEO_ID" --summarize
```

The summary path is:

```text
downloaded -> transcribed -> cleaned -> summarized -> indexed
```

`knowledge` reads `data/processed/` and writes knowledge artifacts under `data/knowledge/`.

## Obsidian helper scripts

After video markdown notes exist in `data/knowledge/videos/`, run these helpers from `scripts/`:

```powershell
uv run python .\scripts\build_people_index.py
uv run python .\scripts\generate_people_notes.py
uv run python .\scripts\generate_indexes.py
```

What they do:

- `build_people_index.py`: scans `data/knowledge/videos/*.md` and writes `data/knowledge/graph/people_index.json`
- `generate_people_notes.py`: creates person notes in `data/knowledge/people/`
- `generate_indexes.py`: creates vault index pages in `data/knowledge/indexes/`

Check cleaned transcripts that still lack matching video markdown notes:

```powershell
uv run python .\scripts\list_unprocessed_knowledge.py
```

Important: the current `src/youtube_rag/pipeline/knowledge.py` generates graph/site-index JSON. The helper scripts maintain the Obsidian markdown vault and expect `data/knowledge/videos/*.md` to already exist.

## Outputs

```text
data/audio/        downloaded MP3 audio
data/transcripts/  raw Whisper transcript JSON
data/processed/    cleaned transcripts, plus optional outline summaries
data/chroma_db/    ChromaDB vector database
data/knowledge/    knowledge artifacts, graph data, indexes, and notes
data/project.db    SQLite pipeline state
```

## Ask questions

```powershell
uv run youtube-rag ask --query "What does this channel say about a political figure?"
```

## Run continuously

```powershell
uv run youtube-rag update --channel-url "https://www.youtube.com/@your-channel" --watch --interval 3600
```

## Browse the vault (Quartz site)

`site/` is a separate Quartz repo. Copy the vault into it and preview:

```powershell
uv run python .\scripts\deploy_site.py
cd site
npx quartz build --serve
```

Open `http://localhost:8080`. Use `deploy_site.py --build` to build without serving.

## Troubleshooting

### Download fails

Check cookies, FFmpeg paths, and whether the YouTube URL opens in your browser.

### Transcription fails

Check `HF_TOKEN`, CUDA PyTorch, and free VRAM. Your RTX 3060 Ti has 8GB VRAM, so avoid running another local model during Whisper transcription. If you add more local model stages later, free GPU memory with `del model`, `torch.cuda.empty_cache()`, and `gc.collect()`.

### Cleaning or summaries fail

Check `.env`, provider API keys, and model names in `src/youtube_rag/core/config.py`. If you used `--summarize`, also check Ollama status.

### Knowledge output is empty

Run:

```powershell
uv run youtube-rag update
uv run youtube-rag knowledge
```

Then check `data/processed/*.cleaned.json` and `data/knowledge/site_index.json`. If you used `--summarize`, also check `data/processed/*.outline.json`.

## Code map

```text
src/youtube_rag/main.py                 CLI entry point
src/youtube_rag/pipeline/ingest.py      channel sync and MP3 download
src/youtube_rag/pipeline/transcribe.py  Whisper transcription
src/youtube_rag/pipeline/preprocess.py  LLM transcript cleaning
src/youtube_rag/pipeline/summarize.py   optional outline summaries
src/youtube_rag/pipeline/knowledge.py   knowledge graph/site index
src/youtube_rag/rag/indexer.py          ChromaDB indexing
src/youtube_rag/rag/search_engine.py    RAG question answering
scripts/                                Obsidian helper scripts
```
