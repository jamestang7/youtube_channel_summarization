from __future__ import annotations

import numpy as np

from youtube_rag.pipeline.transcribe import SAMPLE_RATE, split_tags, transcribe_audio


def test_split_tags_strips_sensevoice_tags_and_returns_language() -> None:
    text, lang = split_tags("<|zh|><|NEUTRAL|><|Speech|><|withitn|>你好世界。")
    assert text == "你好世界。"
    assert lang == "zh"
    assert split_tags("没有标签") == ("没有标签", None)


class FakeVad:
    def generate(self, input, fs):  # noqa: A002 (mirrors funasr's signature)
        return [{"value": [[0, 1000], [1500, 3000], [3500, 4000]]}]


class FakeAsr:
    def __init__(self) -> None:
        self.clip_lengths: list[int] = []

    def generate(self, input, **kwargs):  # noqa: A002
        self.clip_lengths += [len(c) for c in input]
        texts = ["<|zh|><|Speech|>第一句", "<|zh|><|Speech|>第二句", "<|zh|><|Speech|>"]
        return [{"text": t} for t in texts[: len(input)]]


def test_transcribe_audio_maps_vad_spans_to_segments() -> None:
    audio = np.zeros(SAMPLE_RATE * 5, dtype=np.float32)
    asr = FakeAsr()

    segments, language = transcribe_audio(audio, FakeVad(), asr)

    assert language == "zh"
    # empty third segment is dropped; times are converted from ms to seconds
    assert segments == [
        {"start": 0.0, "end": 1.0, "text": "第一句"},
        {"start": 1.5, "end": 3.0, "text": "第二句"},
    ]
    assert asr.clip_lengths == [SAMPLE_RATE * 1, int(SAMPLE_RATE * 1.5), SAMPLE_RATE // 2]
