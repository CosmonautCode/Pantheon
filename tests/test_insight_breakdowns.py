"""The data behind the extra Insights charts: hourly snapshot fields and the breakdowns."""

from __future__ import annotations

from app.foundation.database_service.repositories import events, town
from app.insight.analytics_service.functions import breakdowns, history
from app.world.economy_service import get_economy_manager


def test_the_snapshot_keeps_treasury_flows_shifts_and_the_trust_range(world):
    economy = get_economy_manager()
    before = history.snapshot(2)["treasury_flow"]
    economy.treasury_add(7)
    economy.treasury_add(-3)
    events.append(4, "worked", actor="jonas", place="farm", text="Jonas worked.")
    events.append(4, "worked", actor="rosa", place="port", text="Rosa worked.")
    events.append(4, "worked", actor="mira", place="farm", text="Mira worked.")

    snap = history.snapshot(5)

    assert snap["treasury_flow"]["in"] - before["in"] == 7
    assert snap["treasury_flow"]["out"] - before["out"] == 3
    assert snap["shifts"] == {"farm": 2, "port": 1}
    assert snap["trust_min"] <= snap["avg_trust"] <= snap["trust_max"]
    assert isinstance(snap["promises"], dict) and isinstance(snap["complaints"], dict)


def test_breakdowns_name_the_talkers_the_offenders_and_each_votes_turnout(world):
    for kind, actor, target in (
        ("said", "mira", "jonas"),
        ("asked", "jonas", "mira"),
        ("said", "rosa", "mira"),
        ("punched", "rex", "rosa"),
        ("stole", "rex", "mira"),
        ("insulted", "nell", "rex"),
    ):
        events.append(3, kind, actor=actor, target=target, text=kind)
    pid = town.add_proposal("mira", "law", "No shoving", {}, 3, 15)
    town.cast_vote(pid, "mira", "yes")
    town.cast_vote(pid, "jonas", "no")

    found = breakdowns.breakdowns()

    assert found["talk_pairs"][0] == {"label": "Jonas & Mira", "value": 2}
    assert found["offenders"][0] == {"label": "Rex", "value": 2}
    vote = found["votes"][-1]
    assert vote["label"] == f"#{pid} law" and vote["yes"] == 50 and 0 < vote["turnout"] < 100
