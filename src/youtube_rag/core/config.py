"""Shared configuration for the YouTube RAG monolith."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

# Transcription (pipeline/transcribe.py): SenseVoice-Small via FunASR, models from Hugging Face.
ASR_MODEL = "FunAudioLLM/SenseVoiceSmall"
ASR_VAD_MODEL = "funasr/fsmn-vad"
ASR_MAX_SEGMENT_MS = 30000  # SenseVoice works best on <=30 s segments
# Previous model, kept for the Whisper baseline in notebooks/asr_compare.ipynb.
WHISPER_MODEL = "CWTchen/Belle-whisper-large-v3-zh-punct-ct2-float32"
LOCAL_EMBEDDING_MODEL = "BAAI/bge-small-zh-v1.5"

BASE_DIR = Path(__file__).resolve().parents[3]
ENV_FILE = BASE_DIR / ".env"

# Load .env before any os.getenv() below, otherwise .env values are ignored.
load_dotenv(ENV_FILE)

# Provider constants
PROVIDER_OPENAI = "openai"
PROVIDER_GROQ = "groq"
PROVIDER_OLLAMA = "ollama"
PROVIDER_GEMINI = "gemini"
# Not an API: the Claude Code `transcript-cleaner` subagent cleans the text (see preprocess.py).
PROVIDER_AGENT = "agent"

# LLM settings
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-5.4-mini")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.1:8b")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash-lite")
LLM_CLEANER = os.getenv("LLM_CLEANER", PROVIDER_AGENT).lower()
LLM_PROVIDER = os.getenv("LLM_PROVIDER", PROVIDER_OPENAI).lower()

# HTTP base URLs
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
GROQ_BASE_URL = os.getenv("GROQ_BASE_URL", "https://api.groq.com/openai/v1")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
GEMINI_BASE_URL = os.getenv("GEMINI_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai")

COOKIE_FILE = BASE_DIR / "cookies.firefox-private.txt"
FFMPEG_BIN = BASE_DIR / "ffmpeg-2026-03-26-git-fd9f1e9c52-essentials_build" / "bin"
DATA_DIR = BASE_DIR / "data"
DB_FILE = DATA_DIR / "project.db"
AUDIO_DIR = DATA_DIR / "audio"
TRANSCRIPTS_DIR = DATA_DIR / "transcripts"
PROCESSED_DIR = DATA_DIR / "processed"
# Hand-off folder for the transcript-cleaner subagent: *.raw.NN.txt in, *.clean.NN.txt out.
AGENT_CLEAN_DIR = PROCESSED_DIR / "agent_clean"
AGENT_PART_CHARS = 3000
KNOWLEDGE_DIR = DATA_DIR / "knowledge"
CHROMA_DB_DIR = DATA_DIR / "chroma_db"


def check_config() -> None:
    if not COOKIE_FILE.exists():
        raise FileNotFoundError(f"⚠️ Warning: Cookie file not found at {COOKIE_FILE}")
    if not (FFMPEG_BIN / "ffmpeg.exe").exists():
        raise FileNotFoundError(f"⚠️ Warning: FFmpeg.exe not found in {FFMPEG_BIN}")
    if not (FFMPEG_BIN / "ffprobe.exe").exists():
        raise FileNotFoundError(f"⚠️ Warning: FFprobe.exe not found in {FFMPEG_BIN}")
