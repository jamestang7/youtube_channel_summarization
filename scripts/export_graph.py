"""Export knowledge vault data into graph nodes.json and edges.json."""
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


def main() -> int:
    project_root = Path(__file__).resolve().parents[1]
    videos_dir = project_root / "data" / "knowledge" / "videos"
    people_dir = project_root / "data" / "knowledge" / "people"
    graph_dir = project_root / "data" / "knowledge" / "graph"
    graph_dir.mkdir(parents=True, exist_ok=True)

    nodes: list[dict] = []
    edges: list[dict] = []
    node_ids: set[str] = set()

    tag_counts: dict[str, int] = {}

    for md_path in sorted(videos_dir.glob("*.md")):
        text = md_path.read_text(encoding="utf-8")
        fm = extract_frontmatter(text)
        if not fm:
            continue

        video_id = fm.get("video_id", md_path.stem)
        title = fm.get("title", "")
        nid = f"video:{video_id}"

        if nid not in node_ids:
            nodes.append({
                "id": nid,
                "label": title[:60] if title else video_id,
                "kind": "video",
                "categoryLabel": "视频",
                "video_id": video_id,
            })
            node_ids.add(nid)

        for person in fm.get("people", []) or []:
            if not isinstance(person, str) or len(person) < 2:
                continue
            pid = f"person:{person}"
            edges.append({
                "source": nid,
                "target": pid,
                "relation": "mentions",
            })

        for tag in fm.get("tags", []) or []:
            if not isinstance(tag, str) or len(tag) < 2:
                continue
            tid = f"tag:{tag}"
            tag_counts[tag] = tag_counts.get(tag, 0) + 1
            edges.append({
                "source": nid,
                "target": tid,
                "relation": "tagged",
            })

    for md_path in sorted(people_dir.glob("*.md")):
        text = md_path.read_text(encoding="utf-8")
        fm = extract_frontmatter(text)
        if not fm:
            continue

        name = fm.get("name", md_path.stem)
        pid = f"person:{name}"
        if pid not in node_ids:
            nodes.append({
                "id": pid,
                "label": name,
                "kind": "person",
                "categoryLabel": "人物",
            })
            node_ids.add(pid)

    # Ensure person nodes referenced by edges also exist
    person_edge_targets = {
        e["target"] for e in edges if e["target"].startswith("person:")
    }
    for pid in person_edge_targets:
        if pid not in node_ids:
            name = pid.removeprefix("person:")
            nodes.append({
                "id": pid,
                "label": name,
                "kind": "person",
                "categoryLabel": "人物",
            })
            node_ids.add(pid)

    for tag, count in sorted(tag_counts.items(), key=lambda x: -x[1]):
        tid = f"tag:{tag}"
        if tid not in node_ids:
            nodes.append({
                "id": tid,
                "label": tag,
                "kind": "tag",
                "categoryLabel": "标签",
                "count": count,
            })
            node_ids.add(tid)

    # Deduplicate edges
    seen_edges: set[tuple] = set()
    unique_edges: list[dict] = []
    for e in edges:
        key = (e["source"], e["target"], e["relation"])
        if key not in seen_edges:
            unique_edges.append(e)
            seen_edges.add(key)

    nodes_path = graph_dir / "nodes.json"
    edges_path = graph_dir / "edges.json"

    nodes_path.write_text(
        json.dumps(nodes, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    edges_path.write_text(
        json.dumps(unique_edges, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print(
        f"Done. nodes={len(nodes)}, edges={len(unique_edges)}, "
        f"output_dir={graph_dir}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
