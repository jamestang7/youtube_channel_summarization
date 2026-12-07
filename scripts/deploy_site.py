"""Copy knowledge vault into Quartz content/ and build the site."""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path


def takeaway(text: str, limit: int = 90) -> str:
    """First informative sentence of the 核心论点 section (wikilinks flattened) for the card summary."""
    m = re.search(r"^## 核心论点[ \t]*\n+(.+?)(?:\n\n|\n## |\Z)", text, re.S | re.M)
    if not m:
        return ""
    t = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", " ".join(m.group(1).split()))
    sentences = [x for x in t.split("。") if x.strip()]
    filler = re.compile(r"^(这是|这期|本期|本场|本视频)")
    first = next((x for x in sentences if not (filler.match(x) and len(x) < 25)), sentences[0] if sentences else "")
    return first if len(first) <= limit else first[:limit].rstrip("，、；") + "…"


def add_descriptions(videos_dir: Path) -> int:
    """Write `description:` frontmatter (the card summary) into the site copy of each video note."""
    n = 0
    for md in videos_dir.glob("*.md"):
        text = md.read_text(encoding="utf-8")
        desc = takeaway(text)
        if not desc or not text.startswith("---\n"):
            continue
        head, sep, rest = text[4:].partition("\n---")
        if not sep or "\ndescription:" in "\n" + head:
            continue
        safe = desc.replace("\\", "\\\\").replace('"', '\\"')
        md.write_text(f'---\n{head}\ndescription: "{safe}"\n---{rest}', encoding="utf-8")
        n += 1
    return n


def main() -> int:
    project_root = Path(__file__).resolve().parents[1]
    knowledge_dir = project_root / "data" / "knowledge"
    site_dir = project_root / "site"
    content_dir = site_dir / "content"

    if not site_dir.is_dir():
        print(f"Quartz site directory not found: {site_dir}", file=sys.stderr)
        return 1

    if content_dir.exists():
        shutil.rmtree(content_dir)

    ignore = shutil.ignore_patterns(".obsidian", "cache", "graph", "timelines", "__pycache__")
    shutil.copytree(knowledge_dir, content_dir, ignore=ignore)

    # Drop the auto-generated boilerplate intro on person pages.
    for md in (content_dir / "people").glob("*.md"):
        text = md.read_text(encoding="utf-8")
        cleaned = re.sub(r"## 简介\s*\n+此条目根据视频知识笔记自动生成[^\n]*\n+", "", text)
        if cleaned != text:
            md.write_text(cleaned, encoding="utf-8")

    print(f"Added card summaries to {add_descriptions(content_dir / 'videos')} video notes")

    # The home page is just the newest-videos feed (rendered by the VideoFeed component).
    (content_dir / "index.md").write_text('---\ntitle: "最新视频"\n---\n', encoding="utf-8")

    # The videos/ folder page (sorted by date) is the 视频索引.
    (content_dir / "videos" / "index.md").write_text(
        '---\ntitle: "视频索引"\n---\n\n按上传时间倒序排列。\n', encoding="utf-8"
    )
    print(f"Copied knowledge vault to {content_dir}")

    count = sum(1 for _ in content_dir.rglob("*.md"))
    print(f"Total markdown files: {count}")

    if "--build" in sys.argv or "--serve" in sys.argv:
        print("Building Quartz site...")
        result = subprocess.run(
            ["npx", "quartz", "build"],
            cwd=str(site_dir),
            shell=True,
        )
        if result.returncode != 0 or "--serve" not in sys.argv:
            return result.returncode
        serve(site_dir / "public")
        return 0

    print("Content synced. Run with --serve to build and preview at http://localhost:8080,")
    print("or --build to only build.")
    return 0


def serve(public_dir: Path, port: int = 8080) -> None:
    """Serve the built site with Quartz-style clean URLs (/videos/x -> videos/x.html).

    Used instead of `quartz build --serve`, whose file watcher crashes on Windows.
    """
    import functools
    import http.server
    import os

    class CleanUrlHandler(http.server.SimpleHTTPRequestHandler):
        def translate_path(self, path: str) -> str:
            full = super().translate_path(path)
            if not os.path.exists(full) and os.path.exists(full + ".html"):
                return full + ".html"
            return full

        def log_message(self, *args) -> None:
            pass

    handler = functools.partial(CleanUrlHandler, directory=str(public_dir))
    print(f"Serving {public_dir} at http://localhost:{port}  (Ctrl+C to stop)")
    with http.server.ThreadingHTTPServer(("127.0.0.1", port), handler) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    raise SystemExit(main())
