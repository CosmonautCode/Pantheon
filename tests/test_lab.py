"""Plan 39, feature 19: the Lab plays the same world several times, each in a process of its own,
and only speaks of a difference when the runs of the two sides do not overlap."""

from __future__ import annotations

import asyncio
import json

import pytest
from fastapi.testclient import TestClient

from app.fleet.lab_service import Arm, LabSpec, get_lab_manager
from app.fleet.lab_service.functions import estimate, queue, results, store, worker
from app.fleet.runtime_service import get_runtime_manager
from app.foundation.app_settings_service import get_app_settings_manager
from app.main import create_app

TWO = LabSpec(name="Who governs", arms=[Arm(label="Votes", government="democracy"),
              Arm(label="One ruler", government="dictatorship")],
              runs=2, days=1, villagers=["mira", "jonas", "rex"])  # fmt: skip


@pytest.fixture
def lab(settings, fake):
    app = get_app_settings_manager()
    app.open(settings.APP_PATH)
    app.add_key("nvapi-a-key-for-the-fake-model")
    return get_lab_manager()


async def _play(settings, path, hours: int, wanted=lambda: True) -> tuple[bool, dict]:
    job = store.read_job(path)

    def note(**fields: object) -> None:
        job.update(fields)
        store.write_job(path, job)

    over = await get_runtime_manager().play_unwatched(settings, job, hours=hours, note=note,
                                                      wanted=wanted)  # fmt: skip
    return over, store.read_job(path)


def test_the_runs_go_round_the_sides_and_each_round_shares_its_luck(lab, settings):
    lab_id = lab.add(settings, TWO)
    jobs = [store.read_job(p) for p in store.jobs(settings, lab_id)]
    assert [(j["run"], j["arm"], j["seed"]) for j in jobs] == [(0, 0, 7), (0, 1, 7), (1, 0, 8),
                                                               (1, 1, 8)]  # fmt: skip
    assert jobs[1]["values"]["STARTING_REGIME"] == "dictatorship"


async def test_a_world_is_played_to_its_hour_stopped_and_taken_up_again(lab, settings):
    path = store.jobs(settings, lab.add(settings, TWO))[0]
    over, job = await _play(settings, path, 2)
    assert over and job["round"] == 2
    over, later = await _play(settings, path, 4, wanted=lambda: False)
    assert not over and later["sim_id"] == job["sim_id"]
    over, later = await _play(settings, path, 4)
    assert over and later["round"] == 4 and later["sim_id"] == job["sim_id"]


async def test_a_played_world_gives_its_figures_and_stays_out_of_the_load_screen(lab, settings):
    lab_id = lab.add(settings, TWO)
    path = store.jobs(settings, lab_id)[0]
    _over, job = await _play(settings, path, 3)
    store.write_job(path, {**job, "state": "done"})
    found = results.found(settings, lab_id)
    assert found["runs"][0]["figures"]["living"] == 3
    assert next(r for r in found["rows"] if r["key"] == "living")["sides"] == [[3], []]
    listed = TestClient(create_app(settings, owns_world=False)).get("/api/sims").json()
    assert listed["simulations"] == []


@pytest.mark.parametrize(("sides", "clear", "says"), [
    ([[5, 6, 7], [9, 10, 12]], True, "B is higher than A in every run."),
    ([[5, 6, 9], [9, 10, 12]], False, "Unclear"),
    ([[5, 6], [9, 10]], False, "Too few"),
])  # fmt: skip
def test_a_difference_is_only_called_one_when_the_runs_do_not_overlap(sides, clear, says):
    found = results.verdict(["A", "B"], sides)
    assert found["clear"] is clear and says in found["text"]


def test_a_side_that_cannot_be_played_is_refused(lab, settings):
    for bad in (Arm(label="x", government="anarchy"), Arm(label="x", map="atlantis"),
                Arm(label="x", values={"NO_SUCH": 1})):  # fmt: skip
        with pytest.raises(ValueError):
            lab.add(settings, TWO.model_copy(update={"arms": [bad]}))
    with pytest.raises(ValueError, match="own name"):
        lab.add(settings, TWO.model_copy(update={"arms": [Arm(label="x"), Arm(label="x")]}))
    with pytest.raises(KeyError):
        store.folder(settings, "../simulations")


async def test_while_the_lab_plays_no_simulation_can_be_opened(lab, settings, monkeypatch):
    client = TestClient(create_app(settings, owns_world=False))
    monkeypatch.setattr(queue, "running", lambda: "some-lab")
    answer = client.post("/api/sims", json={"name": "Mine"})
    assert answer.status_code == 409 and "Lab" in answer.json()["detail"]


async def test_a_process_that_dies_is_a_failed_run_and_the_next_one_still_plays(
    lab, settings, monkeypatch
):
    lab_id, played = lab.add(settings, TWO), []

    class _Gone:
        def poll(self) -> int:
            return 1

    def spawn(_settings, path):
        played.append(path.name)
        job = store.read_job(path)
        store.write_job(path, {**job, "state": "playing" if len(played) == 1 else "done"})
        return _Gone()

    monkeypatch.setattr(queue, "_spawn", spawn)
    queue.start(settings, lab_id)
    with pytest.raises(ValueError):
        queue.start(settings, lab_id)
    await asyncio.wait_for(queue._now["task"], 5)
    states = [store.read_job(p)["state"] for p in store.jobs(settings, lab_id)]
    assert states == ["failed", "done", "done", "done"] and len(played) == 4


def test_a_run_is_wanted_only_while_the_app_gives_a_sign(tmp_path):
    job = tmp_path / "00-0.json"
    assert not worker.wanted(job)
    (tmp_path / worker.ALIVE).touch()
    assert worker.wanted(job)


async def test_the_pace_comes_from_worlds_already_played(lab, settings, monkeypatch):
    assert estimate.pace(settings) is None
    path = store.jobs(settings, lab.add(settings, TWO))[0]
    await _play(settings, path, 14)
    assert estimate.pace(settings) is not None
    assert json.loads(json.dumps(lab.experiments(settings)))["running"] is None
