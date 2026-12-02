"""MOOC package: course manifests and on-disk packages."""

from __future__ import annotations

from pathlib import Path

from vidyarthi_mooc.course import (
    discover_courses,
    iter_course_dirs,
    validate_course_dir,
    validate_course_manifest,
)


def valid_manifest() -> dict:
    return {
        "schema_version": "1.0",
        "id": "vidyarthi:cybersecurity:101",
        "title": "Foundations of Cybersecurity",
        "version": "1.0.0",
        "language": "en",
        "credits": {"value": 2, "system": "vidyarthi-proposed"},
        "modules": [{"id": "security-fundamentals", "path": "lessons/01-foundations"}],
    }


def test_valid_manifest():
    assert validate_course_manifest(valid_manifest()) == []


def test_empty_manifest_reports_required_fields():
    errors = validate_course_manifest({})
    assert any("schema_version" in error for error in errors)
    assert any("title" in error for error in errors)


def test_id_version_and_schema_are_strict():
    bad_id = {**valid_manifest(), "id": "not-a-course-id"}
    bad_version = {**valid_manifest(), "version": "1.0"}
    bad_schema = {**valid_manifest(), "schema_version": "2.0"}
    assert validate_course_manifest(bad_id)
    assert validate_course_manifest(bad_version)
    assert validate_course_manifest(bad_schema)


def test_sample_courses_validate_on_disk():
    assert validate_course_dir("courses/cybersecurity-101") == []
    assert validate_course_dir("courses/vidyarthi-101") == []


def test_catalog_discovers_samples():
    names = [path.name for path in iter_course_dirs("courses")]
    assert names == sorted(names)
    summaries = discover_courses("courses")
    ids = {summary["id"] for summary in summaries}
    assert "vidyarthi:cybersecurity:101" in ids
    assert "vidyarthi:platform:101" in ids
    assert all(summary["modules"] or summary["id"] for summary in summaries)


def test_missing_module_path_is_reported(tmp_path: Path):
    course = tmp_path / "broken"
    course.mkdir()
    (course / "course.json").write_text(
        """{
          "schema_version": "1.0",
          "id": "vidyarthi:test:101",
          "title": "Broken",
          "version": "1.0.0",
          "language": "en",
          "modules": [{"id": "m", "path": "lessons/missing"}]
        }""",
        encoding="utf-8",
    )
    errors = validate_course_dir(course)
    assert any("module path missing" in error for error in errors)


def test_missing_manifest_and_bad_json(tmp_path: Path):
    assert validate_course_dir(tmp_path / "nope")
    broken = tmp_path / "broken"
    broken.mkdir()
    (broken / "course.json").write_text("{not json", encoding="utf-8")
    assert any("not valid JSON" in error for error in validate_course_dir(broken))
