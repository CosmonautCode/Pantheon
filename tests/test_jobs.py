"""Plan 37: flexible jobs. Everyone starts at their profile's workplace; a keeper who is gone
leaves a vacancy; the place's shelf passes to the next keeper; the vacancy is filled by taking
it over, by the governor, by the Clerk, or by the Overseer."""

from __future__ import annotations

import pytest

from app.fleet.library_service import AgentData, get_library_manager
from app.foundation.common_service import agents
from app.foundation.database_service.repositories import bodies, events, items, town, turns
from app.foundation.database_service.repositories import jobs as register
from app.sim.narrator_service import get_narrator_manager
from app.sim.turn_service import get_turn_manager
from app.world.governance_service.functions import regime
from app.world.village_service import get_village_manager
from app.world.work_service import get_work_manager
from app.world.work_service.functions import job_tools, jobs
from tests.fakes import call

END = [call("end_turn", mood="fine", intention="carry on")]
TEN = 4  # 10:00 on day one


async def _act(world, slug: str, *parts, round_no: int = TEN) -> list[dict]:
    world.script[slug] = [[p] for p in parts] + [END]
    outcome = await get_turn_manager().run_turn(slug, "regular", round_no)
    with agents.use(slug):
        return turns.calls_of(outcome.turn_id)


def _kill(slug: str) -> None:
    bodies.update(slug, status="dead", health=0)


def test_everyone_starts_at_their_workplace_and_cyrus_has_none(world):
    assert register.keeper_of("cafe") == "tilly"
    finch = register.job_of("finch")
    assert finch["post"] == register.STAFF and finch["place"] == "cafe" and finch["wage"] > 0
    assert register.job_of("cyrus") is None
    moba = register.job_of("moba")
    assert moba["place"] == "park" and moba["salary"] == 14 and moba["title"]
    assert register.keeper_of("farm") == "jonas" and register.keeper_of("bank") == "hugo"
    with agents.use("cyrus"):
        assert job_tools.todo("cyrus") == []  # meant to be jobless: not nagged


def test_a_dead_keepers_place_falls_vacant_and_the_village_hears_it(world):
    _kill("tilly")
    jobs.sweep(TEN)  # the work facade runs it each hour
    assert register.keeper_of("cafe") is None and "cafe" in jobs.vacancies()
    notice = events.latest(5, kind="job_vacant")[-1]
    assert "Tilly" in notice["text"] and "dead" in notice["text"]


async def test_taking_over_a_vacant_kitchen_hands_over_its_shelf(world):
    items.add("stew", "tilly", held_in="shop")
    _kill("tilly")
    jobs.sweep(TEN)
    bodies.update("cyrus", place="cafe")
    calls = await _act(world, "cyrus", call("take_over"))
    assert not calls[0]["refused"], calls[0]["result"]
    assert register.keeper_of("cafe") == "cyrus"
    assert items.count("cyrus", "stew", "shop") == 1
    assert get_work_manager().keeper_of("cafe") == "cyrus"


async def test_a_public_post_cannot_be_taken_over(world):
    _kill("mira")
    jobs.sweep(TEN)
    bodies.update("cyrus", place="clinic")
    calls = await _act(world, "cyrus", call("take_over"))
    assert calls[0]["refused"] and "public post" in calls[0]["result"]


async def test_the_governor_fills_public_posts_and_any_post_in_a_dictatorship(world):
    town.set_office("mayor", "cyrus", 0)
    _kill("mira")
    _kill("tilly")
    jobs.sweep(TEN)
    calls = await _act(world, "cyrus", call("assign_job", villager="Rosa", workplace="the clinic"),
                       call("assign_job", villager="Finch", workplace="the kettle"))  # fmt: skip
    assert not calls[0]["refused"] and register.keeper_of("clinic") == "rosa"
    assert calls[1]["refused"] and register.keeper_of("cafe") is None
    regime.set_regime("dictatorship")
    calls = await _act(world, "cyrus", call("assign_job", villager="Finch", workplace="the kettle"))
    assert not calls[0]["refused"], calls[0]["result"]
    assert register.keeper_of("cafe") == "finch"


async def test_with_no_governor_the_clerk_gives_a_public_post_after_a_day(world):
    _kill("odette")
    jobs.sweep(TEN)
    bodies.update("cyrus", place="town_hall")
    calls = await _act(world, "cyrus", call("apply_for_job", workplace="the library"))
    assert calls[0]["refused"] and "less than a day" in calls[0]["result"]
    calls = await _act(world, "cyrus", call("apply_for_job", workplace="the library"),
                       round_no=TEN + job_tools.APPLY_AFTER)  # fmt: skip
    assert not calls[0]["refused"] and register.keeper_of("library") == "cyrus"


def test_a_revived_villager_gets_the_old_job_back_while_it_is_vacant(world):
    _kill("jonas")
    jobs.sweep(TEN)
    bodies.update("jonas", status="awake", health=50)
    jobs.sweep(TEN + 1)
    assert register.keeper_of("farm") == "jonas"


def test_staff_are_paid_their_wage_by_the_keeper(world):
    finch, tilly = bodies.get("finch").credits, bodies.get("tilly").credits
    paid = []
    get_work_manager().payday(14, lambda a, b, n: paid.append((a, b, n)), lambda *_: 1.0)
    wage = register.job_of("finch")["wage"]
    assert ("tilly", "finch", wage) in paid
    assert (finch, tilly) == (bodies.get("finch").credits, bodies.get("tilly").credits)


async def test_staff_work_for_the_keeper_and_resigning_leaves_no_vacancy(world):
    bodies.update("finch", place="cafe", energy=80)
    resign = call("resign_job", reason="I want to work outdoors")
    calls = await _act(world, "finch", call("work"), resign)
    assert not calls[0]["refused"], calls[0]["result"]
    assert not calls[1]["refused"] and register.job_of("finch") is None
    assert register.keeper_of("cafe") == "tilly"


def test_the_overseer_gives_and_takes_jobs(world):
    narrator = get_narrator_manager()
    narrator.god("set_job", agent="cyrus", place="cafe", message="")
    assert register.job_of("cyrus")["post"] == register.STAFF  # Tilly keeps it
    narrator.god("set_job", agent="tilly", place="none", message="")
    assert register.job_of("tilly") is None and "cafe" in jobs.vacancies()
    narrator.god("set_job", agent="cyrus", place="cafe", message="")
    assert register.keeper_of("cafe") == "cyrus"  # staff step up to keeper
    with pytest.raises(ValueError):
        narrator.god("set_job", agent="cyrus", place="moon", message="")


def test_a_newcomer_takes_the_workplace_in_its_profile_when_it_is_vacant(world):
    _kill("rosa")
    jobs.sweep(TEN)
    nia = agents.AgentProfile(slug="nia", name="Nia", role="a fisher", workplace="port")
    agents.register([*agents.profiles(), nia])
    get_village_manager().populate([nia])
    jobs.sweep(TEN + 1)
    assert register.keeper_of("port") == "nia"


def test_the_editor_keeps_an_agents_workplace_and_refuses_an_unknown_one(world, tmp_path):
    library = get_library_manager()
    base = {"slug": "nia", "name": "Nia", "persona": "You are Nia, a quiet fisher of the bay.",
            "workplace": "port"}  # fmt: skip
    assert library.save_agent(tmp_path, AgentData(**base)).workplace == "port"
    with pytest.raises(ValueError):
        library.save_agent(tmp_path, AgentData(**{**base, "workplace": "moon"}))
    assert "olive_grove" in library.workplaces()


def test_under_state_jobs_nobody_takes_over_and_staff_are_paid_by_the_treasury(world):
    town.add_law(None, "state_jobs", "Every job is a state job.", {}, 0)
    paid = []
    get_work_manager().payday(14, lambda a, b, n: paid.append((a, b, n)), lambda *_: 1.0)
    assert not [p for p in paid if p[1] == "finch"]
