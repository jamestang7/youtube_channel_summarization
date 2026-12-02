from __future__ import annotations

import json

from youtube_rag.pipeline.ingest import _collect_video_ids
from youtube_rag.rag.indexer import load_doc


def test_collect_video_ids_single_video() -> None:
    assert _collect_video_ids({"id": "abc"}) == ["abc"]


def test_collect_video_ids_channel_tabs_dedupes_and_skips_upcoming() -> None:
    info = {
        "entries": [
            {"title": "Videos", "entries": [{"id": "a"}, {"id": "b"}]},
            {"title": "Live", "entries": [{"id": "b"}, {"id": "c", "live_status": "is_upcoming"}]},
            None,
            {"id": "d"},
        ]
    }
    assert _collect_video_ids(info) == ["a", "b", "d"]


def test_load_doc_valid_and_invalid(tmp_path) -> None:
    good = tmp_path / "vid1.cleaned.json"
    good.write_text(json.dumps({"title": "t", "segments": [{"text": "x"}]}), encoding="utf-8")
    doc = load_doc(good)
    assert doc is not None and doc["video_id"] == "vid1" and doc["title"] == "t"

    empty = tmp_path / "vid2.cleaned.json"
    empty.write_text(json.dumps({"segments": []}), encoding="utf-8")
    assert load_doc(empty) is None

    broken = tmp_path / "vid3.cleaned.json"
    broken.write_text("not json", encoding="utf-8")
    assert load_doc(broken) is None
