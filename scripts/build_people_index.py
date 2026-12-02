"""Scan video knowledge notes and build a people index JSON."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import yaml


def extract_frontmatter(text: str) -> dict | None:
    m = re.match(r"^---\n(.*?)\n---", text, re.DOTALL)
    if not m:
        return None
    try:
        return yaml.safe_load(m.group(1))
    except yaml.YAMLError:
        return None


def extract_wikilinks_from_section(text: str, heading: str) -> list[str]:
    """Extract [[Name]] links from a specific ## section."""
    pattern = rf"^## {re.escape(heading)}\s*\n(.*?)(?=\n## |\Z)"
    m = re.search(pattern, text, re.MULTILINE | re.DOTALL)
    if not m:
        return []
    section = m.group(1)
    return re.findall(r"\[\[([^\]|]+?)(?:\|[^\]]+)?\]\]", section)


def main() -> int:
    project_root = Path(__file__).resolve().parents[1]
    videos_dir = project_root / "data" / "knowledge" / "videos"
    output_path = project_root / "data" / "knowledge" / "graph" / "people_index.json"

    if not videos_dir.is_dir():
        print(f"Videos directory not found: {videos_dir}", file=sys.stderr)
        return 1

    output_path.parent.mkdir(parents=True, exist_ok=True)

    people_data: dict[str, dict] = {}

    for md_path in sorted(videos_dir.glob("*.md")):
        text = md_path.read_text(encoding="utf-8")
        fm = extract_frontmatter(text)
        if not fm:
            continue

        video_id = fm.get("video_id", md_path.stem)
        title = fm.get("title", "")
        yaml_people = fm.get("people", []) or []

        wikilink_people = extract_wikilinks_from_section(text, "关键人物")

        all_people = set()
        for name in yaml_people:
            if isinstance(name, str) and len(name) >= 2:
                all_people.add(name.strip())
        for name in wikilink_people:
            name = name.strip()
            if len(name) >= 2:
                all_people.add(name)

        for person in all_people:
            if person not in people_data:
                people_data[person] = {
                    "name": person,
                    "count": 0,
                    "videos": [],
                    "co_people": [],
                }
            people_data[person]["count"] += 1
            people_data[person]["videos"].append({
                "video_id": video_id,
                "title": title,
            })

        people_list = sorted(all_people)
        for person in people_list:
            co = [p for p in people_list if p != person]
            existing = set(people_data[person]["co_people"])
            for c in co:
                if c not in existing:
                    people_data[person]["co_people"].append(c)
                    existing.add(c)

    for entry in people_data.values():
        entry["videos"].sort(key=lambda v: v["video_id"])
        entry["co_people"].sort()

    sorted_people = dict(
        sorted(people_data.items(), key=lambda x: -x[1]["count"])
    )

    output_path.write_text(
        json.dumps(sorted_people, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    total = len(sorted_people)
    multi = sum(1 for v in sorted_people.values() if v["count"] >= 2)
    print(
        f"Done. total_people={total}, appearing_in_2+_videos={multi}, "
        f"output={output_path}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
