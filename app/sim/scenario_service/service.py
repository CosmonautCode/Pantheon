"""Facade of the scenario domain: the files, the one in play, and the achievements."""

from __future__ import annotations

from typing import Any

from app.foundation.app_settings_service import get_app_settings_manager
from app.sim.scenario_service.functions import achievements as scenario_achievements
from app.sim.scenario_service.functions import library as scenario_library
from app.sim.scenario_service.functions import metrics as scenario_metrics
from app.sim.scenario_service.functions import progress as scenario_progress
from app.sim.scenario_service.models import ScenarioData

__all__ = ["ScenarioManager"]


class ScenarioManager:
    """Gives a world a goal and says when it is reached; stateless."""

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
        return {**data.model_dump(include={"key", "label", "tagline", "story", "builtin", "map",
                                           "days", "powers"}),
                "goals": [scenario_metrics.words(c) for c in data.win],
                "losing": [scenario_metrics.words(c) for c in data.lose],
                "best": get_app_settings_manager().best_scores().get(data.key)}  # fmt: skip

    def measures(self) -> dict[str, str]:
        return dict(scenario_metrics.LABELS)

    def begin(self, data: ScenarioData, round_no: int) -> None:
        scenario_progress.begin(data, round_no)

    def view(self, round_no: int) -> dict[str, Any] | None:
        return scenario_progress.view(round_no)

    def allowed(self, power: str) -> bool:
        return scenario_progress.allowed(power)

    def achievements(self) -> list[dict]:
        return scenario_achievements.view()

    async def after_round(self, round_no: int) -> None:
        """Between two hours: the goals, then the achievements."""
        scenario_progress.check(round_no)
        scenario_achievements.check(round_no)
