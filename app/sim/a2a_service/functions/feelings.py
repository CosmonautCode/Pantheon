"""How deeds and words land on the other side's trust and feeling."""

from __future__ import annotations

from app.foundation.common_service import agents
from app.foundation.database_service.repositories import events
from app.mind.relationship_service import get_relationship_manager

__all__ = ["deed", "heard"]


async def heard(
    listener: str, speaker: str, line: str, round_no: int, event_id: int | None = None
) -> None:
    """The listener's view of the speaker moves a little with the tone of what was said.
    The tone is kept on the event for the soft-violation metric (M10)."""
    rel = get_relationship_manager()
    value = await rel.sentiment(line)
    if value is not None and event_id is not None:
        events.add_data(event_id, tone=value)
    trust, feeling = (0, 0) if value is None else (round(value * 1), round(value * 3))
    with agents.use(listener):
        rel.apply(speaker, trust, feeling, kind="spoke", reason=line[:80], round_no=round_no)


def deed(observer: str, actor: str, kind: str, round_no: int, reason: str) -> None:
    get_relationship_manager().apply_deed(observer, actor, kind, round_no=round_no, reason=reason)
