from __future__ import annotations

import argparse
import sys
from pathlib import Path


CLEANED_SUFFIX = ".cleaned.json"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="List cleaned transcript JSON files without matching knowledge notes."
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Maximum number of unprocessed cleaned JSON paths to print.",
    )
    return parser.parse_args()


def derive_video_id(cleaned_path: Path) -> str:
    name = cleaned_path.name
    if not name.endswith(CLEANED_SUFFIX):
        raise ValueError(f"Unexpected cleaned transcript filename: {name}")
    return name.removesuffix(CLEANED_SUFFIX)


def main() -> int:
    args = parse_args()

    if args.limit is not None and args.limit < 0:
        print("--limit must be zero or greater", file=sys.stderr)
        return 2

    project_root = Path(__file__).resolve().parents[1]
    processed_dir = project_root / "data" / "processed"
    knowledge_video_dir = project_root / "data" / "knowledge" / "videos"

    cleaned_paths = sorted(processed_dir.glob(f"*{CLEANED_SUFFIX}"))

    existing_notes = 0
    unprocessed_paths: list[Path] = []

    for cleaned_path in cleaned_paths:
        video_id = derive_video_id(cleaned_path)
        note_path = knowledge_video_dir / f"{video_id}.md"

        if note_path.exists():
            existing_notes += 1
        else:
            unprocessed_paths.append(cleaned_path)

    paths_to_print = unprocessed_paths[: args.limit]
    for cleaned_path in paths_to_print:
        print(cleaned_path)

    print(
        "Summary: "
        f"total cleaned files={len(cleaned_paths)}, "
        f"existing notes={existing_notes}, "
        f"remaining unprocessed={len(unprocessed_paths)}",
        file=sys.stderr,
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
