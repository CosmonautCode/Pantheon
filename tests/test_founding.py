"""Plan 21: the government a world starts with, chosen on the New simulation screen."""

from __future__ import annotations

from app.foundation.common_service import agents
from app.foundation.database_service.repositories import events, town, world_state
from app.foundation.sim_settings_service import get_sim_settings_manager
from app.mind.social_service.functions import layers
from app.world.governance_service import get_governance_manager
from app.world.governance_service.functions import council, nation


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


def _founding_notice() -> str:
    found = [e for e in events.latest(50, kind="clerk_notice") if "The Clerk announces: the" in
             e["text"] and e["data"].get("reach") == "village"]  # fmt: skip
    return found[-1]["text"] if found else ""


async def test_everyone_is_told_the_government_and_who_leads_at_the_first_hour(world):
    _fresh_world()
    get_sim_settings_manager().set_values(
        {
            "STARTING_OFFICES": {"mayor": "moba", "treasurer": "waffles", "constable": "rex"},
            "STARTING_REGIME": "dictatorship",
        }
    )
    get_governance_manager().found(0)
    text = _founding_notice()
    assert "a dictatorship" in text and "Moba is the governor and is in charge" in text
    assert "Waffles" in text and "Rex" in text and "rules by decree" in text


async def test_with_no_governor_the_founding_notice_says_an_election_opens(world):
    _fresh_world()
    get_sim_settings_manager().set_values({"STARTING_OFFICES": {"mayor": ""}})
    get_governance_manager().found(0)
    assert "There is no governor yet" in _founding_notice()


async def test_a_governor_who_is_not_the_usual_one_is_told_to_rule_in_their_own_prompt(world):
    _fresh_world()
    get_sim_settings_manager().set_values({"STARTING_OFFICES": {"mayor": "moba"}})
    get_governance_manager().found(0)
    lines = get_governance_manager().governor_briefing("moba")
    assert lines[0].startswith("YOU ARE THE GOVERNOR") and "a democracy" in lines[0]
    assert get_governance_manager().governor_briefing("finch") == []
    with agents.use("moba"):
        soul = layers._soul(lines)
    assert "YOU ARE THE GOVERNOR" in soul and "golf" in soul.lower()


async def test_the_briefing_names_communism_when_every_job_is_a_state_job(world):
    _fresh_world()
    get_sim_settings_manager().set_values(
        {
            "STARTING_OFFICES": {"mayor": "moba"},
            "STARTING_REGIME": "emergency rule",
            "STARTING_LAWS": [{"kind": "state_jobs"}],
        }
    )
    get_governance_manager().found(0)
    assert "a communist state" in get_governance_manager().governor_briefing("moba")[0]


def test_the_laws_line_names_the_governor_not_their_slug(world):
    town.set_office("mayor", "moba", 0)
    nation.set_value("leader", "moba")
    assert "the governor: Moba." in nation.laws_lines()[0]
