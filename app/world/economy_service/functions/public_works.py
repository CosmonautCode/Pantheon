"""Public works (doc 34, O5): when the Treasury holds more than its reserve, the Clerk gives a
day's paid work on the common field at the Farm to villagers who had no work yesterday. They
are paid the public salary for the share of the day worked; nobody is paid without working.
What the field makes goes to the Market stall.
"""

from __future__ import annotations

import json

from app import defaults
from app.foundation.common_service import agents, village_time
from app.foundation.database_service.repositories import bodies, events, world_state
from app.foundation.database_service.repositories import jobs as register
from app.world.economy_service.functions import econ_rules, ledger
from app.world.village_service import get_village_manager

__all__ = ["FIELD", "assign", "harvest", "post", "servants", "todo"]

FIELD = "farm"  # the common field
_DAY_SHARE = 6 / 8  # the model's working day (doc 34, step 4a)
_COMFORTABLE = 20  # villagers with this much cash do not need public works


def _today() -> dict:
    return json.loads(world_state.get("public_works") or "{}")


def assign(round_no: int, workplaces: dict[str, str]) -> list[str]:
    """At 07:00: choose today's workers, as many as the Treasury above its reserve can pay."""
    day = village_time.day_of(round_no)
    rules = econ_rules.get()
    worked = {e["actor"] for e in events.latest(1500, kind="worked")
              if village_time.day_of(e["round"]) == day - 1}  # fmt: skip
    servants = {s for s, p in workplaces.items() if p in rules["public_jobs"]}
    servants |= set(register.roles())
    idle = [b for b in bodies.all_bodies() if not b.is_dead and b.status != "away"
            and not agents.is_player(b.slug) and b.slug not in worked
            and b.slug not in servants and b.credits < _COMFORTABLE]  # fmt: skip
    day_pay = int(rules["salary"]) * _DAY_SHARE
    places = int(max(0.0, ledger.treasury() - defaults.PUBLIC_WORKS_RESERVE) // max(1, day_pay))
    chosen = [b.slug for b in idle[:places]]
    world_state.set_value("public_works", json.dumps({"day": day, "workers": chosen}))
    if chosen:
        names = ", ".join(bodies.get(s).first_name for s in chosen)
        text = (f"The Clerk posts public works for today: {names} may work the common field at "
                "the Farm, paid by the Treasury.")  # fmt: skip
        events.append(round_no, "public_works", actor="clerk", place="town_hall", text=text,
                      data={"reach": "village"})  # fmt: skip
    return chosen


def post(slug: str) -> str | None:
    found = _today()
    day = village_time.day_of(get_village_manager().current_round())
    return FIELD if found.get("day") == day and slug in found.get("workers", []) else None


def servants() -> list[tuple[str, int, str]]:
    """Today's public works, paid like public servants: ``(villager, full salary, post)``."""
    salary = int(econ_rules.get()["salary"])
    return [(slug, salary, FIELD) for slug in _today().get("workers", [])]


def harvest(goods: str, count: int) -> None:
    get_village_manager().add_to_market(goods, count)


def todo(slug: str) -> list[str]:
    if post(slug) is None:
        return []
    salary = econ_rules.get()["salary"]
    return [f"Public works today: work the common field at the Farm (work, or start_shift for "
            f"several hours). The Treasury pays €{salary} for a full day at 18:00."]  # fmt: skip
