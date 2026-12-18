"""The API serves the world, agents, turns and the Overseer's controls."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.config import get_settings
from app.insight.analytics_service import get_analytics_manager
from app.main import create_app


def test_the_api_serves_the_world_and_the_overseer_controls(settings, fake, monkeypatch):
    monkeypatch.setattr("app.main.get_settings", lambda: settings)
    with TestClient(create_app()) as client:
        world = client.get("/api/world").json()
        assert len(world["agents"]) == 17 and len(world["map"]["grid"]) == 32
        assert len(world["places"]) == 36 and world["paused"] is True
        assert client.get("/api/agents/mira").json()["name"] == "Mira Vance"
        assert client.get("/api/agents/nobody").status_code == 404
        assert client.post("/api/overseer/message", json={"agent": "mira", "text": "Hi"}).is_success
        assert (
            client.post("/api/overseer/message", json={"agent": "x", "text": "Hi"}).status_code
            == 404
        )
        assert client.post("/api/overseer/speed", json={"seconds_per_round": 30}).is_success
        assert "PANTHEON" in client.get("/sim").text
        assert client.get("/static/viewer/viewer.js").status_code == 200
        assert client.get("/desk").status_code == 200
    get_settings.cache_clear()


def test_the_desk_read_models_and_metrics_answer(settings, fake, monkeypatch):
    monkeypatch.setattr("app.main.get_settings", lambda: settings)
    with TestClient(create_app()) as client:
        metrics = client.get("/api/metrics").json()
        assert metrics["M1 population"]["living"] == 17
        assert metrics["M8 economy"]["gini"] == 0.0
        matrix = client.get("/api/relationships/matrix").json()
        assert matrix["cells"]["mira"]["jonas"]["trust"] == 50
        assert "proposals" in client.get("/api/town").json()
        assert client.get("/api/economy").json()["treasury"] == 2000  # doc 35
        assert metrics["M8 economy"]["treasury"] == 2000  # doc 35
        lines = client.get("/api/events/export").text.strip().splitlines()
        assert len(lines) == 18  # each villager woke up, and the Clerk named the government
        assert any("The Clerk announces: the" in line for line in lines)
    get_settings.cache_clear()


def test_metrics_are_reused_until_a_new_event_then_measured_again(settings, fake, monkeypatch):
    monkeypatch.setattr("app.main.get_settings", lambda: settings)
    with TestClient(create_app()) as client:
        first = get_analytics_manager().metrics()
        assert get_analytics_manager().metrics() is first  # nothing happened: no new work
        god = {"action": "money", "amount": 5, "message": "A gift."}
        assert client.post("/api/overseer/god", json=god).is_success
        assert client.get("/api/metrics").json()["M8 economy"]["credits"]["mira"] == 25
    get_settings.cache_clear()
