"""Relief bread: nobody starves only for want of money. At each ``RELIEF_HOURS`` the Clerk gives
a loaf, paid by the Treasury, to every villager who is hungry (fullness under ``HUNGRY``) and
cannot buy a meal (cash under ``POOR``). The loaf goes into their hands; they eat it themselves.
It stops when the Treasury cannot pay.
"""

from __future__ import annotations

from app.foundation.common_service import agents, village_time
from app.foundation.common_service.models.tools import Refused
from app.foundation.database_service.repositories import bodies, events, items, metric_flows
from app.world.economy_service.functions import ledger

__all__ = ["HUNGRY", "LOAF", "LOAF_COST", "POOR", "RELIEF_HOURS", "on_round", "needy"]

RELIEF_HOURS = (9, 17)  # a loaf in the morning and one before the evening
HUNGRY = 30  # fullness below this
POOR = 3  # cash below this: less than a hot meal
LOAF = "bread"
LOAF_COST = 2  # what the Treasury pays for each loaf
_SKIP = frozenset({"away", "dead", "zombie"})


def needy() -> list[str]:
    """Who gets a loaf now: hungry, without money for a meal, and in the village."""
    return [b.slug for b in bodies.all_bodies()
            if not b.is_dead and b.status not in _SKIP and not agents.is_player(b.slug)
            and b.fullness < HUNGRY and b.credits < POOR]  # fmt: skip


def on_round(round_no: int) -> list[str]:
    """At a relief hour, give each needy villager a loaf. Returns who got one."""
    if village_time.hour_of(round_no) not in RELIEF_HOURS:
        return []
    given = []
    for slug in needy():
        try:
            ledger.treasury_add(-LOAF_COST)
        except Refused:
            break  # the Treasury is empty
        items.add(LOAF, slug)
        metric_flows.add(round_no, food_bought=1)  # food bought in, like a boat purchase
        given.append(slug)
        events.append(round_no, "relief", actor="clerk", target=slug, public=False,
                      text=f"The Clerk gives {agents.name_of(slug)} a loaf of bread from the "
                      "Treasury: nobody starves for want of money. Eat it (eat).",
                      data={"cost": LOAF_COST})  # fmt: skip
    return given
