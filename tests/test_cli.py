"""CLI composition root: the single command surface for the monorepo."""

from __future__ import annotations

import json
from pathlib import Path

from vidyarthi_cli.main import main
from vidyarthi_credentials import build_credential, generate_issuer_keypair, sign_credential


def test_info(capsys):
    assert main(["info"]) == 0
    out = capsys.readouterr().out
    assert "Vidyarthi" in out
    assert "Vidyarthi v0.4" in out


def test_validate_sample(capsys):
    assert main(["validate", "courses/cybersecurity-101"]) == 0
    assert "VALID" in capsys.readouterr().out


def test_validate_rejects_missing(capsys, tmp_path: Path):
    assert main(["validate", str(tmp_path / "missing")]) == 1
    assert "INVALID" in capsys.readouterr().out


def test_courses_lists_samples(capsys):
    assert main(["courses", "--root", "courses"]) == 0
    out = capsys.readouterr().out
    assert "vidyarthi:cybersecurity:101" in out
    assert "vidyarthi:platform:101" in out


def test_assess_preview(capsys, tmp_path: Path):
    job = {
        "schema_version": "1.0",
        "job_id": "job-001",
        "course_id": "vidyarthi:cybersecurity:101",
        "course_revision": "r1",
        "submission_id": "s1",
        "runner": "wasm",
        "tests": ["smoke", "security"],
        "limits": {"timeout_seconds": 30, "memory_mb": 128, "network": False},
    }
    path = tmp_path / "job.json"
    path.write_text(json.dumps(job), encoding="utf-8")
    outcomes = tmp_path / "outcomes.json"
    outcomes.write_text(
        json.dumps([{"name": "smoke", "passed": True}, {"name": "security", "passed": False}]),
        encoding="utf-8",
    )
    assert main(["assess", "--job", str(path), "--outcomes", str(outcomes)]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["score"] == 50.0
    assert report["runner"] == "wasm"
    assert report["signing_identity"] == "unauthorized-local-preview"


def test_assess_rejects_network(capsys, tmp_path: Path):
    job = {
        "schema_version": "1.0",
        "job_id": "j",
        "course_id": "c",
        "course_revision": "r",
        "submission_id": "s",
        "runner": "wasm",
        "tests": ["t"],
        "limits": {"network": True},
    }
    path = tmp_path / "job.json"
    path.write_text(json.dumps(job), encoding="utf-8")
    assert main(["assess", "--job", str(path)]) == 1
    assert "network" in capsys.readouterr().out


def test_verify_roundtrip(capsys, tmp_path: Path):
    verify_key, signing_key = generate_issuer_keypair()
    credential = build_credential(
        credential_id="c1",
        learner="l1",
        course_id="vidyarthi:cybersecurity:101",
        course_revision="r1",
        outcomes=["o1"],
        issuer="i1",
        issuer_authority="community-board",
        policy="p1",
    )
    signed = sign_credential(credential, signing_key)
    credential_path = tmp_path / "credential.json"
    key_path = tmp_path / "issuer.verify.key"
    credential_path.write_text(json.dumps(signed.model_dump(mode="json")), encoding="utf-8")
    key_path.write_text(verify_key, encoding="utf-8")

    assert main(["verify", "--credential", str(credential_path), "--verify-key", str(key_path)]) == 0
    assert "VALID" in capsys.readouterr().out

    key_path.write_text("wrong-key", encoding="utf-8")
    assert main(["verify", "--credential", str(credential_path), "--verify-key", str(key_path)]) == 1
    assert "INVALID" in capsys.readouterr().out
