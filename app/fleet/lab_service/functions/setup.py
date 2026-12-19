"""Turn an experiment's sides into worlds that can be played."""

from __future__ import annotations

from typing import Any

from app.config import APP_VERSION
from app.fleet.lab_service.models import Arm, LabSpec
from app.foundation.app_settings_service import get_app_settings_manager
from app.foundation.sim_settings_service import get_sim_settings_manager
from app.world.governance_service import get_governance_manager
from app.world.map_service import get_map_manager

__all__ = ["benchmark", "settings_of"]


def settings_of(spec: LabSpec) -> list[dict[str, Any]]:
    """Each side's world settings: its preset, then its own. Raises ``ValueError``."""
    presets, found = get_governance_manager().presets()["presets"], []
    maps = {m["key"] for m in get_map_manager().maps()}
    if len({a.label for a in spec.arms}) < len(spec.arms):
        raise ValueError("give each side its own name")
    for arm in spec.arms:
        if arm.government and arm.government not in presets:
            raise ValueError(f"there is no government preset called {arm.government}")
        if arm.map not in maps:
            raise ValueError(f"there is no map called {arm.map}")
        if arm.model and get_app_settings_manager().values()["ai_provider"] != "nvidia":
            raise ValueError("a side can have its own model only with NVIDIA as the provider")
        preset = presets[arm.government]["values"] if arm.government else {}
        values = {**preset, **arm.values}
        get_sim_settings_manager().validate(values)
        found.append(values)
    return found


def benchmark() -> LabSpec:
    return LabSpec(name=f"Benchmark {APP_VERSION}", arms=[Arm(label=f"Version {APP_VERSION}")],
                   runs=3, days=3, seed=1234, benchmark=True)  # fmt: skip
