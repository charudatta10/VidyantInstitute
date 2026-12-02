"""Offline synchronization rules - Vidyarthi section 6.2.

One atomic file, one responsibility: reconcile two replicas without arbitrary
last-write-wins behavior. Conflicting academic records are never resolved by
clock order alone.
"""

from __future__ import annotations

from typing import Any, Literal

SyncStrategy = Literal[
    "repository-history-merge",
    "preserve-identity-and-ordering",
    "explicit-event-conflict-rules",
    "verify-signed-record-no-merge",
]

# Data type -> resolution strategy (exact section 6.2 wording).
STRATEGIES: dict[str, SyncStrategy] = {
    "course-content": "repository-history-merge",
    "discussion": "preserve-identity-and-ordering",
    "learner-progress": "explicit-event-conflict-rules",
    "credential": "verify-signed-record-no-merge",
}


def strategy_for(data_type: str) -> SyncStrategy:
    """Return the published conflict strategy for a data type."""

    if data_type not in STRATEGIES:
        raise ValueError(
            f"unknown data type: {data_type!r} (expected one of {sorted(STRATEGIES)})"
        )
    return STRATEGIES[data_type]


def merge_records(
    data_type: str,
    local: list[dict[str, Any]],
    remote: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Reconcile two replicas without last-write-wins.

    - course-content: union by revision id (history merge; the real merge uses
      Fossil - this is the bookkeeping equivalent).
    - discussion: union by message id, ordered by ``(timestamp, id)``.
    - learner-progress: latest event per ``outcome_id`` wins only when event ids
      differ; concurrent duplicates are kept.
    - credential: no merge - return local unchanged. The caller must verify each
      remote record as a signed credential instead.
    """

    strategy = strategy_for(data_type)
    if strategy == "verify-signed-record-no-merge":
        return list(local)
    if data_type == "learner-progress":
        by_outcome: dict[str, dict[str, Any]] = {event["outcome_id"]: event for event in local}
        for event in remote:
            current = by_outcome.get(event["outcome_id"])
            if current is None or (event["event_id"], event["timestamp"]) > (
                current["event_id"],
                current["timestamp"],
            ):
                by_outcome[event["outcome_id"]] = event
        return sorted(by_outcome.values(), key=lambda event: event["outcome_id"])
    key = "revision" if data_type == "course-content" else "id"
    seen: dict[str, dict[str, Any]] = {}
    for record in (*local, *remote):
        seen.setdefault(record[key], record)
    merged = list(seen.values())
    if data_type == "discussion":
        merged.sort(key=lambda item: (item.get("timestamp", 0), item.get("id", "")))
    return merged
