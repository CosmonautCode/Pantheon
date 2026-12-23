"""Plan 39, feature 17: the world is kept each night, and a branch starts a new simulation from one
of them without touching the one it came from."""

from __future__ import annotations

import hashlib
import shutil
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.fleet.runtime_service import get_runtime_manager
from app.fleet.runtime_service.functions import nights, simulations, snapshots
from app.foundation.common_service import agents, village_time
from app.foundation.database_service.repositories import bodies, events, turns, world_state
from app.main import create_app
from app.sim.turn_service import get_turn_manager

NIGHT = village_time.round_at(2, 4)
LONG = "What I saw that day. " * 100


@pytest.fixture
def sim(settings, fake) -> str:
    """A small simulation, open and paused."""
    sim_id, own, world_map = simulations.create(
        settings, "A rather long name for a world", "lemnos", 3, {}, ["mira", "jonas", "rex"]
    )
    get_runtime_manager().open(own)
    simulations.set_open(sim_id, own)
    with agents.use("mira"):
        for n in range(12):
            turn = turns.start(n, "regular")
            turns.finish(turn, status="done", instructions=f"{n}: {LONG}", layers="[]",
                         history_json="[]", output_text=f"said {n}")  # fmt: skip
    yield sim_id
    simulations.set_open(None, None)


async def _kept(round_no: int = NIGHT) -> None:
    world_state.set_value("round", round_no)
    await nights.keep(round_no)


def _texts(settings, sim_id: str, slug: str = "mira") -> list[str | None]:
    path = simulations.folder_settings(settings, sim_id).DATA_DIR / "agents" / slug / "agent.db"
    with closing(sqlite3.connect(str(path))) as conn:
        rows = conn.execute("SELECT instructions FROM turns ORDER BY id").fetchall()
    return [turns._unpack(r[0]) for r in rows]


def _prints(folder: Path) -> dict[str, str]:
    return {str(p.relative_to(folder)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in folder.rglob("*") if p.is_file() and not p.name.endswith(("-shm", "-wal"))
            and "snapshots" not in p.parts}  # fmt: skip


async def test_the_world_is_kept_once_a_night_between_two_hours(settings, sim):
    await _kept(NIGHT - 1)
    assert snapshots.list_days(settings, sim) == []
    events.append(NIGHT - 5, "married", text="Two of them married.")
    await _kept()
    found = snapshots.list_days(settings, sim)
    assert [d["time"] for d in found] == ["Day 2, 04:00"]
    assert found[0]["moments"] == ["Two of them married."]


async def test_the_hour_hook_keeps_the_night(settings, sim):
    for body in bodies.living():
        bodies.update(body.slug, status="asleep", needs_round=NIGHT - 1)
    world_state.set_value("round", NIGHT - 1)
    await get_turn_manager().run_round()
    assert len(snapshots.list_days(settings, sim)) == 1


async def test_a_snapshot_leaves_out_old_texts_and_a_branch_takes_every_word_back(settings, sim):
    await _kept()
    own = simulations.folder_settings(settings, sim)
    light = own.DATA_DIR / "snapshots" / f"{NIGHT:06d}" / "agents" / "mira" / "agent.db"
    with closing(sqlite3.connect(str(light))) as conn:
        rows = [r[0] for r in conn.execute("SELECT instructions FROM turns ORDER BY id")]
    assert rows[:4] == [None] * 4 and all(rows[4:])
    made = snapshots.branch(settings, sim, NIGHT, "Another road")
    assert _texts(settings, made["id"]) == _texts(settings, sim)
    assert len(_texts(settings, sim)) == 12


async def test_branching_leaves_the_original_the_same_file_for_file(settings, sim):
    await _kept()
    simulations.close()
    folder = simulations.folder_settings(settings, sim).DATA_DIR
    before = _prints(folder)
    made = snapshots.branch(settings, sim, NIGHT, "Another road")
    assert _prints(folder) == before
    assert made["parent"]["id"] == sim and made["parent"]["round"] == NIGHT and made["day"] == 2


async def test_a_branch_starts_at_that_night_and_goes_its_own_way(settings, sim):
    bodies.update("mira", credits=77)
    await _kept()
    bodies.update("mira", credits=5)
    made = snapshots.branch(settings, sim, NIGHT, "Another road")
    simulations.close()
    get_runtime_manager().open(simulations.folder_settings(settings, made["id"]))
    assert world_state.get_int("round", 0) == NIGHT and bodies.get("mira").credits == 77
    with agents.use("mira"):
        assert len(turns.recent(50)) == 12


async def test_a_branch_outlives_the_world_it_came_from(settings, sim):
    await _kept()
    simulations.close()
    shutil.rmtree(simulations.folder_settings(settings, sim).DATA_DIR / "agents")
    made = snapshots.branch(settings, sim, NIGHT, "Another road")
    assert _texts(settings, made["id"])[0] is None  # the words are gone, the world is not


async def test_after_a_week_one_night_a_week_stays_and_what_is_pinned(settings, sim):
    for day in range(2, 20):
        await _kept(village_time.round_at(day, 4))
        if day == 5:
            snapshots.pin(settings, sim, village_time.round_at(5, 4), True)
    days = [d["day"] for d in snapshots.list_days(settings, sim)]
    assert days == [2, 5, 8, 13, 14, 15, 16, 17, 18, 19]


async def test_a_copy_that_breaks_off_leaves_no_half_snapshot(settings, sim, monkeypatch):
    monkeypatch.setattr(snapshots, "_lighten", lambda path: 1 / 0)
    world_state.set_value("round", NIGHT)
    with pytest.raises(ZeroDivisionError):
        await nights.keep(NIGHT)
    assert snapshots.list_days(settings, sim) == []


async def test_two_roads_can_be_set_side_by_side(settings, sim):
    await _kept()
    made = snapshots.branch(settings, sim, NIGHT, "Another road")
    events.append(NIGHT + 2, "died", text="Rex has died.")
    simulations.close()
    found = get_runtime_manager().compare(settings, sim, made["id"])
    assert found["parted"] == NIGHT and [s["id"] for s in found["sims"]] == [sim, made["id"]]
    assert [e["text"] for e in found["first"][0]] == ["Rex has died."] and found["first"][1] == []


async def test_the_menu_lists_nights_pins_and_branches(settings, sim, monkeypatch):
    await _kept()
    simulations.close()
    monkeypatch.setattr("app.main.get_settings", lambda: settings)
    with TestClient(create_app(settings=settings, owns_world=False)) as client:
        days = client.get(f"/api/sims/{sim}/days").json()["days"]
        assert [d["round"] for d in days] == [NIGHT]
        assert client.post(f"/api/sims/{sim}/days/{NIGHT}/pin", json={"pinned": True}).json()[
            "pinned"]  # fmt: skip
        made = client.post(f"/api/sims/{sim}/days/{NIGHT}/branch", json={"name": "Two"}).json()
        assert made["parent"]["id"] == sim
        assert client.get(f"/api/sims/{sim}/compare/{made['id']}").is_success
        assert client.get("/api/sims/nope/days").status_code == 404
        assert client.post(f"/api/sims/{sim}/days/9/branch", json={"name": "x"}).status_code == 404
        client.delete(f"/api/sims/{sim}")  # its id is longer than 32 characters
        left = [s["id"] for s in client.get("/api/sims").json()["simulations"]]
    assert left == [made["id"]]
