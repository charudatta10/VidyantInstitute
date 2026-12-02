"""Gamification and reputation - Vidyarthi section 7.

One atomic file, one responsibility: keep engagement, contribution quality, and
demonstrated competency separate.

Mapping (section 7.2):
- XP -> activity/progress (NOT competence)
- levels/badges -> milestones (NOT qualifications)
- streaks -> regularity (NOT quality)
- reputation -> useful contributors (NOT formal expertise)
- competency records -> demonstrated outcomes (NOT an automatic degree)
- academic credits -> policy-bound achievement (NOT universal recognition)

Anti-gaming (section 7.3): rate limits, randomized variants, independent
reviewers, evidence requirements, anomaly detection, periodic reassessment.
Gamification metrics must never be presented as academic mastery.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class LearnerProgress(BaseModel):
    """A learner's local progress record. XP is deliberately not competency."""

    model_config = ConfigDict(validate_assignment=True)

    xp: int = Field(default=0, ge=0)
    streak_days: int = Field(default=0, ge=0)
    badges: list[str] = Field(default_factory=list)
    # competency: outcome_id -> {score, evidence_ref}
    competency: dict[str, dict[str, Any]] = Field(default_factory=dict)
    reputation: int = Field(default=0, ge=0)

    def award_xp(self, amount: int, reason: str = "") -> int:
        """Award engagement XP. Negative awards are refused."""

        if amount < 0:
            raise ValueError(
                "XP awards must be non-negative (no single score gates education, section 7.3)"
            )
        self.xp += amount
        return self.xp

    def record_competency(self, outcome_id: str, score: float, evidence_ref: str) -> None:
        """Record evidence-bound competency, independent of XP (section 7.2)."""

        self.competency[outcome_id] = {"score": score, "evidence_ref": evidence_ref}

    def summary(self) -> dict[str, Any]:
        return {
            "xp": self.xp,  # engagement only - not competence
            "streak_days": self.streak_days,
            "badges": list(self.badges),
            "competency": dict(self.competency),
            "reputation": self.reputation,
        }


def check_rate_limit(actions_last_minute: int, limit: int = 20) -> bool:
    """Return True when an action is within the anti-farming rate limit."""

    return actions_last_minute <= limit
