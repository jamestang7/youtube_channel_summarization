"""Generate Obsidian-style people notes from people_index.json."""
from __future__ import annotations

import json
import sys
from pathlib import Path

MIN_VIDEO_COUNT = 2
MAX_CO_PEOPLE = 15


def sanitize_filename(name: str) -> str:
    """Remove characters that are unsafe in filenames."""
    for ch in r'<>:"/\|?*':
        name = name.replace(ch, "")
    return name.strip()


def build_note(entry: dict) -> str:
    name = entry["name"]
    videos = entry["videos"]
    co_people = entry["co_people"][:MAX_CO_PEOPLE]

    tags_section = "  - person"
    people_yaml = f'  - "{name}"' if name else ""

    lines = [
        "---",
        "type: person",
        f'name: "{name}"',
        "aliases: []",
        "tags:",
        tags_section,
        "related_people:",
    ]
    for cp in co_people[:5]:
        lines.append(f'  - "{cp}"')
    lines.append("---")
    lines.append("")
    lines.append(f"# {name}")
    lines.append("")
    lines.append("## 简介")
    lines.append("此条目根据视频知识笔记自动生成，后续可人工补充。")
    lines.append("")
    lines.append("## 相关视频")
    for v in videos:
        vid = v["video_id"]
        title = v["title"]
        short_title = title[:60] + "..." if len(title) > 60 else title
        lines.append(f"- [[videos/{vid}|{short_title}]]")
    lines.append("")
    lines.append("## 相关人物")
    for cp in co_people:
        lines.append(f"- [[{cp}]]")
    lines.append("")

    return "\n".join(lines) + "\n"


def main() -> int:
    project_root = Path(__file__).resolve().parents[1]
    index_path = project_root / "data" / "knowledge" / "graph" / "people_index.json"
    people_dir = project_root / "data" / "knowledge" / "people"

    if not index_path.exists():
        print(
            f"people_index.json not found: {index_path}. "
            "Run build_people_index.py first.",
            file=sys.stderr,
        )
        return 1

    people_dir.mkdir(parents=True, exist_ok=True)

    with open(index_path, encoding="utf-8") as f:
        people_data = json.load(f)

    created = 0
    skipped_low = 0
    skipped_exists = 0

    for name, entry in people_data.items():
        if entry["count"] < MIN_VIDEO_COUNT:
            skipped_low += 1
            continue

        safe_name = sanitize_filename(name)
        if not safe_name:
            continue

        note_path = people_dir / f"{safe_name}.md"
        if note_path.exists():
            skipped_exists += 1
            continue

        content = build_note(entry)
        note_path.write_text(content, encoding="utf-8")
        created += 1

    print(
        f"Done. created={created}, skipped_low_count={skipped_low}, "
        f"skipped_exists={skipped_exists}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
