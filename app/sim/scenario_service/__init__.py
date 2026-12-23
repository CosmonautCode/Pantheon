"""Scenarios: interesting starts to play through and watch, with no goal (plan 39, feature 18)."""

from app.sim.scenario_service.models import Condition, Medals, ScenarioData, Step
from app.sim.scenario_service.service import ScenarioManager

__all__ = ["Condition", "Medals", "ScenarioData", "ScenarioManager", "Step",
           "get_scenario_manager"]  # fmt: skip

_manager = ScenarioManager()


def get_scenario_manager() -> ScenarioManager:
    return _manager
