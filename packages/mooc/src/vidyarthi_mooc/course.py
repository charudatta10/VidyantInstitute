"""Course manifest validation - Vidyarthi section 3.

One atomic file, one responsibility: parse and validate a versioned course
package. A course is a repository-native academic package, not a database row.

Reference layout (section 3.2)::

    course/
      course.json
      syllabus.md
      prerequisites.md
      lessons/01-foundations/{lesson.md,slides.md,quiz.json,exercises/,assets/}
      assessments/{rubric.json,tests/,project.md}
      projects/ papers/ discussions/ references/ media/

Mandatory ``course.json`` fields (section 3.3): schema_version, id, title,
version, language. ``credits`` is descriptive metadata only; it must not
automatically create an academic entitlement.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

SCHEMA_VERSION = "1.0"
COURSE_ID_RE = re.compile(r"^vidyarthi:[a-z0-9-]+:[a-z0-9-]+$")
SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")

REQUIRED_FIELDS = ("schema_version", "id", "title", "version", "language")
OPTIONAL_DIRS = (
    "lessons",
    "assessments",
    "projects",
    "papers",
    "discussions",
    "references",
    "media",
)


class Credits(BaseModel):
    """Descriptive credit metadata (section 3.3)."""

    model_config = ConfigDict(extra="allow")

    value: float
    system: str = Field(min_length=1)


class Module(BaseModel):
    """A course module and its repository path."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1)
    path: str = Field(min_length=1)


class CourseManifest(BaseModel):
    """The strict wire contract for ``course.json``."""

    model_config = ConfigDict(extra="allow")

    schema_version: str
    id: str
    title: str = Field(min_length=1)
    version: str
    language: str = Field(min_length=2)
    level: str | None = None
    credits: Credits | None = None
    outcomes: list[str] = Field(default_factory=list)
    modules: list[Module] = Field(default_factory=list)

    @field_validator("schema_version")
    @classmethod
    def _schema_version(cls, value: str) -> str:
        if value != SCHEMA_VERSION:
            raise ValueError(
                f"unsupported schema_version: {value!r} (expected {SCHEMA_VERSION!r})"
            )
        return value

    @field_validator("id")
    @classmethod
    def _course_id(cls, value: str) -> str:
        if not COURSE_ID_RE.match(value):
            raise ValueError(
                f"invalid id format: {value!r} (expected 'vidyarthi:<subject>:<number>')"
            )
        return value

    @field_validator("version")
    @classmethod
    def _semver(cls, value: str) -> str:
        if not SEMVER_RE.match(str(value)):
            raise ValueError(f"invalid version (expected semver): {value!r}")
        return value


def _errors(exc: ValidationError) -> list[str]:
    out: list[str] = []
    for err in exc.errors():
        loc = ".".join(str(part) for part in err["loc"]) or "<root>"
        if err["type"] == "missing":
            out.append(f"missing required field: {loc}")
        else:
            out.append(f"{loc}: {err['msg']}")
    return out


def validate_course_manifest(data: dict[str, Any]) -> list[str]:
    """Return a list of validation errors (empty = valid)."""

    try:
        CourseManifest.model_validate(data)
    except ValidationError as exc:
        return _errors(exc)
    return []


def load_course_json(path: str | Path) -> dict[str, Any]:
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def validate_course_dir(course_dir: str | Path) -> list[str]:
    """Validate a course directory on disk. Returns an error list."""

    course_dir = Path(course_dir)
    manifest = course_dir / "course.json"
    if not manifest.exists():
        return [f"missing course.json in {course_dir}"]
    try:
        data = load_course_json(manifest)
    except Exception as exc:  # noqa: BLE001 - report the parse failure
        return [f"course.json is not valid JSON: {exc}"]
    errors = validate_course_manifest(data)
    if errors:
        return errors
    parsed = CourseManifest.model_validate(data)
    for module in parsed.modules:
        if not (course_dir / module.path).exists():
            errors.append(f"module path missing on disk: {module.path}")
    return errors


def sha256_file(path: str | Path) -> str:
    """Return the SHA-256 hex digest of a file."""

    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def iter_course_dirs(root: str | Path) -> list[Path]:
    """Return every direct child directory that contains a ``course.json``."""

    base = Path(root)
    if not base.is_dir():
        return []
    return sorted(
        (child for child in base.iterdir() if (child / "course.json").is_file()),
        key=lambda child: child.name,
    )


def discover_courses(root: str | Path) -> list[dict[str, Any]]:
    """Return loadable course summaries for a catalog view."""

    summaries: list[dict[str, Any]] = []
    for course_dir in iter_course_dirs(root):
        try:
            manifest = CourseManifest.model_validate(load_course_json(course_dir / "course.json"))
        except Exception:  # noqa: BLE001 - skip broken packages in a catalog
            continue
        summaries.append(
            {
                "path": course_dir.name,
                "id": manifest.id,
                "title": manifest.title,
                "version": manifest.version,
                "level": manifest.level,
                "outcomes": list(manifest.outcomes),
                "modules": [module.model_dump() for module in manifest.modules],
            }
        )
    return summaries
