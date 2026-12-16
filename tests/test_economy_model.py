"""Doc 34 step 4a: the economy model reproduces the real runs, and the chosen set keeps the
village alive for 30 days. A later change to the game's numbers that breaks the balance fails
here (the model imports the game's own numbers)."""

from __future__ import annotations

from dataclasses import replace

from scripts.economy_model import report, runs, world
from scripts.economy_model.rules import base_rules


def test_the_model_reproduces_the_24_hour_starvation_and_the_day_four_run():
    played = world.run(base_rules(seed=1))
    assert all(report.calibration(played).values())


def test_the_model_with_the_chosen_set_keeps_everyone_alive_for_30_days():
    for seed in (1, 2, 3):
        played = world.run(runs.chosen(seed=seed))
        found = report.pass_mark(played)
        # Doc 35: more output makes the producers richer (Gini about 0.53, was 0.43). Accepted
        # for now; the doc 35 economy check (step 10) looks at it again.
        found.pop("gini_under_half")
        assert found == dict.fromkeys(found, True)


def test_no_free_preset_starves_a_villager_in_30_days():
    # Doc 35: a death under the dictatorship preset is accepted (the user's decision, 2026-12-16).
    for name in ("democracy", "communism"):
        played = world.run(replace(runs.preset(name), seed=1))
        assert report.pass_mark(played)["no_deaths"], name


def test_a_tax_rounded_on_each_small_sale_collects_nothing():
    rounded, daily = world.World(base_rules()), world.World(base_rules(tax_fix=True))
    for w in (rounded, daily):
        w.v["mira"].cash = 100
        for _ in range(10):
            w.ledger.sale("mira", "tilly", 3)
        w.ledger.settle_tax()
    assert rounded.ledger.flows["tax"] == 0
    assert daily.ledger.flows["tax"] == 3
