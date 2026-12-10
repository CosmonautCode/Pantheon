"""The Desk's read models run in the thread pool, so a slow page over a long log never pauses
the village clock, which runs on the event loop."""

from __future__ import annotations

import asyncio

from fastapi.testclient import TestClient

from app.config import get_settings
from app.insight.analytics_service.functions import metrics as analytics_metrics
from app.insight.inspect_service.functions import village_view
from app.main import create_app


def _on_loop() -> bool:
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return False
    return True


def test_the_metrics_and_days_pages_are_built_off_the_event_loop(settings, fake, monkeypatch):
    monkeypatch.setattr("app.main.get_settings", lambda: settings)
    seen: dict[str, bool] = {}
    monkeypatch.setattr(
        analytics_metrics, "all_metrics", lambda: seen.update(metrics=_on_loop()) or {}
    )
    monkeypatch.setattr(village_view, "days", lambda: seen.update(days=_on_loop()) or [])
    with TestClient(create_app()) as client:
        assert client.get("/api/metrics").json() == {}
        assert client.get("/api/days").json() == []
    get_settings.cache_clear()
    assert seen == {"metrics": False, "days": False}
