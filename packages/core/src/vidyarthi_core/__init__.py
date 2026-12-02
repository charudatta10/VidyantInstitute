"""Vidyarthi core - shared contracts and primitives.

This package is the only package every feature package may import. It contains
no domain workflow of its own: just the vocabulary (contracts), Ed25519
identity primitives, and the BYOK provider adapter.

Atomic files:
- contracts.py  shared Pydantic models (Limits, CourseRef, Outcome, Evidence)
- identity.py   canonical JSON + Ed25519 sign/verify (stdlib fallback)
- ai.py         BYOK provider configuration, disclosure, tutor messages
"""

from __future__ import annotations

__version__ = "0.4.0"
SPEC_VERSION = "Vidyarthi v0.4 (2026-12-02)"
