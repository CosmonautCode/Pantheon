from __future__ import annotations

from app.foundation.database_service.repositories import metric_flows, world_state
from app.insight.analytics_service.functions import history
from app.world.economy_service import get_economy_manager


def test_metric_flows_accumulate_by_round(world):
    metric_flows.add(2, food_produced=2, money_spent=5)
    metric_flows.add(2, food_consumed=1, money_earned=3)
    metric_flows.add(3, food_produced=4)

    assert metric_flows.for_round(2) == {
        "food_produced": 2,
        "food_consumed": 1,
        "money_spent": 5,
        "money_earned": 3,
        "food_brought": 0,
        "food_bought": 0,
    }
    assert metric_flows.for_round(3)["food_produced"] == 4
    assert metric_flows.for_round(4) == {
        "food_produced": 0,
        "food_consumed": 0,
        "money_spent": 0,
        "money_earned": 0,
        "food_brought": 0,
        "food_bought": 0,
    }


def test_only_money_crossing_the_islands_edge_counts_as_a_flow(world):
    world_state.set_value("round", 5)
    metric_flows.add(5, food_produced=3, food_consumed=2)
    economy = get_economy_manager()
    economy.transfer("mira", "jonas", 2, "Inside the island")  # not a flow
    economy.pay("mainland", "jonas", 4, "A gift from outside")  # money entering
    economy.import_purchase("mira", 3, 5, "An import")  # money leaving

    snapshot = history.snapshot(6)

    assert snapshot["food_produced"] == 3
    assert snapshot["food_consumed"] == 2
    assert snapshot["money_spent"] == 3
    assert snapshot["money_earned"] == 4
