#!/usr/bin/env python3
"""Enforce the monorepo dependency rule.

- ``packages/core`` may import only itself (and third-party/stdlib).
- feature packages (mooc, exam, credentials, p2p) may import only ``core``
  and themselves.
- ``apps/*`` may import every package; apps are composition roots.

Run with ``uv run python tools/check_imports.py``.
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGES = ROOT / "packages"
APPS = ROOT / "apps"

PACKAGE_NAMES = {
    "core": "vidyarthi_core",
    "mooc": "vidyarthi_mooc",
    "exam": "vidyarthi_exam",
    "credentials": "vidyarthi_credentials",
    "p2p": "vidyarthi_p2p",
}
FEATURES = {"mooc", "exam", "credentials", "p2p"}
ALL_PACKAGES = set(PACKAGE_NAMES.values())


def imported_roots(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    roots: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                continue
            if node.module:
                roots.add(node.module.split(".")[0])
    return roots


def owner_for(path: Path) -> tuple[str, str] | None:
    """Return ``(package_dir, own_module)`` for a source file."""
    for directory, module in PACKAGE_NAMES.items():
        root = PACKAGES / directory / "src" / module
        if root in path.parents:
            return directory, module
    if APPS in path.parents:
        return "app", "app"
    return None


def check_file(path: Path) -> list[str]:
    owner = owner_for(path)
    if owner is None:
        return []
    directory, own_module = owner
    errors: list[str] = []
    roots = imported_roots(path)

    if "src.vidyarthi" in path.read_text(encoding="utf-8"):
        errors.append("legacy 'src.vidyarthi' import reference")
    if "vidyarthi.byok" in path.read_text(encoding="utf-8"):
        errors.append("legacy 'vidyarthi.byok' import reference")

    if directory == "app":
        return errors

    for root in roots & ALL_PACKAGES:
        if directory == "core":
            if root != own_module:
                errors.append(f"core imports feature package {root}")
        elif root not in ("vidyarthi_core", own_module):
            errors.append(f"{directory} imports sibling feature package {root}")

    return errors


def main() -> int:
    files = sorted(PACKAGES.rglob("*.py")) + sorted(APPS.rglob("*.py"))
    failures = 0
    for path in files:
        errors = check_file(path)
        if errors:
            failures += 1
            print(f"FAIL {path.relative_to(ROOT)}")
            for error in errors:
                print(f"  - {error}")
        else:
            print(f"ok   {path.relative_to(ROOT)}")
    print(f"\n{len(files)} files checked, {failures} violation(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
