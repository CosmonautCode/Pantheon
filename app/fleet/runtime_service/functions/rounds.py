"""Round mode (plan 31): the lane cap, the engine slots, and a change in a running world.

- ``lane_cap``: turns that may run at the same time in dynamic mode (D7). Local: the slots of
  the running engine. NVIDIA and Hybrid: the request concurrency (the limiter still keeps to
  the RPM of each key, D6).
- ``match_engine``: a running engine whose slots differ from what the mode wants restarts.
- ``set_mode``: the new mode applies at once (D2). When the engine must restart, no new turn
  starts until the running turns finish and the engine serves again (D8).
"""

from __future__ import annotations

from typing import Any

from app import defaults
from app.agent.local_model_service import get_local_model_manager
from app.foundation.app_settings_service import get_app_settings_manager
from app.foundation.events_service import get_event_hub
from app.foundation.sim_settings_service import get_sim_settings_manager
from app.sim.turn_service import get_turn_manager

__all__ = ["MODES", "info", "lane_cap", "match_engine", "set_mode", "wanted_slots", "wire"]

MODES = ("turns", "dynamic")


def lane_cap() -> int:
    saved = get_app_settings_manager().values()
    if saved["ai_provider"] == "local":
        return get_local_model_manager().engine_slots()
    return max(1, int(saved["llm_concurrency"]))


def wire() -> None:
    get_turn_manager().set_lane_cap(lane_cap)


def wanted_slots() -> int:
    """Engine slots for the open simulation: more than one only in dynamic mode."""
    saved = get_app_settings_manager().values()
    if defaults.TURN_MODE != "dynamic" or saved["ai_provider"] == "nvidia":
        return 1
    return get_local_model_manager().dynamic_slots(saved["local_model"])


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


async def set_mode(mode: str) -> dict[str, Any]:
    if mode not in MODES:
        raise ValueError(f"round mode is one of {', '.join(MODES)}")
    get_sim_settings_manager().set_values({"TURN_MODE": mode})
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
    keys = len(saved["nvidia_keys"]) or 1
    return {
        "mode": defaults.TURN_MODE, "provider": saved["ai_provider"], "rpm": saved["llm_rpm"],
        "keys": keys, "concurrency": saved["llm_concurrency"],
        "local_slots": get_local_model_manager().dynamic_slots(saved["local_model"]),
    }  # fmt: skip
