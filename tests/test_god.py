"""The Overseer's god tools and the metrics history behind the charts."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app import defaults
from app.config import get_settings
from app.foundation.common_service import agents
from app.foundation.database_service.repositories import bodies, observations, town
from app.insight.analytics_service import get_analytics_manager
from app.main import create_app
from app.sim.narrator_service import get_narrator_manager
from app.sim.turn_service import get_turn_manager
from tests.fakes import call


def test_god_tools_move_money_nudge_people_and_tell_them(settings, fake, monkeypatch):
    monkeypatch.setattr("app.main.get_settings", lambda: settings)
    with TestClient(create_app()) as client:
        god = lambda **body: client.post("/api/overseer/god", json=body)  # noqa: E731
        assert god(action="money", amount=5, message="A gift from above.").is_success
        assert all(b.credits == 25 for b in bodies.all_bodies())
        assert god(action="money", amount=-10, agent="Silas", treasury=True).is_success
        assert bodies.get("silas").credits == 15
        assert client.get("/api/economy").json()["treasury"] == defaults.TREASURY_START + 10
        assert god(action="influence", agent="Tilly", stat="mood", amount=-30).is_success
        assert bodies.get("tilly").mood == 30
        assert god(action="thought", agent="Rex", message="Check the harbour.").is_success
        assert god(action="announce", message="Be kind.", style="notice").is_success
        assert town.notices(1)[0]["text"] == "Be kind."
        assert god(action="set_price", key="bread", factor=2.0, message="").is_success
        assert god(action="close_place", place="market", hours=4, message="").is_success
        assert god(action="gift", item="lantern", count=1, agent="Odette", message="").is_success
        assert god(action="money", amount=0, message="").status_code == 422
        assert god(action="nonsense").status_code == 422
        assert god(action="influence", stat="luck", amount=1, message="").status_code == 422
        get_turn_manager().deliver()
        with agents.use("rex"):
            assert any("Check the harbour" in o["text"] for o in observations.unseen())
        with agents.use("mira"):
            assert any("A gift from above" in o["text"] for o in observations.unseen())
        for kind in ("festival", "bounty", "fire"):
            assert client.post("/api/overseer/world_event", json={"kind": kind}).is_success
        assert "fire" in client.get("/api/overseer/world_event_kinds").json()
    get_settings.cache_clear()


async def test_prices_follow_the_overseer_and_history_records_each_hour(world):
    get_narrator_manager().god("set_price", key="fish", factor=3.0, message="")
    bodies.update("jonas", place="market", credits=10)
    world.script["jonas"] = [
        [call("buy_item", item="fish")],
        [call("end_turn", mood="ok", intention="eat")],
    ]
    await get_turn_manager().run_turn("jonas", "regular", 3)
    assert bodies.get("jonas").credits == 1  # 3 credits times 3
    await get_turn_manager().run_round()
    rows = get_analytics_manager().history()
    assert rows and rows[-1]["living"] == 18 and "avg_mood" in rows[-1]
