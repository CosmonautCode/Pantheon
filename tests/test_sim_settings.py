"""Plan 16 step 1: a simulation's settings live in its database; defaults are the fallback."""

from __future__ import annotations

import pytest

from app import defaults
from app.foundation.sim_settings_service import get_sim_settings_manager
from app.world.economy_service import get_economy_manager
from app.world.governance_service import get_governance_manager


def test_a_setting_falls_back_to_its_factory_value(world):
    assert defaults.TREASURY_START == defaults.factory("TREASURY_START")


def test_a_simulation_s_own_value_wins_and_reset_restores_the_factory(world):
    settings = get_sim_settings_manager()
    settings.set_values({"TREASURY_START": 250, "VOTE_RULES": {"term_days": 3}})
    assert get_economy_manager().treasury() == 250  # read where it is used
    assert get_governance_manager().vote_rules()["term_days"] == 3
    assert get_governance_manager().vote_rules()["open_hours"] == 24  # the rest from factory
    settings.reset()
    assert defaults.TREASURY_START == defaults.factory("TREASURY_START")


def test_bad_settings_are_refused(world):
    with pytest.raises(ValueError):
        get_sim_settings_manager().set_values({"TREASURY_START": "lots"})
    with pytest.raises(ValueError):
        get_sim_settings_manager().set_values({"NO_SUCH_THING": 1})


def test_the_catalogue_describes_every_setting(world):
    found = get_sim_settings_manager().catalogue()
    assert {s["key"] for s in found} == set(defaults.FACTORY)
    assert all(s["label"] and s["group"] for s in found)
