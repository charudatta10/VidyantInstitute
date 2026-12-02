"""Core package: contracts, identity primitives, and BYOK adapters."""

from __future__ import annotations

import pytest

from vidyarthi_core.ai import (
    ProviderConfig,
    build_tutor_messages,
    generation_stages,
    redact,
    validate_provider,
)
from vidyarthi_core.contracts import CourseRef, Evidence, Limits, Outcome, dump
from vidyarthi_core.identity import (
    backend,
    canonical_json,
    generate_keypair,
    load_keypair,
    sign_payload,
    verify_payload,
)


def test_canonical_json_is_sorted_and_compact():
    assert canonical_json({"b": 1, "a": {"d": 4, "c": 3}}) == b'{"a":{"c":3,"d":4},"b":1}'


def test_sign_and_verify_roundtrip():
    pair = generate_keypair()
    payload = {"credential_id": "c1", "outcomes": ["o1"], "issued_at": 123}
    signature = sign_payload(payload, pair.signing_key_b64)
    assert verify_payload(payload, signature, pair.verify_key_b64)
    assert not verify_payload({**payload, "outcomes": ["forged"]}, signature, pair.verify_key_b64)
    assert not verify_payload(payload, "", pair.verify_key_b64)


def test_load_keypair_derives_verify_key():
    pair = generate_keypair()
    again = load_keypair(pair.signing_key_b64)
    assert again.verify_key_b64 == pair.verify_key_b64
    assert again.backend == backend()


def test_signature_fields_are_excluded_from_body():
    pair = generate_keypair()
    payload = {"a": 1, "signature": "old", "_dev_backend": "x"}
    signature = sign_payload(payload, pair.signing_key_b64)
    assert verify_payload(payload, signature, pair.verify_key_b64)


def test_contracts_reject_unknown_fields():
    with pytest.raises(Exception):
        Limits(timeout_seconds=10, unexpected=True)
    ref = CourseRef(course_id="vidyarthi:cybersecurity:101", course_revision="r1")
    assert dump(ref) == {"course_id": "vidyarthi:cybersecurity:101", "course_revision": "r1"}
    assert dump(Outcome(outcome_id="o1", statement="Explain.")) == {
        "outcome_id": "o1",
        "statement": "Explain.",
    }
    assert dump(Evidence(evidence_ref="ipfs://x")) == {"evidence_ref": "ipfs://x"}


def test_provider_config_never_serializes_api_key():
    config = ProviderConfig(
        kind="hosted",
        endpoint="https://api.example.com",
        model="m",
        api_key="secret-value",
    )
    assert "api_key" not in config.public_dict()
    assert "secret-value" not in repr(config)
    assert "secret-value" not in str(config.model_dump(mode="json"))


def test_provider_validation_and_disclosure():
    assert validate_provider({"kind": "ollama", "endpoint": "http://localhost:11434"}) == []
    assert validate_provider({"kind": "not-a-kind", "endpoint": "http://x"})
    assert validate_provider({"kind": "hosted", "endpoint": ""})
    local = ProviderConfig(kind="ollama", endpoint="http://localhost:11434")
    assert local.is_local and "local" in local.disclosure()
    remote = ProviderConfig(kind="hosted", endpoint="https://api.example.com")
    assert not remote.is_local and "remote" in remote.disclosure()


def test_redact_removes_secrets():
    assert redact("key=abc123 and again abc123", ["abc123"]) == "key=***REDACTED*** and again ***REDACTED***"


def test_tutor_messages_are_grounded():
    messages = build_tutor_messages("lesson:1 - CIA", "Why?", [{"role": "assistant", "content": "Hi"}])
    assert messages[0]["role"] == "system"
    assert any("COURSE CONTEXT" in item["content"] for item in messages)
    assert messages[-1] == {"role": "user", "content": "Why?"}


def test_generation_pipeline_has_seven_stages():
    stages = generation_stages()
    assert len(stages) == 7
    assert stages[0].startswith("1-")
    assert stages[-1].endswith("publication")
