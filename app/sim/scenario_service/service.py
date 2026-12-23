"""Facade of the scenario domain: the files and the one in play."""

from __future__ import annotations

from typing import Any

from app.sim.scenario_service.functions import library as scenario_library
from app.sim.scenario_service.functions import progress as scenario_progress
from app.sim.scenario_service.models import ScenarioData

__all__ = ["ScenarioManager"]


class ScenarioManager:
    """Starts a world as a story to watch; stateless."""

    def built_in(self) -> tuple[ScenarioData, ...]:
        return scenario_library.built_in()

    def read(self, raw: list[dict[str, Any]]) -> list[ScenarioData]:
        return scenario_library.read(raw)

    def problems(self, data: ScenarioData) -> list[str]:
        return scenario_library.problems(data)

    def settings_of(self, data: ScenarioData) -> dict[str, Any]:
        return scenario_library.settings_of(data)

    def card(self, data: ScenarioData) -> dict[str, Any]:
        """What the Scenarios screen shows of one."""
        return data.model_dump(include={"key", "label", "tagline", "story", "builtin", "map",
                                        "days", "powers"})  # fmt: skip

    def begin(self, data: ScenarioData, round_no: int) -> None:
        scenario_progress.begin(data, round_no)

    def view(self, round_no: int) -> dict[str, Any] | None:
        return scenario_progress.view(round_no)

    def allowed(self, power: str) -> bool:
        return scenario_progress.allowed(power)

    async def after_round(self, round_no: int) -> None:
        """Between two hours: is the story's last day over?"""
        scenario_progress.check(round_no)
