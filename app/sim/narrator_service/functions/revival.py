"""The Overseer revives a dead villager (doc 34 section 3). Death stays final for the villagers:
only the Overseer can do this, and the village sees a mystery that points at the Statue.

The villager wakes at the Graveyard with health 60, energy 60 and fullness 50. Its cash and
things stay as they were; offices it held stay lost. It goes back to its own house if no living
villager has taken it, else to an empty house, else it has no home (the housing rules apply).
"""

from __future__ import annotations

from app.foundation.common_service import agents
from app.foundation.database_service.repositories import bodies, events
from app.sim.turn_service import get_turn_manager
from app.world.map_service import get_map_manager
from app.world.village_service import get_village_manager

__all__ = ["dead", "revive"]

WAKE = {"health": 60, "energy": 60, "fullness": 50}


def dead() -> list[dict]:
    """The dead villagers (the player is never revived this way)."""
    return [{"slug": b.slug, "name": b.name, "role": b.role} for b in bodies.all_bodies()
            if b.is_dead and not agents.is_player(b.slug)]  # fmt: skip


def _home(slug: str, own: int) -> int:
    village = get_village_manager()
    if own and not [s for s in village.residents(own) if s != slug]:
        return own
    empty = village.empty_houses()
    return empty[0] if empty else 0


def revive(slug: str) -> dict:
    """Raises ``ValueError`` for a villager who is not dead."""
    body = bodies.get(slug)
    if body is None or not body.is_dead or agents.is_player(slug):
        raise ValueError(f"{slug} is not a dead villager")
    village = get_village_manager()
    round_no = village.current_round()
    home = _home(slug, body.home)
    where = get_map_manager().or_fallback("graveyard")  # doc 35: a map may have no Graveyard
    bodies.update(slug, status="awake", status_until=None, buried_round=None, place=where,
                  zero_energy_since=None, needs_round=round_no, **WAKE)  # fmt: skip
    village.move_in(slug, home, round_no)
    events.append(round_no, "revived", actor=slug, place=where, data={"reach": "village"},
                  text=f"A mysterious event: {body.name} walked out of the Graveyard, alive. Some "
                  "say the Statue of Themis on the cape was glowing that night.")  # fmt: skip
    events.append(round_no, "revived_memory", actor="overseer", target=slug, place=None,
                  public=False, text="You woke among the graves. The last thing you remember is "
                  "your death. You feel that the Statue watched over you.")  # fmt: skip
    get_turn_manager().clear_ending()
    get_turn_manager().deliver()  # the map shows it now, also while paused
    return {"slug": slug, "home": home}
