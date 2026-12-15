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
        assert report.pass_mark(played) == dict.fromkeys(report.pass_mark(played), True)


def test_no_preset_starves_a_villager_in_30_days():
    for name in ("dictatorship", "democracy", "communism"):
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
