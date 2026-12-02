"""Exam package: portable jobs, rubrics, and evidence reports."""

from __future__ import annotations

from vidyarthi_exam.assessment import (
    AssessmentJob,
    Rubric,
    apply_rubric,
    build_result_report,
    validate_job,
    validate_report,
)


def valid_job() -> dict:
    return {
        "schema_version": "1.0",
        "job_id": "job-001",
        "course_id": "vidyarthi:cybersecurity:101",
        "course_revision": "approved-revision-id",
        "submission_id": "submission-001",
        "runner": "wasm",
        "tests": ["assessments/tests/basic.json"],
        "limits": {"timeout_seconds": 30, "memory_mb": 128, "network": False},
    }


def test_valid_job():
    assert validate_job(valid_job()) == []


def test_network_must_be_denied():
    job = {**valid_job(), "limits": {"network": True}}
    assert any("network" in error for error in validate_job(job))


def test_runner_and_schema_are_validated():
    assert validate_job({**valid_job(), "runner": "docker"})
    assert validate_job({**valid_job(), "schema_version": "2.0"})
    assert validate_job({**valid_job(), "tests": []})


def test_default_limits():
    data = valid_job()
    data.pop("limits")
    job = AssessmentJob.model_validate(data)
    assert job.limits.network is False
    assert job.limits.timeout_seconds == 30


def test_rubric_scores_and_threshold():
    score, rationale = apply_rubric(
        [{"name": "a", "passed": True}, {"name": "b", "passed": False}],
        {"weights": {"a": 1.0, "b": 1.0}, "pass_threshold": 60},
    )
    assert score == 50.0
    assert "FAIL" in rationale
    score, rationale = apply_rubric(
        [{"name": "a", "passed": True}],
        Rubric(weights={"a": 1.0}, pass_threshold=50),
    )
    assert score == 100.0
    assert "PASS" in rationale


def test_report_fields_and_hash():
    report = build_result_report(
        submission_bytes=b"demo",
        course_revision="r",
        test_version="t",
        rubric_version="rb",
        runner="wasm",
        runtime_version="v",
        limits=None,
        test_outcomes=[{"name": "a", "passed": True}],
        rubric={"weights": {"a": 1}, "pass_threshold": 60},
    )
    assert report.score == 100.0
    assert len(report.submission_hash) == 64
    assert report.signing_identity == "unauthorized-local-preview"
    assert validate_report(report.model_dump(mode="json")) == []
    assert validate_report({}) != []
