"""One command: refresh vault indexes, rebuild the entity graph, and sync the Quartz site content.

Usage: uv run python scripts/publish_site.py [--skip-knowledge] [--serve]
--skip-knowledge skips `youtube-rag knowledge` (the only step that calls an LLM API).
--serve builds the Quartz site and previews it at http://localhost:8080.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"


def main() -> int:
    steps = [
        ("video dates", [sys.executable, str(SCRIPTS / "fill_video_dates.py")]),
        ("people index", [sys.executable, str(SCRIPTS / "build_people_index.py")]),
        ("people notes", [sys.executable, str(SCRIPTS / "generate_people_notes.py")]),
        ("indexes", [sys.executable, str(SCRIPTS / "generate_indexes.py")]),
    ]
    if "--skip-knowledge" not in sys.argv:
        steps.append(("knowledge graph", [sys.executable, "-m", "youtube_rag.main", "knowledge"]))
    deploy = [sys.executable, str(SCRIPTS / "deploy_site.py")]
    if "--serve" in sys.argv:
        deploy.append("--serve")
    steps.append(("deploy to site", deploy))

    for name, cmd in steps:
        print(f"\n=== {name} ===", flush=True)
        if subprocess.run(cmd, cwd=ROOT).returncode != 0:
            print(f"Step failed: {name}", file=sys.stderr)
            return 1

    print("\nDone. Preview with: uv run python scripts/deploy_site.py --serve")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
