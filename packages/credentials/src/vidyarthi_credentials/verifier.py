"""Credential verification - Vidyarthi section 8.

One atomic file, one responsibility: check the signature on a credential and
report what the signature does and does not prove. Verification requires the
issuer's public key; it does not consult a server, chain, or registry.
"""

from __future__ import annotations

from typing import Any

from vidyarthi_core.identity import verify_payload

from .issuer import Credential, validate_credential_shape


def _body(credential: Credential | dict[str, Any]) -> dict[str, Any]:
    body = (
        credential.model_dump(mode="json")
        if isinstance(credential, Credential)
        else dict(credential)
    )
    body.pop("signature", None)
    body.pop("_dev_backend", None)
    return body


def verify_credential(
    credential: Credential | dict[str, Any],
    issuer_verify_key_b64: str,
) -> bool:
    """Return True only when the signature matches the canonical body."""

    body = (
        credential.model_dump(mode="json")
        if isinstance(credential, Credential)
        else dict(credential)
    )
    signature = body.get("signature", "")
    return verify_payload(_body(credential), signature, issuer_verify_key_b64)


def verify_credential_shape(credential: Credential | dict[str, Any]) -> list[str]:
    """Expose the shape check alongside signature verification."""

    return validate_credential_shape(credential)
