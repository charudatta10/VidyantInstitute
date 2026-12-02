"""Shared domain contracts - Vidyarthi core.

One atomic file, one responsibility: the small vocabulary shared by the
feature packages. Feature packages may import this module; they may not
import one another.

Design rules:
- Pydantic models are the wire contract at every package boundary.
- ``extra="forbid"`` by default so unknown fields fail loudly. Callers that
  must preserve forward-compatible payloads opt in explicitly.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

CredentialKind = Literal["community", "institution", "legally-recognized"]
RunnerKind = Literal["wasm", "rust-restricted", "isolated"]

CREDENTIAL_KINDS: tuple[str, ...] = ("community", "institution", "legally-recognized")
RUNNER_KINDS: tuple[str, ...] = ("wasm", "rust-restricted", "isolated")


class Limits(BaseModel):
    """Resource limits for a restricted assessment run (section 5.5)."""

    model_config = ConfigDict(extra="forbid")

    timeout_seconds: int = Field(default=30, ge=1, le=3600)
    memory_mb: int = Field(default=128, ge=16, le=65536)
    network: bool = False


class CourseRef(BaseModel):
    """A course identity pinned to one revision."""

    model_config = ConfigDict(extra="forbid")

    course_id: str = Field(min_length=1)
    course_revision: str = Field(min_length=1)


class Outcome(BaseModel):
    """A single, evidence-bound learning outcome."""

    model_config = ConfigDict(extra="forbid")

    outcome_id: str = Field(min_length=1)
    statement: str = Field(min_length=1)


class Evidence(BaseModel):
    """A pointer to immutable evidence for a claimed outcome."""

    model_config = ConfigDict(extra="forbid")

    evidence_ref: str = Field(min_length=1)
    submission_hash: str | None = None
    at: int | None = None


def dump(model: BaseModel) -> dict[str, Any]:
    """Serialize a contract to plain JSON-compatible data."""

    return model.model_dump(mode="json", exclude_none=True)
