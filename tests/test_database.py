from __future__ import annotations

from youtube_rag.core import config, database
from youtube_rag.pipeline.ingest import add_video_to_registry


def test_stage_tracking_roundtrip(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(config, "DB_FILE", tmp_path / "test.db")
    conn = database.get_connection()
    database.init_db(conn)

    add_video_to_registry(conn, {"id": "v1", "title": "ok", "local_path": "a.mp3"})
    add_video_to_registry(conn, {"id": "v2", "title": "bad"}, error_message="boom")

    assert [r["video_id"] for r in database.get_videos_at_stage("downloaded")] == ["v1"]
    assert [r["video_id"] for r in database.get_videos_at_stage("error")] == ["v2"]

    database.advance_stage(conn, "v1", "transcribed")
    assert database.get_videos_at_stage("downloaded") == []
    assert len(database.get_videos_at_stage("transcribed", video_id="v1")) == 1
    conn.close()
