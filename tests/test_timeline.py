"""Stage 4: scripted events with conditions, and the Timeline."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.config import get_settings
from app.foundation.database_service.repositories import bodies, events, scripts
from app.main import create_app
from app.sim.narrator_service import get_narrator_manager
from app.sim.narrator_service.functions import scripts as runner


def test_a_scripted_condition_applies_its_failure_effect(world):
    narrator = get_narrator_manager()
    sid = narrator.create_script(
        0, title="Fish quota", at_round=1, action="announce",
        params={"message": "Sell 2 fish by tomorrow, or everyone loses €5.", "style": "notice"},
        condition={"metric": "events", "kind": "sold", "contains": "fish", "op": ">=", "value": 2},
        check_hours=24, on_success=None,
        on_failure={"action": "money", "params": {"amount": -5, "agent": None, "message": "",
                                                   "treasury": False}},
    )  # fmt: skip
    runner.run_due(1)
    assert scripts.all_scripts()[0]["status"] == "waiting"
    events.append(5, "sold", actor="jonas", text="Jonas sold a fish at the Market.")
    runner.run_due(25)
    assert scripts.all_scripts()[0]["status"] == "failed"
    assert all(b.credits == 15 for b in bodies.all_bodies())
    assert sid == 1


def test_a_met_condition_and_a_repeating_script(world):
    get_narrator_manager().create_script(
        0, title="Sick watch", at_round=0, action="announce", params={"message": "Wash hands.",
        "style": "overseer"}, condition={"metric": "sick", "op": "<=", "value": 0},
        check_hours=2, on_success={"action": "money", "params": {"amount": 3, "agent": None,
        "message": "", "treasury": False}}, on_failure=None,
    )  # fmt: skip
    get_narrator_manager().create_script(0, title="Daily bread", at_round=0, action="gift",
                                         params={"agent": None, "item": "bread", "count": 1,
                                                 "message": ""}, repeat_hours=24)  # fmt: skip
    runner.run_due(0)
    runner.run_due(2)
    rows = {s["title"]: s for s in scripts.all_scripts()}
    assert rows["Sick watch"]["status"] == "done" and bodies.get("mira").credits == 23
    assert rows["Daily bread"]["at_round"] == 24 and rows["Daily bread"]["status"] == "scheduled"


def test_the_timeline_api_and_bad_scripts(settings, fake, monkeypatch):
    monkeypatch.setattr("app.main.get_settings", lambda: settings)
    with TestClient(create_app()) as client:
        ok = client.post("/api/overseer/scripts", json={"at_round": 5, "action": "announce",
                         "params": {"message": "Hello", "style": "notice"}})  # fmt: skip
        assert ok.is_success
        bad = client.post("/api/overseer/scripts", json={"at_round": 5, "action": "explode"})
        assert bad.status_code == 422
        timeline = client.get("/api/timeline").json()
        assert timeline["scripts"][0]["title"] == "announce"
        sid = timeline["scripts"][0]["id"]
        assert client.post(f"/api/overseer/scripts/{sid}/cancel").is_success
    get_settings.cache_clear()
