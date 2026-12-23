"""Plan 39, feature 20: one file for a villager, a map, a scenario or a whole simulation. A file
from someone else is shown before it is added, can hold only data, and never a key."""

from __future__ import annotations

import json
import sqlite3
import zipfile
from contextlib import closing

import pytest
from fastapi.testclient import TestClient

from app.fleet.library_service import get_library_manager
from app.fleet.runtime_service import get_runtime_manager
from app.fleet.runtime_service.functions import simulations
from app.fleet.share_service import get_share_manager
from app.fleet.share_service.errors import ShareError
from app.fleet.share_service.functions import envelope, saves
from app.foundation.app_settings_service import get_app_settings_manager
from app.main import create_app


@pytest.fixture
def client(settings, fake):
    get_app_settings_manager().open(settings.APP_PATH)
    with TestClient(create_app(settings, owns_world=False)) as found:
        yield found


def test_a_villager_travels_as_a_file_and_comes_back_under_a_free_name(client, settings):
    text = client.get("/api/share/agent/mira").text
    shown = client.post("/api/share/look", json={"text": text}).json()
    assert shown["kind"] == "agent" and shown["name"] == "Mira Vance"
    added = client.post("/api/share/add", json={"text": text}).json()
    assert added["key"] != "mira"  # the built-in Mira stays as she is
    mine = get_library_manager().agent(settings.LIBRARY_DIR, added["key"])
    assert mine.name == "Mira Vance" and not mine.builtin


def test_maps_and_scenarios_travel_too(client, settings):
    for kind, key in (("map", "lemnos"), ("scenario", "last-light")):
        text = client.get(f"/api/share/{kind}/{key}").text
        added = client.post("/api/share/add", json={"text": text}).json()
        assert added["kind"] == kind and added["key"] != key


@pytest.mark.parametrize("text", [
    "not json at all", json.dumps({"pantheon": 1, "kind": "virus", "data": {}}),
    json.dumps({"pantheon": 99, "kind": "agent", "data": {}}),
    json.dumps({"pantheon": 1, "kind": "agent", "data": {"slug": "x"}}),
])  # fmt: skip
def test_a_file_that_is_not_a_pantheon_share_is_refused(client, text):
    assert client.post("/api/share/look", json={"text": text}).status_code == 422


def test_a_file_with_something_like_a_key_in_it_is_refused(client):
    raw = json.loads(client.get("/api/share/agent/mira").text)
    raw["data"]["persona"] += " My key is nvapi-ABCDEFG1234567890."
    answer = client.post("/api/share/add", json={"text": json.dumps(raw)})
    assert answer.status_code == 422 and "key" in answer.json()["detail"]


def test_a_simulation_goes_out_as_one_file_and_comes_back_as_a_new_one(client, settings, tmp_path):
    sim_id, own, _map = simulations.create(settings, "Island One", "lemnos", 4, {},
                                           ["mira", "jonas"])  # fmt: skip
    get_runtime_manager().open(own)
    (own.DATA_DIR / "snapshots").mkdir()
    (own.DATA_DIR / "snapshots" / "old.db").write_text("kept at home")
    file = client.get(f"/api/share/sims/{sim_id}/file")
    assert file.status_code == 200
    (tmp_path / "x.pantheon").write_bytes(file.content)
    with zipfile.ZipFile(tmp_path / "x.pantheon") as box:
        names = box.namelist()
    assert "world.db" in names and "agents/mira/agent.db" in names
    assert not any("snapshots" in n or n.endswith(".backup") for n in names)
    waiting = client.post("/api/share/sims/upload", content=file.content).json()
    assert waiting["name"] == "Island One" and waiting["villagers"] == ["jonas", "mira"]
    ask = {"token": waiting["token"], "name": "Theirs"}
    meta = client.post("/api/share/sims/add", json=ask).json()
    assert meta["name"] == "Theirs" and meta["id"] != sim_id
    with closing(sqlite3.connect(settings.SIMS_DIR / meta["id"] / "world.db")) as conn:
        assert conn.execute("PRAGMA quick_check").fetchone()[0] == "ok"
    simulations.set_open(None, None)


def test_a_file_that_would_put_something_outside_its_folder_is_refused(tmp_path, settings):
    bad = tmp_path / "bad.pantheon"
    with zipfile.ZipFile(bad, "w") as box:
        box.writestr("pantheon.json", json.dumps({"pantheon": "save"}))
        box.writestr("world.db", b"")
        box.writestr("../../evil.py", "print('hi')")
    with pytest.raises(ShareError):
        saves.inspect(bad)
    with pytest.raises(ShareError):
        get_share_manager().add_simulation(settings, bad, "x")
    assert not (tmp_path.parent.parent / "evil.py").exists()


def test_the_share_format_names_its_kind_and_version():
    with pytest.raises(ShareError):
        envelope.read(json.dumps({"kind": "agent", "data": {}}))
