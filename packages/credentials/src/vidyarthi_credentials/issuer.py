"""Credential issuance - Vidyarthi section 8.

One atomic file, one responsibility: build and sign a portable credential, and
maintain an append-only, hash-linked history.

A blockchain is deferred. Signed records replicated across peers are the
starting point; consensus is added only if a demonstrated governance
requirement justifies it (section 8.4). No token or cryptocurrency exists:
academic credits must never be conflated with tradable financial assets.

A cryptographically valid credential is not automatically a legally recognized
degree (section 8.3). The UI must distinguish community-issued,
institution-issued, and legally recognized credentials.
"""

from __future__ import annotations

import hashlib
import time
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from vidyarthi_core.contracts import CredentialKind
from vidyarthi_core.identity import (
    backend,
    canonical_json,
    generate_keypair,
    sign_payload,
)

REQUIRED_CREDENTIAL_FIELDS = (
    "credential_id",
    "learner",
    "course_id",
    "course_revision",
    "outcomes",
    "issuer",
    "issuer_authority",
    "policy",
    "issued_at",
    "signature",
)

CREDENTIAL_KINDS: tuple[str, ...] = ("community", "institution", "legally-recognized")


class Credential(BaseModel):
    """Strict wire contract for a portable credential (section 8.1)."""

    model_config = ConfigDict(extra="allow")

    credential_id: str = Field(min_length=1)
    learner: str = Field(min_length=1)
    course_id: str = Field(min_length=1)
    course_revision: str = Field(min_length=1)
    outcomes: list[str] = Field(default_factory=list)
    credit: dict[str, Any] = Field(default_factory=dict)
    evidence_ref: str = ""
    issuer: str = Field(min_length=1)
    issuer_authority: str = Field(min_length=1)
    policy: str = Field(min_length=1)
    kind: CredentialKind = "community"
    issued_at: int
    status: str = "issued"
    signature: str = ""


def generate_issuer_keypair() -> tuple[str, str]:
    """Generate an issuer keypair. Returns ``(verify_key_b64, signing_key_b64)``."""

    pair = generate_keypair()
    return pair.verify_key_b64, pair.signing_key_b64


def build_credential(
    *,
    credential_id: str,
    learner: str,
    course_id: str,
    course_revision: str,
    outcomes: list[str],
    issuer: str,
    issuer_authority: str,
    policy: str,
    kind: str = "community",
    credit: dict[str, Any] | None = None,
    evidence_ref: str = "",
) -> Credential:
    """Build an unsigned credential. Kind is a first-class, UI-visible field."""

    if kind not in CREDENTIAL_KINDS:
        raise ValueError(f"kind must be one of {CREDENTIAL_KINDS}")
    return Credential(
        credential_id=credential_id,
        learner=learner,
        course_id=course_id,
        course_revision=course_revision,
        outcomes=outcomes,
        credit=credit or {},
        evidence_ref=evidence_ref,
        issuer=issuer,
        issuer_authority=issuer_authority,
        policy=policy,
        kind=kind,  # type: ignore[arg-type]
        issued_at=int(time.time()),
        status="issued",
        signature="",
    )


def sign_credential(
    payload: Credential | dict[str, Any],
    signing_key_b64: str,
) -> Credential:
    """Sign a credential payload and return a completed ``Credential``."""

    if isinstance(payload, Credential):
        body = payload.model_dump(mode="json")
    else:
        body = dict(payload)
    body.pop("signature", None)
    body.pop("_dev_backend", None)
    body["signature"] = sign_payload(body, signing_key_b64)
    if backend() == "hmac-dev":
        body["_dev_backend"] = "hmac-sha256 (not Ed25519 - dev only)"
    return Credential.model_validate(body)


def validate_credential_shape(cred: Credential | dict[str, Any]) -> list[str]:
    """Return missing required credential fields (empty = valid shape)."""

    body = cred.model_dump(mode="json") if isinstance(cred, Credential) else dict(cred)
    return [
        f"missing required field: {field}"
        for field in REQUIRED_CREDENTIAL_FIELDS
        if not body.get(field)
    ]


class AppendOnlyCredentialLog:
    """Hash-linked, append-only credential history (section 8.4 starting point).

    Corrections and revocations are new records, never edits. Hash chaining
    alone does not prevent equivocation by a malicious operator; readers must
    compare histories across peers.
    """

    def __init__(self) -> None:
        self.records: list[dict[str, Any]] = []

    def append(self, record: dict[str, Any] | BaseModel) -> dict[str, Any]:
        if isinstance(record, BaseModel):
            record = record.model_dump(mode="json")
        prev = self.records[-1]["record_hash"] if self.records else "GENESIS"
        entry: dict[str, Any] = {
            "prev": prev,
            "record": record,
            "appended_at": int(time.time()),
        }
        entry["record_hash"] = hashlib.sha256(canonical_json(entry)).hexdigest()
        self.records.append(entry)
        return entry

    def revoke(self, credential_id: str, reason: str, issuer: str) -> dict[str, Any]:
        return self.append(
            {
                "type": "revocation",
                "credential_id": credential_id,
                "reason": reason,
                "issuer": issuer,
            }
        )

    def verify_chain(self) -> bool:
        prev = "GENESIS"
        for entry in self.records:
            if entry["prev"] != prev:
                return False
            expected = hashlib.sha256(
                canonical_json(
                    {
                        "prev": entry["prev"],
                        "record": entry["record"],
                        "appended_at": entry["appended_at"],
                    }
                )
            ).hexdigest()
            if expected != entry["record_hash"]:
                return False
            prev = entry["record_hash"]
        return True
