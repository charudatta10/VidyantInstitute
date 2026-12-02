"""P2P package: sync rules, scoped roles, and reputation."""

from __future__ import annotations

import pytest

from vidyarthi_p2p import (
    PERMISSIONS,
    ROLES,
    LearnerProgress,
    can,
    check_rate_limit,
    is_authorized_issuer,
    merge_records,
    strategy_for,
)


def test_seven_flat_roles():
    assert len(ROLES) == 7
    assert len(PERMISSIONS) == 7
    assert "credential-issuer" in ROLES


def test_scoped_permissions():
    assert can("learner", "study")
    assert can("assessment-operator", "sign-result")
    assert not can("learner", "issue-credential")
    assert not can("learner", "mint-token")
    assert not can("unknown-role", "study")


def test_issuer_authorization():
    assert is_authorized_issuer("credential-issuer", "community")
    assert is_authorized_issuer("credential-issuer", "institution")
    assert is_authorized_issuer("credential-issuer", "legally-recognized")
    assert not is_authorized_issuer("learner", "community")
    assert not is_authorized_issuer("credential-issuer", "token-holder")


def test_sync_strategies():
    assert strategy_for("course-content") == "repository-history-merge"
    assert strategy_for("credential") == "verify-signed-record-no-merge"
    with pytest.raises(ValueError):
        strategy_for("token-balance")


def test_discussion_union_is_ordered():
    local = [{"id": "m1", "timestamp": 2}]
    remote = [{"id": "m1", "timestamp": 2}, {"id": "m2", "timestamp": 1}]
    merged = merge_records("discussion", local, remote)
    assert [item["id"] for item in merged] == ["m2", "m1"]


def test_credentials_are_never_merged():
    local = [{"credential_id": "c1"}]
    remote = [{"credential_id": "c2-evil"}]
    assert merge_records("credential", local, remote) == local


def test_progress_uses_explicit_event_rules():
    local = [{"outcome_id": "o1", "event_id": "e1", "timestamp": 1}]
    remote = [{"outcome_id": "o1", "event_id": "e2", "timestamp": 2}]
    merged = merge_records("learner-progress", local, remote)
    assert merged[0]["event_id"] == "e2"


def test_xp_is_not_competency():
    progress = LearnerProgress()
    progress.award_xp(10)
    assert progress.xp == 10
    assert progress.competency == {}
    progress.record_competency("o1", 95, "evidence-1")
    assert progress.competency["o1"]["score"] == 95
    with pytest.raises(ValueError):
        progress.award_xp(-1)


def test_rate_limit():
    assert check_rate_limit(5)
    assert check_rate_limit(20)
    assert not check_rate_limit(21)
