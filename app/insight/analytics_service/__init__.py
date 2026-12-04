"""The metrics of doc 08."""

from app.insight.analytics_service.service import AnalyticsManager

__all__ = ["AnalyticsManager", "get_analytics_manager"]

_manager = AnalyticsManager()


def get_analytics_manager() -> AnalyticsManager:
    return _manager
