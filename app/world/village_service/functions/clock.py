"""The world clock: the current round, the seed, pause and speed (kept in ``world_state``)."""

from __future__ import annotations

import json

from app.foundation.common_service import village_time
from app.foundation.database_service.repositories import world_state

__all__ = [
    "advance",
    "current_round",
    "is_paused",
    "map_key",
    "set_map_key",
    "paused_agents",
    "set_agent_paused",
    "seed",
    "set_paused",
    "set_seed",
    "set_speed",
    "speed",
    "time_label",
]


def current_round() -> int:
    return world_state.get_int("round", 0)


def advance() -> int:
    """Move the clock one village hour on. Returns the new round."""
    new_round = current_round() + 1
    world_state.set_value("round", new_round)
    return new_round


def seed() -> int:
    return world_state.get_int("seed", 7)


def set_seed(value: int) -> None:
    if world_state.get("seed") is None:
        world_state.set_value("seed", value)


def is_paused() -> bool:
    return world_state.get("paused", "1") == "1"


def set_paused(paused: bool) -> None:
    world_state.set_value("paused", "1" if paused else "0")


def speed(default: float) -> float:
    """Real seconds per village hour."""
    return float(world_state.get("seconds_per_round") or default)


def set_speed(seconds: float) -> None:
    world_state.set_value("seconds_per_round", max(0.0, seconds))


def time_label(round_no: int | None = None) -> str:
    return village_time.label(current_round() if round_no is None else round_no)


def paused_agents() -> set[str]:
    return set(json.loads(world_state.get("paused_agents") or "[]"))


def set_agent_paused(slug: str, paused: bool) -> None:
    found = paused_agents()
    found = found | {slug} if paused else found - {slug}
    world_state.set_value("paused_agents", json.dumps(sorted(found)))


def map_key() -> str:
    return world_state.get("map") or "halden"


def set_map_key(key: str) -> None:
    world_state.set_value("map", key)
