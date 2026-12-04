"""Trust, feeling and level between the current agent and another (HyenaBot's scores).

Trust 0 to 100, feeling -100 to 100. Levels come from trust. Every change is logged.
"""

from __future__ import annotations

from app.foundation.database_service.repositories import relationships

__all__ = ["LEVELS", "apply", "level_of", "romance", "saw"]

LEVELS = ((15, "dangerous"), (35, "wary"), (60, "acquaintance"), (80, "friend"), (101, "trusted"))


def level_of(trust: int) -> str:
    return next(name for limit, name in LEVELS if trust < limit)


def _clamp(value: int, low: int, high: int) -> int:
    return max(low, min(high, value))


def apply(
    other: str,
    trust_delta: int,
    feeling_delta: int,
    *,
    kind: str,
    reason: str,
    round_no: int,
    interaction: bool = True,
) -> dict:
    """Change how the current agent sees ``other``. Returns the new row."""
    relationships.ensure(other)
    row = relationships.get(other) or {}
    trust = _clamp(row.get("trust", 50) + trust_delta, 0, 100)
    feeling = _clamp(row.get("feeling", 0) + feeling_delta, -100, 100)
    fields: dict[str, object] = {"trust": trust, "feeling": feeling, "level": level_of(trust)}
    if interaction:
        fields["interactions"] = row.get("interactions", 0) + 1
        fields["since_review"] = row.get("since_review", 0) + 1
    relationships.update(other, **fields)
    if trust_delta or feeling_delta:
        relationships.log_event(other, round_no, kind, trust_delta, feeling_delta, reason)
    return relationships.get(other) or {}


def saw(other: str, place: str, round_no: int) -> None:
    relationships.update(other, last_seen_place=place, last_seen_round=round_no)


def romance(other: str, delta: int) -> int:
    """Move romance; it only grows while the feeling is warm (30+)."""
    if not delta:
        return 0
    relationships.ensure(other)
    row = relationships.get(other) or {}
    if delta > 0 and row.get("feeling", 0) < 30:
        return row.get("romance", 0)
    value = _clamp(row.get("romance", 0) + delta, 0, 100)
    relationships.update(other, romance=value)
    return value
