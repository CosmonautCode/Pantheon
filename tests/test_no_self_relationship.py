"""A villager has no relationship with themselves: no row is made, an old one is not shown, and
the trust matrix leaves the diagonal empty (the user's rule of 2026-12-18)."""

from __future__ import annotations

from app.foundation.common_service import agents
from app.foundation.database_service.functions import agent_db
from app.foundation.database_service.repositories import relationships
from app.insight.inspect_service import get_inspect_manager
from app.mind.relationship_service import get_relationship_manager
from app.sim.turn_service.functions import scheduler
from tests.fakes import call


def test_a_villager_gets_no_relationship_row_about_themselves(world):
    with agents.use("kodi"):
        relationships.ensure("kodi")
        relationships.update("kodi", last_seen_round=5)
        assert relationships.get("kodi") is None


def test_an_old_self_row_is_left_out_of_the_lists_and_the_matrix(world):
    with agents.use("kodi"), agent_db.write() as conn:
        conn.execute("INSERT INTO relationships (other) VALUES ('kodi')")
    with agents.use("kodi"):
        assert "kodi" not in {r["other"] for r in relationships.all_rows()}
    cells = get_inspect_manager().matrix()["cells"]
    assert all(slug not in row for slug, row in cells.items())


def test_describing_a_villager_to_themselves_does_not_fail(world):
    with agents.use("kodi"):
        assert "Kodi" in get_relationship_manager().describe("kodi", full=True)


async def test_a_turn_triggered_by_their_own_deed_still_runs(world):
    world.script["kodi"] = [[call("end_turn", mood="fine", intention="carry on")]]
    trigger = [{"actor": "kodi", "kind": "spoke", "text": "Kodi spoke."}]
    outcome = await scheduler.take_turn("kodi", "regular", 2, trigger)
    assert outcome.turn_id
