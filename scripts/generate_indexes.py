"""Generate Obsidian index pages for the knowledge vault."""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from datetime import date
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


def build_video_index(videos_dir: Path) -> str:
    entries = []
    for md_path in sorted(videos_dir.glob("*.md")):
        text = md_path.read_text(encoding="utf-8")
        fm = extract_frontmatter(text)
        if not fm:
            continue
        video_id = fm.get("video_id", md_path.stem)
        title = fm.get("title", video_id)
        url = fm.get("youtube_url", "")
        people_count = len(fm.get("people", []) or [])
        entries.append((video_id, title, url, people_count))

    lines = [
        "---",
        "type: index",
        'title: "视频索引"',
        "---",
        "",
        "# 视频索引",
        "",
        f"共 **{len(entries)}** 个视频知识笔记。",
        "",
        "| 视频 | 涉及人物数 | YouTube |",
        "|------|-----------|---------|",
    ]
    for vid, title, url, pc in entries:
        short = title[:50] + "..." if len(title) > 50 else title
        link = f"[[videos/{vid}|{short}]]"
        yt = f"[链接]({url})" if url else ""
        lines.append(f"| {link} | {pc} | {yt} |")

    lines.append("")
    return "\n".join(lines) + "\n"


def build_people_index(index_path: Path) -> str:
    with open(index_path, encoding="utf-8") as f:
        data = json.load(f)

    qualified = [v for v in data.values() if v["count"] >= 2]
    lines = [
        "---",
        "type: index",
        'title: "人物索引"',
        "---",
        "",
        "# 人物索引",
        "",
        f"共 **{len(qualified)}** 位人物（出现在2个以上视频中）。",
        "",
        "| 人物 | 出现视频数 |",
        "|------|-----------|",
    ]
    for name, entry in data.items():
        if entry["count"] < 2:
            continue
        lines.append(f"| [[{name}]] | {entry['count']} |")

    lines.append("")
    return "\n".join(lines) + "\n"


def build_tag_index(videos_dir: Path) -> str:
    tag_counter: Counter[str] = Counter()
    for md_path in sorted(videos_dir.glob("*.md")):
        text = md_path.read_text(encoding="utf-8")
        fm = extract_frontmatter(text)
        if not fm:
            continue
        for tag in fm.get("tags", []) or []:
            if isinstance(tag, str) and len(tag) >= 2:
                tag_counter[tag] += 1

    lines = [
        "---",
        "type: index",
        'title: "主题索引"',
        "---",
        "",
        "# 主题索引",
        "",
        f"共 **{len(tag_counter)}** 个标签主题。",
        "",
        "| 标签 | 视频数 |",
        "|------|--------|",
    ]
    for tag, count in tag_counter.most_common():
        lines.append(f"| #{tag} | {count} |")

    lines.append("")
    return "\n".join(lines) + "\n"


def build_changelog() -> str:
    today = date.today().isoformat()
    return f"""---
type: changelog
title: "更新日志"
---

# 更新日志

## {today}

### 新增
- 生成视频索引、人物索引、主题索引页面
- 为所有视频笔记填充 YouTube 链接
- 生成 253 个人物笔记（出现在 2 个以上视频中）
- 重建知识图谱数据（nodes.json, edges.json）

### 修复
- 删除并重新生成了低质量的自动人物笔记和事件笔记
- 统一 youtube_url 格式（修复 null 和空字符串）

### 待办
- 人工丰富高频人物的简介内容
- 建立事件笔记和组织笔记
- 部署为可分享的网站（Quartz 或自定义）
"""


def main() -> int:
    project_root = Path(__file__).resolve().parents[1]
    videos_dir = project_root / "data" / "knowledge" / "videos"
    people_index_path = project_root / "data" / "knowledge" / "graph" / "people_index.json"
    indexes_dir = project_root / "data" / "knowledge" / "indexes"
    indexes_dir.mkdir(parents=True, exist_ok=True)

    video_idx = build_video_index(videos_dir)
    (indexes_dir / "视频索引.md").write_text(video_idx, encoding="utf-8")

    if people_index_path.exists():
        people_idx = build_people_index(people_index_path)
        (indexes_dir / "人物索引.md").write_text(people_idx, encoding="utf-8")

    tag_idx = build_tag_index(videos_dir)
    (indexes_dir / "主题索引.md").write_text(tag_idx, encoding="utf-8")

    changelog = build_changelog()
    changelog_path = project_root / "data" / "knowledge" / "changelog.md"
    changelog_path.write_text(changelog, encoding="utf-8")

    print("Done. Created video index, people index, tag index, changelog.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
