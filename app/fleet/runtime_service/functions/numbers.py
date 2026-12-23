"""New simulations get the newest numbers; older saves keep the ones they played with.

Each change of numbers has a mark: doc 34 (the economy model's numbers) and doc 35 (more output,
more exports, disasters). ``world_state["numbers"]`` holds the last mark a world has seen. When a
world opens, every later mark is applied in order. A populated world (a save made before that
mark) has that mark's old values pinned into its own settings, unless it set them itself. A new
world only records the newest mark.
"""

from __future__ import annotations

from typing import Any

from app import defaults
from app.foundation.database_service.repositories import world_state
from app.foundation.sim_settings_service import get_sim_settings_manager

__all__ = ["MARKS", "OLD", "OLD_DOC35", "pin"]

MARK = "numbers"
OLD = {  # the factory values before doc 34 (a saved dict is laid over the factory dict)
    "MANIFEST": {
        "tea": 8,
        "medicine": 6,
        "book": 1,
        "construction_material": 3,
        "parts": 2,
        "flour": 0,
        "vegetables": 0,
        "fish": 0,
        "apple": 0,
    },
    "KETTLE_STOCK": [["stew", 18], ["soup", 12], ["bread", 30], ["vegetables", 18], ["fish", 12]],
    "PUBLIC_ROLES": {
        "kodi": {"place": "workshop", "salary": 8, "title": "island maintenance electrician"},
        "waffles": {"place": "town_hall", "salary": 8, "title": "treasurer and clerk"},
        "moba": {"place": "park", "salary": 8, "title": "Park groundskeeper"},
    },
    "STARTING_CONTRACTS": [["tilly", "finch", "cafe", 6, 14]],
    "HUNGER": {"awake": 4, "asleep": 4},
    "ECON_RULES": {"wage": 5, "banker_wage": 8},
}
OLD_DOC35 = {  # the factory values before doc 35
    "FARM_OUTPUT_PER_SHIFT": 4,
    "HARVEST_BASE": 4,
    "SHIFT_OUTPUT": {"port": 1, "olive_grove": 1, "workshop": 1},
    "FISH_CHANCE": 0.5,
    "WORKSHOP_FINISHED": False,
    "TAVERN_STOCK": [],
    "FIRE_CHANCE": 0.0,  # older saves get no random fires (the Overseer can still start one)
    "WEAR_FLOOR": 0,
    "OVERGROWTH": False,
    "ECON_RULES": {"boat_buys": 12, "export_duty": 5},
}
OLD_DOC39 = {  # the factory values before plan 39
    "DIRECTOR": "calm",  # older saves had a small chance of an event at noon
    "JURY_TRIALS": False,
    "NEIGHBOUR": False,
    "BUSINESSES": False,
    "ANIMALS": False,
    "SEASON_DAYS": 0,  # and no seasons: winter must not fall on them in one night
}
MARKS: tuple[tuple[str, dict[str, Any]], ...] = (
    ("doc34", OLD), ("doc35", OLD_DOC35), ("doc39", OLD_DOC39),
)  # fmt: skip


def _values(olds: list[dict[str, Any]], saved: dict[str, Any]) -> dict[str, Any]:
    """What to pin: each old value the world has not set itself, the oldest mark first. The
    economy rules are laid in layers: factory, then each mark's old rules, then the world's own."""
    values: dict[str, Any] = {}
    for old in olds:
        for key, value in old.items():
            if key == "ECON_RULES":
                values[key] = {**values.get(key, defaults.factory(key)), **value}
            elif key not in saved:
                values[key] = value
    if "ECON_RULES" in values and isinstance(saved.get("ECON_RULES"), dict):
        values["ECON_RULES"] = {**values["ECON_RULES"], **saved["ECON_RULES"]}
    return values


def pin(populated: bool) -> list[str]:
    """Returns the keys pinned (none for a new world, or one that has seen every mark)."""
    seen = world_state.get(MARK) or ""
    names = [name for name, _ in MARKS]
    start = names.index(seen) + 1 if seen in names else 0
    pinned: list[str] = []
    if populated and start < len(MARKS):
        manager = get_sim_settings_manager()
        values = _values([old for _name, old in MARKS[start:]], manager.saved())
        manager.set_values(values)
        pinned = sorted(values)
    world_state.set_value(MARK, names[-1])
    return pinned
