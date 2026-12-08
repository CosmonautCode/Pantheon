from __future__ import annotations

from app.foundation.database_service.repositories import metric_flows, world_state
from app.insight.analytics_service.functions import history
from app.world.economy_service.functions import ledger


def test_metric_flows_accumulate_by_round(world):
    metric_flows.add(2, food_produced=2, money_spent=5)
    metric_flows.add(2, food_consumed=1, money_earned=3)
    metric_flows.add(3, food_produced=4)

    assert metric_flows.for_round(2) == {
        "food_produced": 2,
        "food_consumed": 1,
        "money_spent": 5,
        "money_earned": 3,
    }
    assert metric_flows.for_round(3)["food_produced"] == 4
    assert metric_flows.for_round(4) == {
        "food_produced": 0,
        "food_consumed": 0,
        "money_spent": 0,
        "money_earned": 0,
    }


def test_history_snapshot_includes_previous_round_food_and_cash_flows(world):
    world_state.set_value("round", 5)
    metric_flows.add(5, food_produced=3, food_consumed=2)
    ledger.spend("mira", 2, "A metric test")
    ledger.earn("jonas", 4)
    ledger.treasury_add(-1)

    snapshot = history.snapshot(6)

    assert snapshot["food_produced"] == 3
    assert snapshot["food_consumed"] == 2
    assert snapshot["money_spent"] == 3
    assert snapshot["money_earned"] == 4
