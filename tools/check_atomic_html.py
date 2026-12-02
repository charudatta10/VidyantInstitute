#!/usr/bin/env python3
"""Check that every UI component is a complete, atomic HTML document.

Rules enforced for ``apps/web/components/*.html``:
- full document: doctype, html, head, body, closing html
- inline-only assets: no <link>, no <script src>, no <img src> outside data:
- no external imports or URL assets: no @import, no url(http...)
- no iframes inside a component (the shell owns composition)
- a contract comment declaring @component, @inputs, @outputs
- inline <style> and inline <script>
- storage access only through ``vidyarthi.*`` keys

The shell (``apps/web/index.html``) must reference every component file and no
missing one. Run with ``uv run python tools/check_atomic_html.py``.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "apps" / "web"
COMPONENTS = WEB / "components"

REQUIRED_CONTRACT = ("@component", "@inputs", "@outputs")
EXTERNAL_PATTERNS = {
    "external <link>": re.compile(r"<link\b", re.IGNORECASE),
    "external <script src>": re.compile(r"<script\b[^>]*\bsrc\s*=", re.IGNORECASE),
    "external <img src>": re.compile(r"<img\b[^>]*\bsrc\s*=\s*[\"'](?!data:)", re.IGNORECASE),
    "CSS @import": re.compile(r"@import\b", re.IGNORECASE),
    "CSS url(http)": re.compile(r"url\(\s*[\"']?https?:", re.IGNORECASE),
    "iframe in component": re.compile(r"<iframe\b", re.IGNORECASE),
}
STORAGE_CALL = re.compile(
    r"(?:local|session)Storage\.(?:getItem|setItem|removeItem)\(\s*([\"'])(.*?)\1"
)
COMPONENT_REF = re.compile(r"components/([a-z0-9-]+)\.html")


def check_component(path: Path) -> list[str]:
    errors: list[str] = []
    text = path.read_text(encoding="utf-8")
    lower = text.lower()

    for marker in ("<!doctype html", "<html", "<head", "<body", "</html>"):
        if marker not in lower:
            errors.append(f"missing {marker!r}")

    if "<style" not in lower:
        errors.append("missing inline <style>")
    if "<script" not in lower:
        errors.append("missing inline <script>")

    for label, pattern in EXTERNAL_PATTERNS.items():
        if pattern.search(text):
            errors.append(f"forbidden external reference: {label}")

    for marker in REQUIRED_CONTRACT:
        if marker not in text:
            errors.append(f"missing contract marker {marker}")

    for quote, key in STORAGE_CALL.findall(text):
        if not key.startswith("vidyarthi."):
            errors.append(f"storage key outside vidyarthi.*: {key!r}")

    if "http://" in text or "https://" in text:
        # Runtime provider endpoints and content links are allowed, but no
        # fetched asset may be imported at load time.
        if re.search(r"(?:src|href)\s*=\s*[\"']https?:", text, re.IGNORECASE):
            errors.append("loads an external asset via src/href")

    return errors


def check_shell() -> list[str]:
    errors: list[str] = []
    index = WEB / "index.html"
    if not index.is_file():
        return ["missing apps/web/index.html"]
    text = index.read_text(encoding="utf-8")
    if "<iframe" not in text.lower():
        errors.append("shell does not compose components in an iframe")
    referenced = set(COMPONENT_REF.findall(text))
    present = {path.stem for path in COMPONENTS.glob("*.html")}
    for name in sorted(present - referenced):
        errors.append(f"component not referenced by the shell: {name}")
    for name in sorted(referenced - present):
        errors.append(f"shell references a missing component: {name}")
    return errors


def main() -> int:
    if not COMPONENTS.is_dir():
        print(f"missing component directory: {COMPONENTS}")
        return 1

    failures = 0
    files = sorted(COMPONENTS.glob("*.html"))
    if not files:
        print("no components found")
        return 1

    for path in files:
        errors = check_component(path)
        if errors:
            failures += 1
            print(f"FAIL {path.relative_to(ROOT)}")
            for error in errors:
                print(f"  - {error}")
        else:
            print(f"ok   {path.relative_to(ROOT)}")

    shell_errors = check_shell()
    if shell_errors:
        failures += 1
        print("FAIL apps/web/index.html")
        for error in shell_errors:
            print(f"  - {error}")
    else:
        print("ok   apps/web/index.html")

    print(f"\n{len(files)} components checked, {failures} failing file(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
