"""BYOK AI adapters - Vidyarthi core (section 4).

One atomic file, one responsibility: provider configuration, disclosure, and
tutor message construction. No provider is privileged; keys live in memory by
default and are excluded from every serialized contract.

Rules (section 4.2):
- keys in memory only; persistence requires explicit opt-in + encryption
- never write keys to repos, peers, assets, or logs
- disclose local vs remote inference before transmitting data
- never silently proxy a learner's key through a shared backend
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

SUPPORTED_PROVIDER_KINDS: tuple[str, ...] = (
    "hosted",
    "openai-compatible",
    "ollama",
    "llamacpp",
    "institutional-gateway",
    "community-adapter",
)

LOCAL_PROVIDER_KINDS: tuple[str, ...] = ("ollama", "llamacpp")


class ProviderConfig(BaseModel):
    """A BYOK provider configuration. ``api_key`` never serializes."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    kind: str
    endpoint: str
    model: str = ""
    api_key: str = Field(default="", exclude=True, repr=False)
    local: bool = False

    @field_validator("kind")
    @classmethod
    def _known_kind(cls, value: str) -> str:
        if value not in SUPPORTED_PROVIDER_KINDS:
            raise ValueError(
                f"unsupported provider kind: {value!r}; expected one of "
                f"{SUPPORTED_PROVIDER_KINDS}"
            )
        return value

    @field_validator("endpoint")
    @classmethod
    def _endpoint_required(cls, value: str) -> str:
        if not value:
            raise ValueError("endpoint is required (explicit gateway, never silent proxy)")
        return value

    @property
    def is_local(self) -> bool:
        return self.local or self.kind in LOCAL_PROVIDER_KINDS or "localhost" in self.endpoint

    def disclosure(self) -> str:
        """Human-readable data-transfer disclosure (section 4.2)."""

        if self.is_local:
            return "local inference - prompts stay on your device/network"
        return (
            f"remote inference - prompts will be sent to {self.endpoint} "
            f"(kind={self.kind})"
        )

    def public_dict(self) -> dict[str, Any]:
        """Safe-to-persist configuration; never includes the API key."""

        return self.model_dump(mode="json", exclude={"api_key"})


def validate_provider(config: ProviderConfig | dict[str, Any]) -> list[str]:
    """Validate a provider configuration. Returns an error list (empty = ok)."""

    try:
        ProviderConfig.model_validate(config)
    except ValidationError as exc:
        return [f"{'.'.join(str(p) for p in err['loc'])}: {err['msg']}" for err in exc.errors()]
    return []


def redact(text: str, secrets: list[str]) -> str:
    """Redact secret values from logs and diagnostics (section 4.2)."""

    out = text
    for secret in secrets:
        if secret:
            out = out.replace(secret, "***REDACTED***")
    return out


def build_tutor_messages(
    course_context: str,
    learner_prompt: str,
    history: list[dict[str, str]] | None = None,
) -> list[dict[str, str]]:
    """Build tutor messages grounded in the active course (section 4.4).

    The tutor must cite source lessons and must not invent citations or present
    unverified answers as authoritative.
    """

    system = (
        "You are a Vidyarthi course tutor. Use ONLY the provided course context as "
        "primary ground truth. Cite source lesson IDs. Distinguish grounded facts from "
        "generated suggestions. Never invent citations. Offer hints before solutions."
    )
    messages: list[dict[str, str]] = [{"role": "system", "content": system}]
    if course_context:
        messages.append({"role": "system", "content": f"COURSE CONTEXT:\n{course_context}"})
    messages.extend(history or [])
    messages.append({"role": "user", "content": learner_prompt})
    return messages


def generation_stages() -> list[str]:
    """AI course-generation pipeline stages (section 4.3)."""

    return [
        "1-curriculum-planning",
        "2-learning-content",
        "3-presentation-marp",
        "4-assessment-generation",
        "5-multimedia-scripts",
        "6-validation",
        "7-human-review-publication",
    ]
