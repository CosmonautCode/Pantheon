"""Facade of the analytics domain: the metrics M1 to M12."""

from __future__ import annotations

from typing import Any

from app.insight.analytics_service.functions import breakdowns as analytics_breakdowns
from app.insight.analytics_service.functions import history as analytics_history
from app.insight.analytics_service.functions import metrics as analytics_metrics
from app.insight.analytics_service.functions import society as analytics_society
from app.insight.analytics_service.functions import story as analytics_story
from app.insight.analytics_service.functions import system as analytics_system

__all__ = ["AnalyticsManager"]


class AnalyticsManager:
    """Measures the village; stateless."""

    def metrics(self) -> dict[str, Any]:
        return analytics_metrics.all_metrics()

    def breakdowns(self) -> dict[str, Any]:
        return analytics_breakdowns.breakdowns()

    def gini(self, values: list[int]) -> float:
        return analytics_metrics.gini(values)

    def history(self, limit: int = 500) -> list[dict[str, Any]]:
        return analytics_history.history(limit)

    async def on_round(self, round_no: int) -> None:
        """Keep one snapshot per village hour."""
        analytics_history.snapshot(round_no)

    def society(self) -> list[dict]:
        return analytics_society.health()

    def ending(self) -> dict[str, Any]:
        """Doc 34: whether the world has ended, and if so the reason and the run's stats."""
        return analytics_story.ending()

    def system(self) -> dict[str, Any]:
        return analytics_system.system()
