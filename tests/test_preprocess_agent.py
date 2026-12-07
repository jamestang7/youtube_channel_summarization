from __future__ import annotations

import json

import pytest

from youtube_rag.core import config
from youtube_rag.pipeline import preprocess


def test_split_into_sentence_parts_keeps_all_text() -> None:
    text = "第一句话。第二句话！第三句？没有句号的结尾"
    parts = preprocess.split_into_sentence_parts(text, max_chars=9)

    assert parts == [["第一句话。"], ["第二句话！", "第三句？"], ["没有句号的结尾"]]
    assert "".join("".join(p) for p in parts) == text


def _write_transcript(tmp_path, text: str):
    path = tmp_path / "vid1.json"
    path.write_text(
        json.dumps(
            {"video_id": "vid1", "title": "薄瓜瓜", "full_text": text, "segments": [{"start": 0, "end": 1, "text": text}]},
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return path


def test_agent_flow_waits_then_writes_cleaned_json(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(config, "AGENT_CLEAN_DIR", tmp_path / "agent_clean")
    transcript = _write_transcript(tmp_path, "博呱呱回国了。他说了很多话。")

    # First run exports the raw part and waits for the subagent.
    assert preprocess.process_one_file_with_agent(transcript, tmp_path, force=False) is None
    raw = config.AGENT_CLEAN_DIR / "vid1.raw.01.txt"
    assert raw.read_text(encoding="utf-8").splitlines()[0] == "标题：薄瓜瓜"

    # The subagent writes the clean part; the next run builds the cleaned JSON.
    (config.AGENT_CLEAN_DIR / "vid1.clean.01.txt").write_text("薄瓜瓜回国了。\n他说了很多话。\n", encoding="utf-8")
    assert preprocess.process_one_file_with_agent(transcript, tmp_path, force=False) is True

    cleaned = json.loads((tmp_path / "vid1.cleaned.json").read_text(encoding="utf-8"))
    assert cleaned["cleaned_full_text"] == "薄瓜瓜回国了。他说了很多话。"
    assert cleaned["segments"][0]["text"] == "博呱呱回国了。他说了很多话。"


def test_agent_flow_rejects_part_that_lost_text(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(config, "AGENT_CLEAN_DIR", tmp_path / "agent_clean")
    transcript = _write_transcript(tmp_path, "这是一句很长的话。" * 10)
    preprocess.process_one_file_with_agent(transcript, tmp_path, force=False)

    (config.AGENT_CLEAN_DIR / "vid1.clean.01.txt").write_text("太短了。\n", encoding="utf-8")
    with pytest.raises(ValueError, match="vid1.clean.01.txt"):
        preprocess.process_one_file_with_agent(transcript, tmp_path, force=False)
