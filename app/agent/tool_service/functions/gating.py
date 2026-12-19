"""Which tools a turn offers: tier, place and opening, the agent's state, flags and laws."""

from __future__ import annotations

from dataclasses import replace

from app.agent.tool_service.functions import registry
from app.foundation.common_service.models.tools import ToolDef, TurnRun, TurnView

__all__ = [
    "SHORT_KINDS", "SHORT_TURN_TOOLS", "allowed", "at_place", "for_model", "for_turn", "usable",
]  # fmt: skip

_TIER_ORDER = {"core": 0, "situational": 1, "place": 2}
# Reactions, conversation lines and event turns are a few actions long: only these tools.
SHORT_KINDS = frozenset({"reaction", "conversation", "event_attendee", "event_leader"})
SHORT_TURN_TOOLS = frozenset(
    "say_to ask whisper emote tell give_item give_cash accept decline offer promise thank "
    "apologise forgive hug insult shove punch defend flee accept_conversation "
    "decline_conversation end_conversation accept_loan save_memory check_self end_turn go_to "
    "look_around join_group speak_to_all use_on inspect_place board_up_home unboard_home "
    "shoot_zombie direct_aid dismiss_aid order_troops".split()
)


def at_place(defn: ToolDef, place: str) -> bool:
    """A place tool works only at its places (every house counts as "home")."""
    here = place.split("_")[0] if place.startswith("home_") else place
    return not defn.places or here in defn.places


def allowed(defn: ToolDef, view: TurnView) -> bool:
    if defn.name in view.banned:
        return False
    if view.status not in defn.statuses or view.kind not in defn.kinds:
        return False
    if view.kind in SHORT_KINDS and defn.name not in SHORT_TURN_TOOLS:
        return False
    if defn.places and (not at_place(defn, view.place) or not view.place_open):
        return False
    return defn.needs <= view.flags


def _anywhere(defn: ToolDef, view: TurnView) -> bool:
    """Allowed now, or a place tool that would be allowed at one of its places when open."""
    if not defn.places:
        return allowed(defn, view)
    return any(allowed(defn, replace(view, place=place, place_open=True)) for place in defn.places)


def usable(defn: ToolDef, run: TurnRun) -> bool:
    """Whether a tool works where the villager stands now (a move changes it mid-turn)."""
    return not defn.places or (at_place(defn, run.place) and run.place_open)


def _sort(found: list[ToolDef]) -> list[ToolDef]:
    return sorted(found, key=lambda d: (_TIER_ORDER.get(d.tier, len(_TIER_ORDER)), d.name))


def for_model(view: TurnView) -> list[ToolDef]:
    """The tools a model turn carries: ``for_turn`` and the place tools of other places. Each
    step shows the model only the ones ``usable`` where the villager is (``wrap.build``), so a
    villager who walks during the turn gets the new place's tools."""
    return _sort([defn for defn in registry.all_defs() if _anywhere(defn, view)])


def for_turn(view: TurnView) -> list[ToolDef]:
    """Core tools first, each tier by name: the list starts the same for every villager, so the
    local engine reads that start once and keeps it (plan 29)."""
    return _sort([defn for defn in registry.all_defs() if allowed(defn, view)])
