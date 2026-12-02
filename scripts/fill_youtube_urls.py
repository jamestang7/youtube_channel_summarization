"""Fill empty youtube_url fields in video knowledge notes from the filename."""
from __future__ import annotations

import re
import sys
from pathlib import Path

YOUTUBE_BASE = "https://www.youtube.com/watch?v="


def main() -> int:
    project_root = Path(__file__).resolve().parents[1]
    videos_dir = project_root / "data" / "knowledge" / "videos"

    if not videos_dir.is_dir():
        print(f"Videos directory not found: {videos_dir}", file=sys.stderr)
        return 1

    updated = 0
    skipped = 0
    already_filled = 0

    for md_path in sorted(videos_dir.glob("*.md")):
        video_id = md_path.stem
        text = md_path.read_text(encoding="utf-8")

        expected_url = f"{YOUTUBE_BASE}{video_id}"

        if re.search(r'youtube_url:\s*"https?://', text):
            already_filled += 1
            continue

        new_text, count = re.subn(
            r'youtube_url:\s*(""|null)',
            f'youtube_url: "{expected_url}"',
            text,
            count=1,
        )

        if count == 0:
            skipped += 1
            continue

        md_path.write_text(new_text, encoding="utf-8")
        updated += 1

    print(
        f"Done. updated={updated}, already_filled={already_filled}, "
        f"skipped_no_match={skipped}",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
