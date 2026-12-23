"""The island's name follows its government (the user's choice of 2026-12-23), unless the governor
gave it one of their own."""

from __future__ import annotations

from app.foundation.database_service.repositories import town
from app.world.governance_service import get_governance_manager
from app.world.governance_service.functions import nation


def _name() -> str:
    return get_governance_manager().nation()["name"]


def test_the_name_is_the_republic_the_greater_state_or_the_peoples_union(world):
    assert _name() == "Lemonos Republic"
    nation.set_value("regime", "dictatorship")
    assert _name() == "Greater Lemonos State"
    assert "Greater Lemonos State is an island state under one ruler" in nation.laws_lines()[0]
    nation.set_value("regime", "emergency rule")
    town.add_law(None, "state_jobs", "Every job is a state job.", {}, 1)
    assert _name() == "People's Union of Lemonos"
    nation.set_value("regime", "democracy")
    assert _name() == "People's Union of Lemonos"  # still communist: its laws say so


def test_a_name_the_governor_chose_stays_whatever_the_government(world):
    nation.set_value("name", "Kingdom of Lemonos")
    nation.set_value("regime", "dictatorship")
    assert _name() == "Kingdom of Lemonos"
