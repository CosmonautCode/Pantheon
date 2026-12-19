"""One villager, one seat (the user's rule of 2026-12-18). The seats are governor, treasurer,
constable and councillor. The governor may not appoint someone who already holds a seat. A
villager who wins a seat by vote leaves the one they held. An older save where one villager
holds several keeps the highest and empties the rest. An older save that has no constable gets
the starting one (Rex, 2026-12-18), once, when he holds no other seat."""

from __future__ import annotations

from app import defaults
from app.foundation.common_service import agents
from app.foundation.database_service.repositories import bodies, events, town, world_state
from app.world.governance_service.functions import council, votes

__all__ = ["LATE_OFFICES", "RANK", "held_by", "seat_late", "settle", "take", "title"]

RANK = ("mayor", "treasurer", "constable", "councillor")  # highest first
LATE_OFFICES = ("constable",)  # starting offices added after older saves were made


def title(office: str) -> str:
    return votes.OFFICE_NAMES.get(office, office)


def held_by(slug: str) -> list[str]:
    """The seats ``slug`` holds, highest first."""
    found = {o for o, h in town.offices().items() if h == slug}
    if slug in council.members():
        found.add("councillor")
    return sorted(found, key=lambda o: RANK.index(o) if o in RANK else len(RANK))


def _leave(slug: str, office: str, round_no: int) -> None:
    if office == "councillor":
        council.seat([m for m in council.members() if m != slug])
    else:
        town.set_office(office, None, round_no)


def take(office: str, slug: str, round_no: int) -> list[str]:
    """``slug`` leaves every seat except ``office``. Returns the titles they left."""
    left = [o for o in held_by(slug) if o != office]
    for old in left:
        _leave(slug, old, round_no)
    return [title(o) for o in left]


def settle(round_no: int) -> None:
    """Whoever holds several seats keeps the highest; the Clerk announces each emptied one."""
    holders = {h for h in town.offices().values() if h} | set(council.members())
    for slug in sorted(holders):
        kept, *extra = held_by(slug) or [None]
        for office in extra:
            _leave(slug, office, round_no)
            events.append(round_no, "seat_vacated", actor="clerk", place="town_hall",
                          text=f"The Clerk notes: {agents.name_of(slug)} is {title(kept)}, so the "
                          f"{title(office)}'s seat is empty. One villager holds one seat.",
                          data={"reach": "village", "public_record": True})  # fmt: skip


def seat_late(round_no: int) -> None:
    """Once per world: fill an empty late office with its starting villager, when that villager
    is alive and holds no other seat. The Clerk announces it."""
    for office in LATE_OFFICES:
        key = f"late_office:{office}"
        if world_state.get(key):
            continue
        world_state.set_value(key, "1")
        slug = defaults.STARTING_OFFICES.get(office)
        body = bodies.get(slug) if isinstance(slug, str) and slug else None
        if body is None or body.is_dead or town.holder(office) or held_by(slug):
            continue
        town.set_office(office, slug, round_no)
        events.append(round_no, "office_filled", actor="clerk", place="town_hall",
                      text=f"The Clerk announces: {agents.name_of(slug)} is the {title(office)}.",
                      data={"reach": "village", "public_record": True})  # fmt: skip
