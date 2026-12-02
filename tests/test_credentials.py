"""Credentials package: issuance, verification, and append-only history."""

from __future__ import annotations

import pytest

from vidyarthi_credentials import (
    AppendOnlyCredentialLog,
    build_credential,
    generate_issuer_keypair,
    sign_credential,
    validate_credential_shape,
    verify_credential,
)


def signed_credential():
    verify_key, signing_key = generate_issuer_keypair()
    credential = build_credential(
        credential_id="cred-1",
        learner="learner-pubkey",
        course_id="vidyarthi:cybersecurity:101",
        course_revision="rev-1",
        outcomes=["Explain fundamental security principles"],
        issuer="issuer-1",
        issuer_authority="community-board",
        policy="policy-v1",
        kind="community",
    )
    return verify_key, sign_credential(credential, signing_key)


def test_sign_verify_and_tamper():
    verify_key, signed = signed_credential()
    assert validate_credential_shape(signed) == []
    assert verify_credential(signed, verify_key)
    tampered = signed.model_copy(deep=True)
    tampered.outcomes = ["forged"]
    assert not verify_credential(tampered, verify_key)
    assert not verify_credential(signed, "not-a-key")


def test_shape_reports_missing_fields():
    errors = validate_credential_shape({})
    assert any("credential_id" in error for error in errors)
    assert any("signature" in error for error in errors)


def test_unknown_kind_is_refused():
    with pytest.raises(ValueError):
        build_credential(
            credential_id="c",
            learner="l",
            course_id="c",
            course_revision="r",
            outcomes=[],
            issuer="i",
            issuer_authority="a",
            policy="p",
            kind="token-holder",
        )


def test_append_only_log_detects_edits():
    log = AppendOnlyCredentialLog()
    log.append({"type": "issuance", "credential_id": "c1"})
    log.revoke("c1", "test", "issuer-1")
    assert log.verify_chain()
    assert len(log.records) == 2
    log.records[0]["record"]["credential_id"] = "tampered"
    assert not log.verify_chain()
