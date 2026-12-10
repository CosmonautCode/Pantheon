"""Plan 21: the government a world starts with, chosen on the New simulation screen."""

from __future__ import annotations

from app.foundation.database_service.repositories import town, world_state
from app.foundation.sim_settings_service import get_sim_settings_manager
from app.world.governance_service import get_governance_manager
from app.world.governance_service.functions import council


def _fresh_world() -> None:
    world_state.set_value("offices_seeded", "")
    for office in town.offices():
        town.set_office(office, None, 0)


async def test_a_chosen_governor_council_treasurer_and_laws_are_in_place_on_day_one(world):
    _fresh_world()
    get_sim_settings_manager().set_values(
        {
            "STARTING_OFFICES": {"mayor": "cyrus", "treasurer": "hugo"},
            "STARTING_COUNCIL": ["odette", "rex", "nell"],
            "STARTING_LAWS": ["No fishing at night.", "  ", "Bread is shared on Sundays."],
        }
    )
    await get_governance_manager().on_round(1)
    assert town.holder("mayor") == "cyrus" and town.holder("treasurer") == "hugo"
    assert council.members() == ["odette", "rex"]  # at most two
    assert [law["text"] for law in town.active_laws()] == [
        "No fishing at night.",
        "Bread is shared on Sundays.",
    ]


async def test_left_empty_the_village_starts_as_before_and_seeding_happens_once(world):
    _fresh_world()
    get_sim_settings_manager().set_values(
        {"STARTING_OFFICES": {"mayor": "", "treasurer": "waffles"}}
    )
    await get_governance_manager().on_round(1)
    assert town.holder("mayor") is None and town.holder("treasurer") == "waffles"
    assert council.members() == [] and town.active_laws() == []
    get_sim_settings_manager().set_values({"STARTING_LAWS": ["Too late."]})
    await get_governance_manager().on_round(2)
    assert town.active_laws() == []  # day one only
