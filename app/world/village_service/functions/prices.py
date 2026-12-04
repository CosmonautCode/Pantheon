"""Price factors the Overseer sets (god tools): 1.0 is normal. ``all`` scales every price;
``wage`` scales pay. Keys are item kinds or ``meal``, ``drink``, ``treatment``.
"""

from __future__ import annotations

import json

from app.foundation.database_service.repositories import world_state

__all__ = ["factor", "factors", "price", "set_factor"]


def factors() -> dict[str, float]:
    return json.loads(world_state.get("price_factors") or "{}")


def set_factor(key: str, value: float) -> None:
    found = factors()
    if abs(value - 1.0) < 1e-6:
        found.pop(key, None)
    else:
        found[key] = round(max(0.0, min(20.0, value)), 3)
    world_state.set_value("price_factors", json.dumps(found))


def factor(key: str) -> float:
    found = factors()
    general = 1.0 if key == "wage" else found.get("all", 1.0)
    return found.get(key, 1.0) * general


def price(key: str, base: int) -> int:
    return max(0 if factor(key) == 0 else 1, round(base * factor(key)))
