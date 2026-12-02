"""Governance roles and issuer authorization - Vidyarthi section 11.1.

One atomic file, one responsibility: define the seven flat roles and their
explicitly scoped permissions. There is deliberately no token-weighted voting:
curriculum updates, credential issuance, and contributor recognition follow
published academic rules and scoped permissions, not coin holdings.
"""

from __future__ import annotations

from typing import Literal

Role = Literal[
    "learner",
    "course-author",
    "course-reviewer",
    "assessment-operator",
    "credential-issuer",
    "network-maintainer",
    "community-moderator",
]

ROLES: tuple[str, ...] = (
    "learner",
    "course-author",
    "course-reviewer",
    "assessment-operator",
    "credential-issuer",
    "network-maintainer",
    "community-moderator",
)

# Which role may perform which action. Scoped explicitly (section 11.1).
PERMISSIONS: dict[str, frozenset[str]] = {
    "learner": frozenset({"study", "submit", "discuss", "export-own-data"}),
    "course-author": frozenset({"create-course", "edit-draft", "propose-release"}),
    "course-reviewer": frozenset({"review-course", "approve-assessment-design"}),
    "assessment-operator": frozenset({"run-assessment-job", "sign-result"}),
    "credential-issuer": frozenset({"issue-credential", "revoke-credential"}),
    "network-maintainer": frozenset({"maintain-software", "maintain-protocol"}),
    "community-moderator": frozenset({"moderate-discussion", "report-abuse"}),
}


def can(role: str, action: str) -> bool:
    """Return True when a role is explicitly authorized for an action."""

    return action in PERMISSIONS.get(role, frozenset())


def is_authorized_issuer(role: str, credential_kind: str) -> bool:
    """Only the credential-issuer role may issue.

    The credential kind (community / institution / legally-recognized, section
    8.3) must additionally match a published credit policy. That policy check
    belongs to the degree engine, not this table.
    """

    if role != "credential-issuer":
        return False
    return credential_kind in ("community", "institution", "legally-recognized")
