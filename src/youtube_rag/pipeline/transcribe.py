"""Transcribe downloaded MP3s with SenseVoice-Small (FunASR) on the GPU.

Flow per video: ffmpeg decodes the MP3 to 16 kHz mono in memory -> fsmn-vad cuts it into
speech segments (max ``ASR_MAX_SEGMENT_MS``) -> SenseVoice transcribes the segments in batches.

Output JSON (``data/transcripts/<video_id>.json``) keeps the same shape the later stages read:
``{video_id, title, language, full_text, segments: [{start, end, text}]}``.

Model choice was made with notebooks/asr_compare.ipynb (see scripts/make_asr_compare_notebook.py).
"""

from __future__ import annotations

import gc
import json
import re
import subprocess
import time
from pathlib import Path

import numpy as np

from ..core import config
from ..core.database import advance_stage, get_connection, mark_error
from ..core.utils import iter_with_progress

SAMPLE_RATE = 16000
BATCH_SIZE = 16
_TAG_RE = re.compile(r"<\|([^|]*)\|>")


def load_audio(path: Path) -> np.ndarray:
    """Decode any audio file to 16 kHz mono float32 using the project's ffmpeg."""
    cmd = [
        str(config.FFMPEG_BIN / "ffmpeg.exe"),
        "-loglevel", "error",
        "-i", str(path),
        "-f", "f32le", "-ac", "1", "-ar", str(SAMPLE_RATE),
        "-",
    ]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


def split_tags(text: str) -> tuple[str, str | None]:
    """SenseVoice prefixes text with tags like <|zh|><|NEUTRAL|><|Speech|>. Return (clean text, language)."""
    tags = _TAG_RE.findall(text)
    return _TAG_RE.sub("", text).strip(), (tags[0] if tags else None)


def load_models(device: str):
    from funasr import AutoModel

    common = dict(hub="hf", device=device, disable_update=True)
    vad = AutoModel(model=config.ASR_VAD_MODEL, max_single_segment_time=config.ASR_MAX_SEGMENT_MS, **common)
    asr = AutoModel(model=config.ASR_MODEL, **common)
    return vad, asr


def transcribe_audio(audio: np.ndarray, vad, asr) -> tuple[list[dict], str]:
    """Return (segments, language) for one decoded audio array."""
    spans_ms = vad.generate(input=audio, fs=SAMPLE_RATE)[0]["value"]

    segments: list[dict] = []
    languages: list[str] = []
    for i in range(0, len(spans_ms), BATCH_SIZE):
        batch = spans_ms[i : i + BATCH_SIZE]
        clips = [audio[int(b * SAMPLE_RATE / 1000) : int(e * SAMPLE_RATE / 1000)] for b, e in batch]
        outputs = asr.generate(input=clips, language="zh", use_itn=True, batch_size=len(clips))
        for (b, e), out in zip(batch, outputs):
            text, lang = split_tags(out["text"])
            if lang:
                languages.append(lang)
            if text:
                segments.append({"start": round(b / 1000, 2), "end": round(e / 1000, 2), "text": text})

    language = max(set(languages), key=languages.count) if languages else "zh"
    return segments, language


def transcribe_videos(video_id: str | None = None) -> None:
    import torch

    Path(config.TRANSCRIPTS_DIR).mkdir(parents=True, exist_ok=True)

    query = "SELECT video_id, mp3_path, title FROM videos WHERE pipeline_stage = ?"
    params: list[object] = ["downloaded"]
    if video_id:
        query += " AND video_id = ?"
        params.append(video_id)

    with get_connection() as db:
        items = db.execute(query, params).fetchall()

    if not items:
        print("🏁 No videos pending transcription.")
        return

    device = "cuda:0" if torch.cuda.is_available() else "cpu"
    print(f"🚀 Loading {config.ASR_MODEL} on {device}...")
    vad, asr = load_models(device)

    try:
        for current_video_id, mp3_path, title in iter_with_progress(items, desc="Transcribing", unit="video"):
            mp3_path = Path(mp3_path).resolve() if mp3_path else None

            if not mp3_path or not mp3_path.is_file():
                print(f"❌ MP3 file missing for {current_video_id}: {mp3_path}")
                with get_connection() as db:
                    mark_error(db, current_video_id)
                continue

            print(f"\n🎙️ Transcribing: {title} ({current_video_id})")
            start_time = time.time()

            try:
                audio = load_audio(mp3_path)
                segments, language = transcribe_audio(audio, vad, asr)

                transcript = {
                    "video_id": current_video_id,
                    "title": title,
                    "language": language,
                    "asr_model": config.ASR_MODEL,
                    "full_text": "".join(seg["text"] for seg in segments),
                    "segments": segments,
                }

                json_path = (Path(config.TRANSCRIPTS_DIR) / f"{current_video_id}.json").resolve()
                with json_path.open("w", encoding="utf-8") as f:
                    json.dump(transcript, f, ensure_ascii=False, indent=2)

                with get_connection() as db:
                    db.execute(
                        "UPDATE videos SET srt_path = ? WHERE video_id = ?",
                        (str(json_path), current_video_id),
                    )
                    advance_stage(db, current_video_id, "transcribed")

                elapsed = time.time() - start_time
                minutes = len(audio) / SAMPLE_RATE / 60
                print(f"✅ {minutes:.0f} min audio in {elapsed:.0f}s, {len(segments)} segments -> {json_path.name}")

            except Exception as e:
                print(f"❌ Error transcribing {current_video_id}: {e}")
                with get_connection() as db:
                    mark_error(db, current_video_id)
    finally:
        # Free VRAM so later stages (or other local models) have the GPU.
        del vad, asr
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()


if __name__ == "__main__":
    transcribe_videos()
