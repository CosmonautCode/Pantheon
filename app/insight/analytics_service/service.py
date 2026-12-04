"""Facade of the analytics domain: the metrics M1 to M12."""

from __future__ import annotations

from typing import Any

from app.insight.analytics_service.functions import metrics as analytics_metrics

__all__ = ["AnalyticsManager"]


class AnalyticsManager:
    """Measures the village; stateless."""

    def metrics(self) -> dict[str, Any]:
        return analytics_metrics.all_metrics()

    def gini(self, values: list[int]) -> float:
        return analytics_metrics.gini(values)
