from __future__ import annotations

from youtube_rag import main


def test_parser_knows_all_commands() -> None:
    parser = main.build_parser()
    assert parser.parse_args(["update"]).command == "update"
    assert parser.parse_args(["add", "--video-url", "u"]).video_url == "u"
    assert parser.parse_args(["process", "--summarize"]).summarize is True
    assert parser.parse_args(["ask", "--query", "q"]).top_k == 5
    assert parser.parse_args(["knowledge", "--force"]).force is True


def test_run_pipeline_only_runs_stages_with_pending_videos(monkeypatch) -> None:
    calls: list[str] = []
    pipeline = [
        ("downloaded", lambda **kw: calls.append("transcribe")),
        ("transcribed", lambda **kw: calls.append("clean")),
    ]
    monkeypatch.setattr(main, "get_videos_at_stage", lambda stage, video_id=None: stage == "transcribed")

    main.run_pipeline(pipeline)

    assert calls == ["clean"]
