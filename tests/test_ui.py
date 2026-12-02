"""Atomic UI: every component is a complete, independent single-file document."""

from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMPONENTS = ROOT / "apps" / "web" / "components"


def load_checker():
    path = ROOT / "tools" / "check_atomic_html.py"
    spec = importlib.util.spec_from_file_location("check_atomic_html", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_thirteen_components_exist():
    files = sorted(COMPONENTS.glob("*.html"))
    assert len(files) == 13
    names = {path.stem for path in files}
    assert names == {
        "assessment",
        "catalog",
        "credential-issue",
        "credential-verify",
        "lesson",
        "profile",
        "progress",
        "quiz",
        "reputation",
        "roles",
        "settings",
        "sync",
        "tutor",
    }


def test_every_component_is_atomic():
    checker = load_checker()
    for path in sorted(COMPONENTS.glob("*.html")):
        assert checker.check_component(path) == [], path.name


def test_shell_references_every_component():
    checker = load_checker()
    assert checker.check_shell() == []
