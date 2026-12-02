"""Identity primitives - Vidyarthi core.

One atomic file, one responsibility: canonical JSON and Ed25519 key handling.
Credentials (packages/credentials) import these primitives; no other feature
package needs to know which crypto backend is available.

Backends, in order of preference:
1. ``nacl`` (PyNaCl) - production-grade Ed25519.
2. ``cryptography`` - production-grade Ed25519.
3. ``hmac-dev`` - stdlib fallback for broken environments. It is symmetric,
   so the verify key equals the signing key. Never use it for real issuance.

A cryptographically valid record is not automatically a legally recognized
degree (section 8.3). This module only proves integrity and key possession.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
from dataclasses import dataclass, field
from typing import Any

try:  # pragma: no cover - exercised by whichever backend is installed
    from nacl.exceptions import BadSignatureError
    from nacl.signing import SigningKey, VerifyKey

    _BACKEND = "nacl"
except Exception:  # pragma: no cover
    try:
        from cryptography.exceptions import InvalidSignature
        from cryptography.hazmat.primitives import serialization as _ser
        from cryptography.hazmat.primitives.asymmetric.ed25519 import (
            Ed25519PrivateKey,
            Ed25519PublicKey,
        )

        _BACKEND = "cryptography"
    except Exception:
        _BACKEND = "hmac-dev"

SIGNATURE_FIELDS = ("signature", "_dev_backend")


@dataclass(frozen=True)
class KeyPair:
    """An issuer keypair. The signing key is never shown in ``repr``."""

    verify_key_b64: str
    signing_key_b64: str = field(repr=False)
    backend: str = _BACKEND


def backend() -> str:
    """Return the active signing backend name."""

    return _BACKEND


def canonical_json(payload: dict[str, Any]) -> bytes:
    """Canonical JSON: sorted keys, compact separators, UTF-8.

    The browser UI implements the same function so signatures produced in the
    Python CLI and in the single-file HTML components are interchangeable.
    """

    return json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def _body(payload: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in payload.items() if k not in SIGNATURE_FIELDS}


def generate_keypair() -> KeyPair:
    """Generate an issuer keypair using the best available backend."""

    if _BACKEND == "nacl":
        sk = SigningKey.generate()
        return KeyPair(
            verify_key_b64=base64.b64encode(bytes(sk.verify_key)).decode("ascii"),
            signing_key_b64=base64.b64encode(bytes(sk)).decode("ascii"),
        )
    if _BACKEND == "cryptography":
        sk = Ed25519PrivateKey.generate()
        vk = sk.public_key()
        return KeyPair(
            verify_key_b64=base64.b64encode(
                vk.public_bytes(_ser.Encoding.Raw, _ser.PublicFormat.Raw)
            ).decode("ascii"),
            signing_key_b64=base64.b64encode(
                sk.private_bytes(
                    _ser.Encoding.Raw,
                    _ser.PrivateFormat.Raw,
                    _ser.NoEncryption(),
                )
            ).decode("ascii"),
        )
    seed = os.urandom(32)
    return KeyPair(
        verify_key_b64=base64.b64encode(seed).decode("ascii"),
        signing_key_b64=base64.b64encode(seed).decode("ascii"),
        backend="hmac-dev",
    )


def sign_payload(payload: dict[str, Any], signing_key_b64: str) -> str:
    """Sign the canonical body of ``payload``. Returns a base64 signature."""

    raw = base64.b64decode(signing_key_b64)
    message = canonical_json(_body(payload))
    if _BACKEND == "nacl":
        return base64.b64encode(SigningKey(raw).sign(message).signature).decode("ascii")
    if _BACKEND == "cryptography":
        sk = Ed25519PrivateKey.from_private_bytes(raw)
        return base64.b64encode(sk.sign(message)).decode("ascii")
    return base64.b64encode(hmac.new(raw, message, hashlib.sha256).digest()).decode("ascii")


def verify_payload(payload: dict[str, Any], signature_b64: str, verify_key_b64: str) -> bool:
    """Verify a base64 signature over the canonical body of ``payload``."""

    if not signature_b64:
        return False
    message = canonical_json(_body(payload))
    signature = base64.b64decode(signature_b64)
    try:
        if _BACKEND == "nacl":
            VerifyKey(base64.b64decode(verify_key_b64)).verify(message, signature)
            return True
        if _BACKEND == "cryptography":
            vk = Ed25519PublicKey.from_public_bytes(base64.b64decode(verify_key_b64))
            vk.verify(signature, message)
            return True
        expected = hmac.new(
            base64.b64decode(verify_key_b64), message, hashlib.sha256
        ).digest()
        return hmac.compare_digest(expected, signature)
    except Exception:
        return False


def load_keypair(signing_key_b64: str) -> KeyPair:
    """Derive the public key from a signing key (nacl/cryptography backends).

    The HMAC fallback cannot derive a public key, so it returns a symmetric
    keypair with a clear backend marker.
    """

    raw = base64.b64decode(signing_key_b64)
    if _BACKEND == "nacl":
        sk = SigningKey(raw)
        return KeyPair(
            verify_key_b64=base64.b64encode(bytes(sk.verify_key)).decode("ascii"),
            signing_key_b64=signing_key_b64,
        )
    if _BACKEND == "cryptography":
        sk = Ed25519PrivateKey.from_private_bytes(raw)
        vk = sk.public_key()
        return KeyPair(
            verify_key_b64=base64.b64encode(
                vk.public_bytes(_ser.Encoding.Raw, _ser.PublicFormat.Raw)
            ).decode("ascii"),
            signing_key_b64=signing_key_b64,
        )
    return KeyPair(
        verify_key_b64=signing_key_b64,
        signing_key_b64=signing_key_b64,
        backend="hmac-dev",
    )
