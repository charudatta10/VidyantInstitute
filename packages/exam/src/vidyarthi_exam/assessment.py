"""Assessment job and result handling - Vidyarthi section 5.

One atomic file, one responsibility: validate a portable assessment job, apply
a published rubric, and build an evidence report. Pipelight provides CI
orchestration; this module is the application-level contract that an adapter
translates into executable steps (section 5.3).

Trust separation (section 5.2): a test runner establishes that tests passed. It
cannot establish authorship, rubric validity, or degree entitlement. WASM alone
is not a complete sandbox (section 5.5): resource limits plus denied network and
filesystem access are mandatory.
"""

from __future__ import annotations

import hashlib
import time
from typing import Any, Sequence

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
    field_validator,
    model_validator,
)

from vidyarthi_core.contracts import Limits, RunnerKind

SCHEMA_VERSION = "1.0"
VALID_RUNNERS: tuple[str, ...] = ("wasm", "rust-restricted", "isolated")
REQUIRED_JOB_FIELDS = (
    "schema_version",
    "job_id",
    "course_id",
    "course_revision",
    "submission_id",
    "runner",
    "tests",
)
REQUIRED_REPORT_FIELDS = (
    "submission_hash",
    "course_revision",
    "test_version",
    "rubric_version",
    "runner",
    "runtime_version",
    "limits",
    "test_outcomes",
    "score",
    "grading_rationale",
    "signing_identity",
    "timestamp",
)
DEFAULT_LIMITS = {"timeout_seconds": 30, "memory_mb": 128, "network": False}


class TestOutcome(BaseModel):
    """One deterministic test result."""

    model_config = ConfigDict(extra="allow")

    name: str = Field(min_length=1)
    passed: bool
    detail: str | None = None


class Rubric(BaseModel):
    """A published rubric: per-test weights and a pass threshold."""

    model_config = ConfigDict(extra="allow")

    weights: dict[str, float] = Field(default_factory=dict)
    pass_threshold: float = 60


class AssessmentJob(BaseModel):
    """Strict wire contract for a portable assessment job (section 5.3)."""

    model_config = ConfigDict(extra="allow")

    schema_version: str
    job_id: str
    course_id: str
    course_revision: str
    submission_id: str
    runner: RunnerKind
    tests: list[str] = Field(min_length=1)
    limits: Limits = Field(default_factory=Limits)

    @field_validator("schema_version")
    @classmethod
    def _schema_version(cls, value: str) -> str:
        if value != SCHEMA_VERSION:
            raise ValueError(f"unsupported schema_version: {value!r}")
        return value

    @field_validator("runner")
    @classmethod
    def _runner(cls, value: str) -> str:
        if value not in VALID_RUNNERS:
            raise ValueError(f"unsupported runner: {value!r} (expected one of {VALID_RUNNERS})")
        return value

    @model_validator(mode="after")
    def _deny_network(self) -> "AssessmentJob":
        if self.limits.network is not False:
            raise ValueError(
                "default assessment jobs must deny network access "
                "(limits.network=false, section 5.5)"
            )
        return self


class AssessmentReport(BaseModel):
    """Strict wire contract for an unsigned assessment report (section 5.5)."""

    model_config = ConfigDict(extra="allow")

    submission_hash: str
    course_revision: str
    test_version: str
    rubric_version: str
    runner: str
    runtime_version: str
    limits: Limits
    test_outcomes: list[TestOutcome]
    score: float
    grading_rationale: str
    signing_identity: str
    timestamp: int


def _job_errors(exc: ValidationError) -> list[str]:
    out: list[str] = []
    for err in exc.errors():
        loc = ".".join(str(part) for part in err["loc"]) or "<root>"
        if err["type"] == "missing":
            out.append(f"missing required field: {loc}")
        else:
            out.append(f"{loc}: {err['msg']}")
    return out


def validate_job(job: dict[str, Any]) -> list[str]:
    """Return a list of validation errors (empty = valid)."""

    try:
        AssessmentJob.model_validate(job)
    except ValidationError as exc:
        return _job_errors(exc)
    return []


def _normalise_outcomes(
    test_outcomes: Sequence[TestOutcome | dict[str, Any]],
) -> list[TestOutcome]:
    return [
        outcome if isinstance(outcome, TestOutcome) else TestOutcome.model_validate(outcome)
        for outcome in test_outcomes
    ]


def apply_rubric(
    test_outcomes: Sequence[TestOutcome | dict[str, Any]],
    rubric: Rubric | dict[str, Any] | None,
) -> tuple[float, str]:
    """Apply a published rubric to test outcomes.

    Returns ``(score 0-100, rationale)``.
    """

    parsed_rubric = rubric if isinstance(rubric, Rubric) else Rubric.model_validate(rubric or {})
    outcomes = _normalise_outcomes(test_outcomes)

    weights = parsed_rubric.weights or {}
    total = sum(weights.values()) or 1.0
    earned = 0.0
    details: list[str] = []
    for outcome in outcomes:
        weight = float(weights.get(outcome.name, 1.0))
        if outcome.passed:
            earned += weight
        details.append(
            f"{outcome.name}: {'pass' if outcome.passed else 'fail'} (weight {weight})"
        )
    score = round(100.0 * earned / total, 2)
    verdict = "PASS" if score >= parsed_rubric.pass_threshold else "FAIL"
    rationale = f"{verdict} - score {score} vs threshold {parsed_rubric.pass_threshold}; " + "; ".join(details)
    return score, rationale


def build_result_report(
    *,
    submission_bytes: bytes,
    course_revision: str,
    test_version: str,
    rubric_version: str,
    runner: str,
    runtime_version: str,
    limits: Limits | dict[str, Any] | None,
    test_outcomes: Sequence[TestOutcome | dict[str, Any]],
    rubric: Rubric | dict[str, Any] | None = None,
    signing_identity: str = "unauthorized-local-preview",
) -> AssessmentReport:
    """Build an unsigned assessment report. Signing is a separate component."""

    score, rationale = apply_rubric(test_outcomes, rubric)
    parsed_limits = limits if isinstance(limits, Limits) else Limits.model_validate(limits or {})
    return AssessmentReport(
        submission_hash=hashlib.sha256(submission_bytes).hexdigest(),
        course_revision=course_revision,
        test_version=test_version,
        rubric_version=rubric_version,
        runner=runner,
        runtime_version=runtime_version,
        limits=parsed_limits,
        test_outcomes=_normalise_outcomes(test_outcomes),
        score=score,
        grading_rationale=rationale,
        signing_identity=signing_identity,
        timestamp=int(time.time()),
    )


def validate_report(report: dict[str, Any]) -> list[str]:
    """Return missing/invalid fields for a report (empty = valid)."""

    try:
        AssessmentReport.model_validate(report)
    except ValidationError as exc:
        return _job_errors(exc)
    return []
