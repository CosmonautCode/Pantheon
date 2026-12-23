"""Round mode (plan 31): the lane cap, the engine slots, and a change in a running world.

- ``lane_cap``: turns that may run at the same time in dynamic mode (D7): the simulation's
  ``TURN_LANES``. Local: the slots of the running engine (``TURN_LANES``, lowered to what the
  graphics card fits). NVIDIA and Hybrid: no more than the request concurrency (the limiter
  still keeps to the RPM of each key, D6).
- ``match_engine``: a running engine whose slots differ from what the mode wants restarts.
- ``set_mode``: the new mode applies at once (D2). When the engine must restart, no new turn
  starts until the running turns finish and the engine serves again (D8).
"""

from __future__ import annotations

from typing import Any

from app import defaults
from app.agent.llm_service import get_llm_manager
from app.agent.local_model_service import get_local_model_manager
from app.foundation.app_settings_service import get_app_settings_manager
from app.foundation.events_service import get_event_hub
from app.foundation.sim_settings_service import get_sim_settings_manager
from app.sim.turn_service import get_turn_manager

__all__ = ["MAX_LANES", "MODES", "info", "lane_cap", "match_engine", "set_mode", "wanted_slots",
           "wire"]  # fmt: skip

MODES = ("turns", "dynamic")
MAX_LANES = 8


def lane_cap() -> int:
    saved = get_app_settings_manager().values()
    if saved["ai_provider"] == "local":
        return get_local_model_manager().engine_slots()
    return max(1, min(int(defaults.TURN_LANES), int(saved["llm_concurrency"])))


def wire() -> None:
    get_turn_manager().set_lane_cap(lane_cap)


def wanted_slots() -> int:
    """Engine slots for the open simulation: more than one only in dynamic mode."""
    saved = get_app_settings_manager().values()
    if defaults.TURN_MODE != "dynamic" or saved["ai_provider"] == "nvidia":
        return 1
    return get_local_model_manager().slots_for(saved["local_model"], int(defaults.TURN_LANES))


async def match_engine() -> bool:
    """Restart a running engine whose slots differ from ``wanted_slots``. True if it did."""
    local = get_local_model_manager()
    engine = local.engine()
    if engine["state"] not in ("running", "starting") or not engine["model"]:
        return False
    want = wanted_slots()
    if int(engine["flags"].get("slots", 1)) == want:
        return False
    thinking = get_app_settings_manager().values()["local_thinking"]
    await local.start_engine(engine["model"], thinking=thinking, slots=want)
    return True


async def set_mode(mode: str, lanes: int | None = None) -> dict[str, Any]:
    """The mode, and how many villagers may act at the same time (``lanes``, 1 to 8)."""
    if mode not in MODES:
        raise ValueError(f"round mode is one of {', '.join(MODES)}")
    values: dict[str, Any] = {"TURN_MODE": mode}
    if lanes is not None:
        values["TURN_LANES"] = lanes
    get_sim_settings_manager().set_values(values)  # raises ValueError outside 1 to 8
    turns, hub = get_turn_manager(), get_event_hub()
    turns.wake()  # the runner reads the mode before its next start
    engine = get_local_model_manager().engine()
    restart = engine["state"] in ("running", "starting") and engine["model"] and int(
        engine["flags"].get("slots", 1)
    ) != wanted_slots()  # fmt: skip
    if restart:
        hub.publish("system.status", state="round_mode",
                    text="Changing round mode: the engine restarts.")  # fmt: skip
        turns.hold_lanes()
        try:
            await turns.lanes_idle()
            await match_engine()
        finally:
            turns.release_lanes()
    elif turns.acting() > 1 and mode == "turns":
        hub.publish("system.status", state="round_mode",
                    text="Round mode changes when the turns now running finish.")  # fmt: skip
    return info()


def info() -> dict[str, Any]:
    """The mode and what the warning under Dynamic needs (plan 31, User interface)."""
    saved = get_app_settings_manager().values()
    keys = len(get_app_settings_manager().api_keys()) or 1  # the online provider's (plan 41)
    return {
        "mode": defaults.TURN_MODE, "provider": saved["ai_provider"], "rpm": saved["llm_rpm"],
        "online": get_llm_manager().preset(saved["llm_provider"])["name"],
        "keys": keys, "concurrency": saved["llm_concurrency"], "lanes": defaults.TURN_LANES,
        "max_lanes": MAX_LANES,
        "local_slots": get_local_model_manager().slots_for(saved["local_model"], MAX_LANES),
    }  # fmt: skip
