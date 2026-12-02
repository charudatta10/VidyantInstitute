#!/usr/bin/env python3
"""Build the static GitHub Pages site from the atomic web UI.

The UI is already build-free, so the build is a copy plus a check. This keeps
Pages deterministic and proves every component is independently openable.

Run with ``uv run python tools/build_pages.py`` (output: ``site/``).
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_atomic_html import main as check_ui  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "apps" / "web"
SITE = ROOT / "site"


def build() -> int:
    if check_ui() != 0:
        print("refusing to build: atomic UI checks failed")
        return 1

    if SITE.exists():
        shutil.rmtree(SITE)
    shutil.copytree(WEB, SITE)
    (SITE / ".nojekyll").write_text("", encoding="utf-8")

    pages = sorted(path.relative_to(SITE).as_posix() for path in SITE.rglob("*.html"))
    print(f"built {SITE.relative_to(ROOT)} with {len(pages)} HTML page(s)")
    for page in pages:
        print(f"  {page}")
    return 0


if __name__ == "__main__":
    sys.exit(build())
