"""Plan 31: the engine slots and the round mode setting."""

from __future__ import annotations

from pathlib import Path

import pytest

from app import defaults
from app.agent.local_model_service.functions import engine_args, fit
from app.fleet.runtime_service.functions import rounds
from app.foundation.app_settings_service import get_app_settings_manager
from app.foundation.sim_settings_service import get_sim_settings_manager

GB = 1024**3
MODEL = {"size": 2.7 * GB, "params_b": 4, "active_b": 4, "layers": 32, "kv_kb_per_token": 32,
         "context": 16384}  # fmt: skip


def _card(vram_gb: float) -> dict:
    return {"gpu": {"vram_gb": vram_gb}, "ram_gb": 32, "threads": 24}


def _arg(args: list[str], flag: str) -> str:
    return args[args.index(flag) + 1]


def test_the_engine_gives_each_slot_the_full_turn_context():
    args = engine_args.command(Path("s"), Path("m"), "m", 1, 8192, {"slots": 3}, 0)
    assert _arg(args, "-np") == "3"
    assert _arg(args, "-c") == str(8192 * 3)


def test_the_engine_on_the_processor_uses_one_slot():
    args = engine_args.command(Path("s"), Path("m"), "m", 1, 8192, {"slots": 3}, 1)
    assert _arg(args, "-np") == "1"
    assert _arg(args, "-c") == "8192"


def test_slots_are_capped_by_the_graphics_card_memory():
    assert fit.slots(MODEL, _card(8), 3) == 3  # 2.7 GB + 3 x 0.5 GB fits in 8 GB
    assert fit.slots(MODEL, _card(4.8), 3) == 2
    assert fit.slots(MODEL, _card(3.9), 3) == 1


def test_a_model_that_does_not_fit_the_card_gets_one_slot():
    assert fit.slots(MODEL, {"gpu": None, "ram_gb": 32, "threads": 24}, 3) == 1


def test_the_round_mode_is_turns_unless_the_simulation_chooses_dynamic(world):
    assert defaults.TURN_MODE == "turns"
    get_sim_settings_manager().set_values({"TURN_MODE": "dynamic"})
    assert defaults.TURN_MODE == "dynamic"


def test_an_unknown_round_mode_is_refused(world):
    with pytest.raises(ValueError):
        get_sim_settings_manager().set_values({"TURN_MODE": "fast"})


def test_nvidia_lanes_follow_the_chosen_number_up_to_the_request_concurrency(world):
    get_sim_settings_manager().set_values({"TURN_MODE": "dynamic", "TURN_LANES": 5})
    get_app_settings_manager().set_values({"ai_provider": "nvidia", "llm_concurrency": 6})
    assert rounds.lane_cap() == 5
    get_app_settings_manager().set_values({"llm_concurrency": 3})
    assert rounds.lane_cap() == 3
    assert rounds.wanted_slots() == 1  # NVIDIA needs no engine slots


def test_the_number_at_the_same_time_is_from_one_to_eight(world):
    for bad in (0, 9):
        with pytest.raises(ValueError):
            get_sim_settings_manager().set_values({"TURN_LANES": bad})
    get_sim_settings_manager().set_values({"TURN_LANES": 8})
    assert defaults.TURN_LANES == 8


def test_local_lanes_follow_the_running_engine_slots(world):
    get_app_settings_manager().set_values({"ai_provider": "local"})
    assert rounds.lane_cap() == 1  # no engine runs


async def test_a_mode_change_applies_and_reports_the_warning_facts(world):
    get_app_settings_manager().set_values({"ai_provider": "nvidia", "llm_rpm": 30})
    found = await rounds.set_mode("dynamic", 3)
    assert found["mode"] == "dynamic" and found["lanes"] == 3
    assert found["rpm"] == 30 and found["provider"] == "nvidia"
    with pytest.raises(ValueError):
        await rounds.set_mode("fast")
