"""Copy knowledge vault into Quartz content/ and build the site."""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path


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

    ignore = shutil.ignore_patterns(".obsidian", "cache", "graph", "__pycache__")
    shutil.copytree(knowledge_dir, content_dir, ignore=ignore)
    print(f"Copied knowledge vault to {content_dir}")

    count = sum(1 for _ in content_dir.rglob("*.md"))
    print(f"Total markdown files: {count}")

    if "--build" in sys.argv:
        print("Building Quartz site...")
        result = subprocess.run(
            ["npx", "quartz", "build"],
            cwd=str(site_dir),
            shell=True,
        )
        return result.returncode

    print("Content synced. Run 'npx quartz build' in site/ to build,")
    print("or 'npx quartz build --serve' to preview locally.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
