"""Money is euros, written €12. Villagers may write €12, 12€ or 12 euros; an old £12 from
before the change is still understood."""

from __future__ import annotations

import pytest

from app.foundation.database_service.repositories import bodies, world_state
from app.sim.a2a_service.functions import goods, grounding
from app.sim.turn_service.functions import facts


@pytest.mark.parametrize("text", ["2 apples, €3", "2 apples, 3€", "2 apples, 3 euros",
                                  "2 apples and £3"])  # fmt: skip
def test_an_offer_reads_euros_written_any_usual_way(world, text):
    assert goods.parse(text) == {"apple": 2, "credits": 3}


def test_an_offer_is_described_in_euros(world):
    assert goods.describe({"credits": 3}) == "€3"


def test_a_wrong_treasury_figure_in_euros_is_corrected(world):
    world_state.set_value("treasury", 100)
    assert "€100" in grounding.check("The Treasury holds €1,240.")
    assert grounding.check("The Treasury holds 100 euros.") == ""


def test_a_villager_reads_their_money_in_euros(world):
    bodies.update("hugo", credits=17)
    text = facts.facts(bodies.get("hugo"))
    assert "You carry €17" in text and "£" not in text
