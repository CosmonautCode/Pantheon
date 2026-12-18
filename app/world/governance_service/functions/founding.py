"""The government a world starts with (plan 21), set once on day one from the New simulation
screen: the offices (governor, treasurer), up to two councillors and any starting laws. Left empty,
the village starts as before: no governor until one is elected, Waffles as treasurer."""

from __future__ import annotations

import logging
from typing import Any

from app import defaults
from app.foundation.common_service import agents
from app.foundation.database_service.repositories import town, world_state
from app.world.governance_service.functions import briefing, council, law_forms, regime

__all__ = ["MAX_LAWS", "MAX_LAW_LENGTH", "seed"]

MAX_LAWS, MAX_LAW_LENGTH = 20, 300
logger = logging.getLogger(__name__)


def _law(entry: Any) -> tuple[str, str, dict] | None:
    """A starting law: a text (a law in words), or ``{"kind", "text", "details"}`` of any law
    kind (doc 34). Returns ``(kind, text, details)``, or None for a bad one (it is logged)."""
    if isinstance(entry, str):
        text = entry.strip()[:MAX_LAW_LENGTH]
        return ("law", text, {}) if text else None
    try:
        kind = str(entry["kind"])
        details = law_forms.check(kind, entry.get("details") or {})
    except (KeyError, TypeError, ValueError) as err:
        logger.warning("Skipped a bad starting law %r: %s", entry, err)
        return None
    text = str(entry.get("text") or "").strip()[:MAX_LAW_LENGTH] or law_forms.text(kind, details)
    return kind, text, details


def seed(round_no: int) -> None:
    """Once per world, and only into empty seats: a world that already has them keeps them."""
    if world_state.get("offices_seeded"):
        return
    living = set(agents.slugs())
    for office, slug in defaults.STARTING_OFFICES.items():
        if isinstance(slug, str) and slug in living and not town.holder(office):
            town.set_office(office, slug, round_no)
    if not council.members():
        chosen = [s for s in defaults.STARTING_COUNCIL if isinstance(s, str) and s in living]
        council.seat(list(dict.fromkeys(chosen))[: council.MAX_COUNCIL])
    if not town.active_laws():
        found = [law for law in map(_law, defaults.STARTING_LAWS) if law][:MAX_LAWS]
        for kind, text, details in found:
            town.add_law(None, kind, text, {**details, "founding": True}, round_no)
    if defaults.STARTING_REGIME != "democracy":
        regime.set_regime(defaults.STARTING_REGIME)
    briefing.announce_founding(round_no)  # everyone knows the government from the first hour
    world_state.set_value("offices_seeded", "1")
