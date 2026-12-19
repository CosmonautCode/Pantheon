"""The user's rules of 2026-12-18: Rex is the constable from day one and the only officer, the
watchman is gone, and Crash is the island engineer, who sees what is missing and run down and
may pin paid repair jobs on the board. Older saves get the constable and the new texts."""

from __future__ import annotations

from app.fleet.registry_service import get_registry_manager
from app.fleet.registry_service.functions import old_personas, store
from app.foundation.common_service import agents
from app.foundation.database_service.functions import sqlite
from app.foundation.database_service.repositories import (
    bodies,
    events,
    items,
    town,
    turns,
    world_state,
)
from app.foundation.database_service.repositories import jobs as register
from app.sim.turn_service import get_turn_manager
from app.world.economy_service import get_economy_manager
from app.world.governance_service import get_governance_manager
from app.world.governance_service.functions import engineer
from app.world.justice_service.functions import witness
from app.world.village_service import get_village_manager
from tests.fakes import call

END = [call("end_turn", mood="fine", intention="carry on")]


async def _act(world, slug: str, *parts) -> list[dict]:
    world.script[slug] = [[p] for p in parts] + [END]
    outcome = await get_turn_manager().run_turn(slug, "regular", 4)
    with agents.use(slug):
        return turns.calls_of(outcome.turn_id)


def test_crash_is_the_island_engineer_and_kodi_keeps_the_workshop(world):
    assert engineer.holder() == "crash"
    assert register.keeper_of("workshop") == "kodi"
    desk = engineer.todo("crash")
    assert desk[0].startswith("ENGINEER'S DESK: Missing:") and "post_repair_job" in desk[1]
    assert engineer.todo("kodi") == []


async def test_the_engineer_posts_a_repair_job_that_pays_whoever_mends_it(world):
    get_village_manager().change_condition("market", -40)
    before = get_economy_manager().treasury()
    calls = await _act(world, "crash", call("post_repair_job", place="Market", pay=20))
    assert not calls[0]["refused"], calls[0]["result"]
    assert get_economy_manager().treasury() == before - 20
    items.add("construction_material", "rosa")
    bodies.update("rosa", place="market", credits=5)
    calls = await _act(world, "rosa", call("repair_place"))
    assert "public job" in calls[0]["result"] and bodies.get("rosa").credits == 25


async def test_the_engineer_cannot_post_for_a_sound_building_or_overpay(world):
    get_village_manager().change_condition("library", 100)
    get_village_manager().change_condition("market", -40)
    too_much = engineer.MAX_PAY + 1
    calls = await _act(world, "crash", call("post_repair_job", place="Library", pay=10),
                       call("post_repair_job", place="Market", pay=too_much))  # fmt: skip
    assert [c["refused"] for c in calls[:2]] == [1, 1]


async def test_only_the_engineer_is_offered_the_engineers_tools(world):
    await _act(world, "crash")
    await _act(world, "kodi")
    assert {"survey_island", "post_repair_job"} <= set(world.offered("crash"))
    assert "survey_island" not in world.offered("kodi")


def test_rex_is_the_constable_and_the_only_officer(world):
    assert town.holder("constable") == "rex"
    assert witness.officers() == {"rex"}
    town.set_office("constable", None, 0)
    assert witness.officers() == set()  # there is no watchman any more


async def test_an_older_save_without_a_constable_seats_rex_once(world):
    town.set_office("constable", None, 0)
    world_state.set_value("late_office:constable", "")  # a save from before the rule
    await get_governance_manager().on_round(5)
    assert town.holder("constable") == "rex"
    assert any("Rex Calder is the constable" in e["text"]
               for e in events.latest(10, kind="office_filled"))  # fmt: skip
    town.set_office("constable", None, 6)
    await get_governance_manager().on_round(7)
    assert town.holder("constable") is None  # once per world


def test_an_older_registry_names_rex_constable_and_crash_engineer(world):
    path = store.path()
    with sqlite.write(path) as conn:
        for slug in ("rex", "vince", "crash"):
            conn.execute("UPDATE agents SET persona = ? WHERE slug = ?",
                         (old_personas.OLD[slug], slug))  # fmt: skip
        for slug, role in old_personas.OLD_ROLES.items():
            conn.execute("UPDATE agents SET role = ? WHERE slug = ?", (role, slug))
    store.configure(path)
    found = {p.slug: p for p in get_registry_manager().agents()}
    assert found["rex"].role == "the constable" and "constable" in found["rex"].persona
    assert (
        found["crash"].role == "the island engineer" and "survey_island" in found["crash"].persona
    )
    assert "watchman" not in found["vince"].persona
