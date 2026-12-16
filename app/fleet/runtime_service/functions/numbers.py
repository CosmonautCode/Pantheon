"""Doc 34: new simulations get the economy model's numbers; older saves keep their own.

A world opened for the first time after doc 34 is marked. When it was already populated (a save
made before), the numbers it played with are pinned into its own settings, unless it set them.
"""

from __future__ import annotations

from app import defaults
from app.foundation.database_service.repositories import world_state
from app.foundation.sim_settings_service import get_sim_settings_manager

__all__ = ["OLD", "pin"]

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


def pin(populated: bool) -> list[str]:
    """Returns the keys pinned (none for a new world, or one already marked)."""
    if world_state.get(MARK):
        return []
    pinned = []
    if populated:
        manager = get_sim_settings_manager()
        saved = manager.saved()
        values = {k: v for k, v in OLD.items() if k not in saved}
        if "ECON_RULES" in values:
            values["ECON_RULES"] = {**defaults.factory("ECON_RULES"), **OLD["ECON_RULES"]}
        manager.set_values(values)
        pinned = sorted(values)
    world_state.set_value(MARK, "doc34")
    return pinned
