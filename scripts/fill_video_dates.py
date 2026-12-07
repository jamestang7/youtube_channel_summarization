"""Write the YouTube upload date (from project.db) into each video note's frontmatter as `date:`."""
from __future__ import annotations

import re
import sqlite3
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from youtube_rag.core import config  # noqa: E402


def main() -> int:
    videos_dir = PROJECT_ROOT / "data" / "knowledge" / "videos"
    if not videos_dir.is_dir():
        print(f"Videos directory not found: {videos_dir}", file=sys.stderr)
        return 1

    conn = sqlite3.connect(config.DB_FILE)
    try:
        upload_dates = dict(conn.execute("SELECT video_id, upload_date FROM videos").fetchall())
    finally:
        conn.close()

    added = fixed = unchanged = missing = 0
    for md_path in sorted(videos_dir.glob("*.md")):
        raw = str(upload_dates.get(md_path.stem) or "")
        if not re.fullmatch(r"\d{8}", raw):
            missing += 1
            continue
        iso = f"{raw[:4]}-{raw[4:6]}-{raw[6:]}"
        text = md_path.read_text(encoding="utf-8")
        line = f"date: {iso}"

        if re.search(r"^date:.*$", text, flags=re.M):
            new_text = re.sub(r"^date:.*$", line, text, count=1, flags=re.M)
            if new_text == text:
                unchanged += 1
                continue
            fixed += 1
        else:
            new_text, n = re.subn(r"^(youtube_url:.*)$", rf"\1\n{line}", text, count=1, flags=re.M)
            if n == 0:
                missing += 1
                continue
            added += 1
        md_path.write_text(new_text, encoding="utf-8")

    print(f"Done. added={added}, fixed={fixed}, unchanged={unchanged}, skipped_no_date_or_url={missing}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
