"""The API serves the world, agents, turns and the Overseer's controls."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import create_app


def test_the_api_serves_the_world_and_the_overseer_controls(settings, fake, monkeypatch):
    monkeypatch.setattr("app.main.get_settings", lambda: settings)
    with TestClient(create_app()) as client:
        world = client.get("/api/world").json()
        assert len(world["agents"]) == 10 and len(world["map"]["grid"]) == 32
        assert len(world["places"]) == 23 and world["paused"] is True
        assert client.get("/api/agents/mira").json()["name"] == "Mira Vance"
        assert client.get("/api/agents/nobody").status_code == 404
        assert client.post("/api/overseer/message", json={"agent": "mira", "text": "Hi"}).is_success
        assert (
            client.post("/api/overseer/message", json={"agent": "x", "text": "Hi"}).status_code
            == 404
        )
        assert client.post("/api/overseer/speed", json={"seconds_per_round": 30}).is_success
        assert "THE MATRIX" in client.get("/").text
        assert client.get("/static/viewer/viewer.js").status_code == 200
        assert client.get("/desk").status_code == 200
    get_settings.cache_clear()
