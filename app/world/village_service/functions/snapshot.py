"""The whole village in one dictionary, for the Viewer and the API."""

from __future__ import annotations

import json
from typing import Any

from app.foundation.common_service import village_time
from app.foundation.database_service.repositories import bodies, custom_items, items, world_state
from app.world.map_service import get_map_manager
from app.world.village_service.functions import boat, clock, closures, conditions, regime_style

__all__ = ["snapshot"]


def snapshot(*, include_map: bool = True) -> dict[str, Any]:
    maps = get_map_manager()
    round_no = clock.current_round()
    weather = maps.weather(clock.seed(), round_no)
    data: dict[str, Any] = {
        "round": round_no,
        "day": village_time.day_of(round_no),
        "hour": village_time.hour_of(round_no),
        "time": village_time.label(round_no),
        "night": village_time.is_night(round_no),
        "weather": weather,
        "season": maps.season(round_no),
        "season_text": maps.describe_season(round_no),
        "snow": maps.snow(),
        "paused": clock.is_paused(),
        "boat": boat.docked(round_no) or boat.charter(round_no),
        "paused_agents": sorted(clock.paused_agents()),
        # doc 34, O11: hours left in each work block (work_service keeps them in world_state)
        "working": {
            slug: block["left"] + 1
            for slug, block in json.loads(world_state.get("work_blocks") or "{}").items()
        },  # fmt: skip
        "agents": [b.model_dump() for b in bodies.all_bodies()],
    }
    # doc 35: Altis's people, the helicopter's last landing and the outbreak (kept by
    # the disaster domain in world_state; read here, so the village does not import it)
    data["visitors"] = json.loads(world_state.get("visitors") or "[]")
    data["flights"] = json.loads(world_state.get("flights") or "[]")  # helicopters on the ground
    data["crate"] = json.loads(world_state.get("aid_crate") or "null")
    outbreak = json.loads(world_state.get("outbreak") or "{}")
    data["zombies"] = sorted(outbreak.get("zombies", {}))
    data["infected"] = sorted(outbreak.get("infected", {}))
    data["guns"] = {s: kind for kind in _guns() for s in items.holders(kind)}  # worn at the hip
    grown = json.loads(world_state.get("overgrowth") or "{}").get("roads", {})
    data["overgrown_roads"] = {k: v for k, v in grown.items() if v > 20}
    data["government"] = regime_style.style()  # the flags on the map
    data["animals"] = {"farm": json.loads(world_state.get("farm_animals") or "null"),  # plan 39
                       "pets": json.loads(world_state.get("pets") or "[]"),
                       "trips": json.loads(world_state.get("fishing_trips") or "[]")}  # fmt: skip
    nation = json.loads(world_state.get("nations") or "{}").get("halden", {})
    data["flag"] = nation.get("flag")
    shut = frozenset(closures.closed_now(round_no))
    states = _place_states(maps, round_no, weather, shut)
    data["place_states"] = states  # doc 35: sent every time, so the viewer sees changes live
    if include_map:
        data["map"] = {"grid": list(maps.grid()), "key": maps.current_map(),
                       "walkable": maps.walkable()}  # fmt: skip
        data["places"] = [
            {"key": p.key, "name": p.name, "kind": p.kind, "x": p.x, "y": p.y, "w": p.w,
             "h": p.h, "door": p.door, "indoor": p.indoor, **states[p.key]}
            for p in maps.places()
        ]  # fmt: skip
    return data


_BUILT_IN_GUNS = ("m16",)  # the item catalogue's own: Altis's rifles (diplomacy)


def _guns() -> list[str]:
    """The item kinds that kill when used on someone."""
    return [*_BUILT_IN_GUNS, *(i["kind"] for i in custom_items.all_items()
                               if i["target_effects"].get("health", 0) <= -100)]  # fmt: skip


def _place_states(maps: Any, round_no: int, weather: str, shut: frozenset[str]) -> dict:
    """Each place's live state: open, condition and its state word, fire and overgrowth (the
    last two are filled by doc 35's fire and overgrowth steps)."""
    fires = json.loads(world_state.get("fires") or "{}")
    overgrown = json.loads(world_state.get("overgrowth") or "{}").get("places", {})
    boarded = json.loads(world_state.get("boarded") or "{}")
    burnt = json.loads(world_state.get("burnt") or "{}")
    building = {c["site"]: c for c in json.loads(world_state.get("build_contracts") or "[]")
                if c["status"] == "building" and c.get("site")}  # fmt: skip
    found = {}
    for p in maps.places():
        value = conditions.get(p.key)
        found[p.key] = {
            "name": p.name,  # a house is called after who lives there, which changes
            "open": maps.closed_reason(p.key, round_no, weather, shut) is None,
            "condition": value,
            "state": conditions.state(value),
            "fire": int(fires.get(p.key, 0)),
            "burnt": p.key in burnt,
            "boarded": p.key in boarded,
            "overgrowth": int(overgrown.get(p.key, 0)),
        }
        if p.key in building:  # doc 35: a building site, or a ruin being rebuilt
            c = building[p.key]
            found[p.key]["building"] = c["kind"]
            found[p.key]["progress"] = round(c["have"]["hours"] / max(1, c["need"]["hours"]), 2)
    return found
