"""Plan 18: the editors' library. Built-in maps and agents are read-only and can be copied;
copies are saved as files, checked, and used by new simulations, which keep their own map."""

from __future__ import annotations

import json
import time

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.fleet.library_service import get_library_manager
from app.main import create_app
from app.world.map_service import get_map_manager
from app.world.map_service.functions import places


@pytest.fixture(autouse=True)
def _own_maps(monkeypatch):
    """Maps registered here (copies, simulations' copies) do not leak into other tests."""
    monkeypatch.setattr(places, "MAPS", dict(places.MAPS))
    yield
    places.select("halden")


def _client(settings):
    return TestClient(create_app(settings=settings, owns_world=False))


def _wait(client) -> dict:
    for _ in range(200):
        job = client.get("/api/sims").json()["job"]
        if job["state"] in ("done", "failed"):
            return job
        time.sleep(0.05)
    raise AssertionError("the simulation never opened")


def test_built_in_maps_are_read_only_and_copies_are_saved_as_files(settings, monkeypatch):
    monkeypatch.setattr("app.main.get_settings", lambda: settings)
    with _client(settings) as client:
        listed = {m["key"]: m for m in client.get("/api/editor/maps").json()}
        assert all(listed[k]["builtin"] for k in ("lemnos", "mancia"))
        assert "halden" not in listed  # retired: no longer offered
        lemnos = client.get("/api/editor/maps/lemnos").json()
        assert client.put("/api/editor/maps/lemnos", json=lemnos).status_code == 422
        copy = client.post("/api/editor/maps/lemnos/copy", json={"name": "My Lemnos"}).json()
        assert copy["key"] == "my-lemnos" and copy["based_on"] == "lemnos"
        assert (settings.LIBRARY_DIR / "maps" / "my-lemnos.json").is_file()
        assert client.post("/api/editor/maps/check", json=copy).json() == []
        assert not client.get("/api/editor/maps").json()[-1]["builtin"]
        assert client.delete("/api/editor/maps/my-lemnos").json() == {"deleted": True}
        assert "my-lemnos" not in {m["key"] for m in client.get("/api/editor/maps").json()}
    get_settings.cache_clear()


def test_the_checks_name_a_place_standing_in_the_sea(settings, monkeypatch):
    monkeypatch.setattr("app.main.get_settings", lambda: settings)
    with _client(settings) as client:
        mancia = client.get("/api/editor/maps/mancia").json()
        mancia["places"]["square"] = [1, 1, 4, 3]  # the corner of the map is open sea
        found = client.post("/api/editor/maps/check", json=mancia).json()
        assert any(p["place"] == "square" and "water" in p["text"] for p in found)
    get_settings.cache_clear()


def test_built_in_agents_are_copied_and_unknown_skills_are_refused(settings, monkeypatch):
    monkeypatch.setattr("app.main.get_settings", lambda: settings)
    with _client(settings) as client:
        agents = {a["slug"]: a for a in client.get("/api/editor/agents").json()}
        assert agents["mira"]["builtin"] and len(agents) == 18
        copy = client.post("/api/editor/agents/mira/copy", json={"name": "Mira Two"}).json()
        assert copy["slug"] == "mira_two" and not copy["builtin"]
        copy["skills"] = {"juggling": 2}
        assert client.put("/api/editor/agents/mira_two", json=copy).status_code == 422
        built_in = {**copy, "slug": "mira", "skills": {}}
        assert client.put("/api/editor/agents/mira", json=built_in).status_code == 422
        assert client.delete("/api/editor/agents/mira_two").json() == {"deleted": True}
    get_settings.cache_clear()


def test_agents_share_houses_when_a_map_has_too_few():
    found = get_library_manager().houses({"a": 1, "b": 2, "c": 5, "d": 0, "e": 9}, 2)
    assert found["a"] == 1 and found["b"] == 2
    assert sorted(found.values()).count(1) + sorted(found.values()).count(2) == 5
    assert max(list(found.values()).count(h) for h in (1, 2)) <= 3


def test_a_new_simulation_keeps_its_own_map_and_takes_library_agents(settings, fake, monkeypatch):
    monkeypatch.setattr("app.main.get_settings", lambda: settings)
    with _client(settings) as client:
        client.post("/api/ai/nvidia/keys", json={"key": "nvapi-test-key-0001"})  # the AI gate
        client.post("/api/editor/maps/mancia/copy", json={"name": "Small"})
        client.post("/api/editor/agents/jonas/copy", json={"name": "Jonas Two"})
        assert client.post("/api/sims", json={
            "name": "Copy Isle", "map": "small", "seed": 3, "villagers": ["mira", "jonas_two"],
        }).is_success  # fmt: skip
        made = _wait(client)
        assert made["state"] == "done", made
        world = client.get("/api/world").json()
        assert {a["slug"] for a in world["agents"]} == {"mira", "jonas_two"}
        assert world["map"]["key"].startswith("small@")
        own = json.loads((settings.SIMS_DIR / made["id"] / "map.json").read_text("utf-8"))
        edited = client.get("/api/editor/maps/small").json()
        edited["label"] = "Small, edited"
        assert client.put("/api/editor/maps/small", json=edited).is_success
        assert get_map_manager().current_map() == own["key"]  # the open world kept its copy
        client.post("/api/sims/close")
    get_settings.cache_clear()


def test_a_new_map_starts_blank_and_stays_a_draft_until_complete(settings, monkeypatch):
    monkeypatch.setattr("app.main.get_settings", lambda: settings)
    with _client(settings) as client:
        made = client.post("/api/editor/maps", json={"name": "Fresh", "width": 40, "height": 30})
        draft = made.json()
        assert set("".join(draft["rows"])) == {"~"} and draft["places"] == {}
        listed = {m["key"]: m for m in client.get("/api/editor/maps").json()}
        assert listed["fresh"]["playable"] is False
        assert "fresh" not in {m["key"] for m in client.get("/api/sims/setup").json()["maps"]}
        found = client.post("/api/editor/maps/check", json=draft).json()
        assert {p.get("need") for p in found} >= {"square", "port", "home"}
        kinds = client.get("/api/editor/places").json()
        assert len(kinds) == 21 and {"key", "name", "w", "h"} <= set(kinds[0])  # doc 35: +3
    get_settings.cache_clear()
