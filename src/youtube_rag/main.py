import argparse
import json
import logging
import time
from collections.abc import Callable

from youtube_rag.core.database import get_videos_at_stage
from youtube_rag.pipeline.ingest import sync_channel, download_audio
from youtube_rag.pipeline.transcribe import transcribe_videos
from youtube_rag.pipeline.preprocess import run_pending as clean_pending
from youtube_rag.pipeline.summarize import run_pending as summarize_pending
from youtube_rag.pipeline.knowledge import build_knowledge_base
from youtube_rag.rag.indexer import run_pending as index_pending
from youtube_rag.rag.search_engine import ask_question, search_text

PipelineStep = tuple[str, Callable[..., None]]


def index_cleaned(video_id: str | None = None) -> None:
    index_pending(video_id=video_id, source_stage="cleaned")


def index_summarized(video_id: str | None = None) -> None:
    index_pending(video_id=video_id, source_stage="summarized")


TRANSCRIBE_PIPELINE: list[PipelineStep] = [
    ("downloaded", transcribe_videos),
]

PROCESS_PIPELINE: list[PipelineStep] = [
    ("transcribed", clean_pending),
    ("cleaned", index_cleaned),
]

SUMMARY_PROCESS_PIPELINE: list[PipelineStep] = [
    ("transcribed", clean_pending),
    ("cleaned", summarize_pending),
    ("summarized", index_summarized),
]


def run_pipeline(pipeline: list[PipelineStep], video_id: str | None = None) -> None:
    for stage, fn in pipeline:
        if get_videos_at_stage(stage, video_id=video_id):
            fn(video_id=video_id) if video_id else fn()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="YouTube RAG knowledge base")
    sub = parser.add_subparsers(dest="command")

    p = sub.add_parser("update", help="Sync channel: download new audio and transcribe it locally (GPU)")
    p.add_argument("--channel-url", default="https://www.youtube.com/@zrzjpl")
    p.add_argument("--watch", action="store_true")
    p.add_argument("--interval", type=int, default=3600)

    p = sub.add_parser("add", help="Add a single video: download audio and transcribe it")
    p.add_argument("--video-url", required=True)

    p = sub.add_parser("process", help="Clean transcripts and index them into ChromaDB")
    p.add_argument("--summarize", action="store_true", help="Generate outline summaries before indexing")

    p = sub.add_parser("ask", help="Query the knowledge base")
    p.add_argument("--query", required=True)
    p.add_argument("--top-k", type=int, default=5)

    p = sub.add_parser("search", help="Retrieve matching transcript passages only (no LLM)")
    p.add_argument("--query", required=True)
    p.add_argument("--top-k", type=int, default=8)

    p = sub.add_parser("knowledge", help="Build Buffett-style 6-category knowledge graph")
    p.add_argument("--force", action="store_true", help="Re-extract even if cache exists")
    p.add_argument("--provider", default=None, help="Override LLM_PROVIDER")

    return parser


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
    args = build_parser().parse_args()

    if args.command == "update":
        if args.watch:
            while True:
                sync_channel(args.channel_url)
                run_pipeline(TRANSCRIBE_PIPELINE)
                logging.info("Sleeping %ds until next sync…", args.interval)
                time.sleep(args.interval)
        else:
            sync_channel(args.channel_url)
            run_pipeline(TRANSCRIBE_PIPELINE)

    elif args.command == "add":
        _, video_id = download_audio(args.video_url)
        if video_id:
            run_pipeline(TRANSCRIBE_PIPELINE, video_id=video_id)

    elif args.command == "process":
        run_pipeline(SUMMARY_PROCESS_PIPELINE if args.summarize else PROCESS_PIPELINE)

    elif args.command == "ask":
        print(json.dumps(ask_question(args.query, top_k=args.top_k), ensure_ascii=False, indent=2))

    elif args.command == "search":
        print(search_text(args.query, top_k=args.top_k))

    elif args.command == "knowledge":
        counts = build_knowledge_base(provider=args.provider, force=args.force)
        print(json.dumps(counts, ensure_ascii=False, indent=2))

    else:
        build_parser().print_help()


if __name__ == "__main__":
    main()
