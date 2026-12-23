"""What people do when nobody answers (plan 39, feature 6): a protest at the Square, then a strike
that shuts the strikers' places, and under a dictatorship an attempt to bring the governor down,
decided by how many stand on each side.
"""

from __future__ import annotations

from app.foundation.common_service import agents
from app.foundation.database_service.models import Body
from app.foundation.database_service.repositories import (
    bodies,
    custom_items,
    events,
    items,
    jobs,
    relationships,
    town,
)
from app.mind.relationship_service import get_relationship_manager
from app.world.gathering_service import get_gathering_manager
from app.world.governance_service.functions import elections, issues, regime
from app.world.map_service import get_map_manager
from app.world.village_service import get_village_manager

__all__ = ["on_round", "protested"]

PROTEST_AFTER, STRIKE_AFTER, RISING_AFTER = 36, 60, 84  # hours since the issue was named
STRIKE_HOURS, HELD = 12, 24
_ANGRY, _LOYAL = -10, 10
_OFFICER, _ARMED = 3, 2  # how many people an officer, or someone armed, counts for


def _feels(slug: str, other: str) -> int:
    with agents.use(slug):
        return int((relationships.get(other) or {}).get("feeling") or 0)


def _upset(found: dict, governor: str | None) -> list[str]:
    """Those it hurts and those who dislike the governor, the angriest first."""
    score = {b.slug: (_feels(b.slug, governor) if governor else 0) - 30 * (b.slug in found["hurt"])
             for b in bodies.living() if b.slug != governor and b.status != "away"}  # fmt: skip
    return sorted((s for s in score if score[s] < _ANGRY), key=lambda s: (score[s], s))


def protested(event: dict, there: list[Body], round_no: int) -> str:
    """A protest ends: those who came think less of the governor, and the village saw how many."""
    governor, relations = town.holder("mayor"), get_relationship_manager()
    why = f"does nothing about {event['roles'].get('issue', 'it')}"
    for body in there:
        if governor and body.slug != governor:
            with agents.use(body.slug):
                relations.apply(governor, -3, -4, kind="protest", reason=why, round_no=round_no)
    return f" {len(there)} people took part."


def _protest(found: dict, angry: list[str], round_no: int) -> None:
    speakers = [s for s in angry if not agents.is_player(s)]
    if speakers:
        get_gathering_manager().book(
            "protest", round_no, about=[], leader=speakers[0], hosts=speakers[1:3],
            guests=speakers[3:8], name=found["key"], roles={"issue": found["key"]})  # fmt: skip


def _strike(found: dict, angry: list[str], round_no: int) -> None:
    """Every keeper among them shuts their place."""
    maps, shut = get_map_manager(), []
    for place in sorted({(jobs.job_of(s) or {}).get("place") for s in angry} - {None}):
        if jobs.keeper_of(place) in angry and maps.exists(place):
            get_village_manager().close_for(place, round_no + STRIKE_HOURS)
            shut.append(maps.place(place).name)
    if shut:
        events.append(round_no, "strike", actor=angry[0],
                      text=f"A strike about {found['key']}: {', '.join(shut)} stay shut for "
                      f"{STRIKE_HOURS} hours.", data={"reach": "village"})  # fmt: skip


def _armed() -> set[str]:
    guns = [i["kind"] for i in custom_items.all_items()
            if i["target_effects"].get("health", 0) <= -100]  # fmt: skip
    return {slug for kind in guns for slug in items.holders(kind)}


def _strength(side: list[str]) -> int:
    officer, armed = town.holder("constable"), _armed()
    return sum(_OFFICER if s == officer else _ARMED if s in armed else 1 for s in side)


def _rising(governor: str, round_no: int) -> None:
    living = [b.slug for b in bodies.living() if b.slug != governor and b.status == "awake"]
    against = [s for s in living if _feels(s, governor) < _ANGRY]
    loyal = [s for s in living if _feels(s, governor) > _LOYAL]
    if len(against) < 3:
        return
    won, name = _strength(against) > _strength(loyal) + 1, agents.name_of(governor)
    lead = ", ".join(agents.name_of(s).split()[0] for s in against[:3])
    cell = get_map_manager().or_fallback("watch_house")
    for slug in [governor] if won else against[:3]:
        bodies.update(slug, status="detained", status_until=round_no + HELD, place=cell)
    if won:
        regime.set_regime("democracy")
        town.set_office("mayor", None, round_no)
        elections.open_election(round_no, "the dictatorship has fallen")
        text = (f"The dictatorship falls. {lead} led {len(against)} people against {name}, who is "
                "held at the Watch House. The village elects a new governor.")  # fmt: skip
    else:
        text = (f"An attempt to bring down Governor {name} failed: {len(loyal)} stood by them and "
                f"{len(against)} against. {lead} are held at the Watch House.")  # fmt: skip
    events.append(round_no, "coup", actor=against[0], target=governor, text=text,
                  data={"reach": "village", "public_record": True, "won": won})  # fmt: skip


def on_round(round_no: int) -> None:
    """While an issue stays unanswered, the pressure rises a step at a time."""
    found = issues.current()
    if not found or not issues.still_bad(round_no):
        return
    age, stage, governor = round_no - found["round"], found["stage"], town.holder("mayor")
    angry = _upset(found, governor)
    if len(angry) < 3:
        return
    if stage == 0 and age >= PROTEST_AFTER:
        _protest(found, angry, round_no)
        issues.set_stage(1)
    elif stage == 1 and age >= STRIKE_AFTER:
        _strike(found, angry, round_no)
        issues.set_stage(2)
    elif stage == 2 and age >= RISING_AFTER:
        if governor and regime.get() == "dictatorship":
            _rising(governor, round_no)
        issues.set_stage(3)
