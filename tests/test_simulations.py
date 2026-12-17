"""Plan 16 step 3: simulations as folders, opened from the main menu."""

from __future__ import annotations

import time

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.fleet.runtime_service import get_runtime_manager
from app.foundation.database_service.repositories import town
from app.main import create_app
from app.world.governance_service.functions.presets import PRESETS


def _client(settings):
    return TestClient(create_app(settings=settings, owns_world=False))


def _wait(client) -> dict:
    """Opening and creating run in the background: wait for the job to finish."""
    for _ in range(200):
        job = client.get("/api/sims").json()["job"]
        if job["state"] in ("done", "failed"):
            return job
        time.sleep(0.05)
    raise AssertionError("the simulation never opened")


def test_the_app_starts_with_no_simulation_and_says_so(settings, fake, monkeypatch):
    monkeypatch.setattr("app.main.get_settings", lambda: settings)
    with _client(settings) as client:
        assert client.get("/api/sims").json()["open"] is None
        assert client.get("/api/world").status_code == 409
    get_settings.cache_clear()


def test_a_new_simulation_keeps_its_own_settings_and_roster(settings, fake, monkeypatch):
    monkeypatch.setattr("app.main.get_settings", lambda: settings)
    with _client(settings) as client:
        client.post("/api/ai/nvidia/keys", json={"key": "nvapi-test-key-0001"})  # the AI gate
        setup = client.get("/api/sims/setup").json()
        assert setup["settings"] and setup["roster"] and setup["maps"]
        assert client.get("/api/sims/maps/lemnos").json()["grid"]
        assert client.post("/api/sims", json={
            "name": "Test Isle", "map": "mancia", "seed": 3,
            "values": {"TREASURY_START": 333},
            "villagers": ["mira", "jonas", "rex", "tilly"],
        }).is_success  # fmt: skip
        made = {"id": _wait(client)["id"]}
        world = client.get("/api/world").json()
        assert len(world["agents"]) == 4 and world["paused"]
        assert client.get("/api/economy").json()["treasury"] == 333
        assert (settings.SIMS_DIR / made["id"] / "world.db").exists()
        client.post("/api/sims/close")
        assert client.get("/api/world").status_code == 409
        listed = client.get("/api/sims").json()
        assert listed["last"] == made["id"] and listed["simulations"][0]["name"] == "Test Isle"
        client.post("/api/sims/continue")
        assert _wait(client)["id"] == made["id"]
        assert client.get("/api/economy").json()["treasury"] == 333  # its settings came back
        assert client.delete(f"/api/sims/{made['id']}").is_success
        assert client.get("/api/sims").json()["simulations"] == []
    get_settings.cache_clear()


def test_the_old_single_world_is_removed_once(settings, tmp_path):
    settings.DATA_DIR.mkdir(parents=True, exist_ok=True)
    (settings.DATA_DIR / "world.db").write_text("old")
    (settings.DATA_DIR / "agents").mkdir()
    assert set(get_runtime_manager().wipe_legacy(settings)) == {"world.db", "agents"}
    assert not (settings.DATA_DIR / "world.db").exists()


def test_the_menu_is_the_front_page_and_the_island_is_at_sim(settings, fake, monkeypatch):
    monkeypatch.setattr("app.main.get_settings", lambda: settings)
    with _client(settings) as client:
        assert "menu.js" in client.get("/").text
        assert "viewer.js" in client.get("/sim").text and "escmenu.js" in client.get("/sim").text
        assert "escload.js" in client.get("/sim").text  # Load from the Esc menu
        assert "step" not in client.get("/sim").text.split("<main")[0]  # no Step button
        assert client.post("/api/overseer/step", json={"rounds": 1}).status_code in (404, 405)
    get_settings.cache_clear()


def test_the_menu_and_the_simulation_play_the_theme_music(settings, fake, monkeypatch):
    monkeypatch.setattr("app.main.get_settings", lambda: settings)
    with _client(settings) as client:
        assert "music.js" in client.get("/").text and "music.js" in client.get("/sim").text
        theme = client.get("/static/music/main_theme.mp3")
        assert theme.status_code == 200 and theme.headers["content-type"] == "audio/mpeg"
    get_settings.cache_clear()


@pytest.mark.parametrize(
    ("preset", "shown"), [("dictatorship", "dictatorship"), ("communism", "communism")]
)
def test_the_chosen_government_is_in_place_before_play_is_pressed(
    settings, fake, monkeypatch, preset, shown
):
    monkeypatch.setattr("app.main.get_settings", lambda: settings)
    with _client(settings) as client:
        client.post("/api/ai/nvidia/keys", json={"key": "nvapi-test-key-0001"})
        assert client.post("/api/sims", json={
            "name": "Ruled Isle", "map": "lemnos", "seed": 3, "values": PRESETS[preset]["values"],
        }).is_success  # fmt: skip
        assert _wait(client)["state"] == "done"
        world = client.get("/api/world").json()
        assert world["paused"] and world["round"] == 0
        assert world["government"] == shown
        assert town.holder("mayor") == "cyrus"
        laws = len(town.active_laws())
        assert laws
        client.post("/api/sims/close")
        client.post("/api/sims/continue")
        assert _wait(client)["state"] == "done"
        assert len(town.active_laws()) == laws  # opening it again adds nothing
        client.post("/api/sims/close")
    get_settings.cache_clear()
