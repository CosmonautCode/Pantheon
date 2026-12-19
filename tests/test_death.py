"""Doc 24: health 0 is death, and death is final. The body lies where the villager fell until
someone carries it to the Graveyard and buries it; neither costs energy."""

from __future__ import annotations

import shutil
import sqlite3
from contextlib import closing

import pytest

from app.foundation.database_service.functions import migrations
from app.foundation.database_service.repositories import bodies, events
from app.sim.narrator_service import get_narrator_manager
from app.sim.turn_service import get_turn_manager
from app.world.governance_service.functions import votes
from app.world.needs_service import get_needs_manager
from app.world.needs_service.functions import decay
from app.world.work_service import get_work_manager
from tests.fakes import call

END = [call("end_turn", mood="sad", intention="carry on")]


def _dead(slug: str, place: str) -> None:
    bodies.update(slug, place=place, health=0)
    get_needs_manager().die(bodies.get(slug), 3, "a test")


async def _turn(world, slug: str, *calls) -> None:
    world.script[slug] = [list(calls), END]
    await get_turn_manager().run_turn(slug, "regular", 4)


def test_a_villager_at_zero_health_dies_where_they_stand_and_the_village_hears(world):
    bodies.update("mira", fullness=0, health=4, place="market")
    get_needs_manager().tick_all(2)
    mira = bodies.get("mira")
    assert mira.is_dead and not mira.is_buried and mira.place == "market"
    died = events.latest(5, "died")[-1]
    assert died["actor"] == "mira" and died["data"]["reach"] == "village"
    assert "has died" in died["text"]


def test_48_hours_without_energy_ends_in_death_not_fading(world):
    bodies.update("rex", energy=0, zero_energy_since=0, needs_round=48, status="unconscious")
    get_needs_manager().tick_all(49)
    assert bodies.get("rex").is_dead
    assert events.latest(5, "died") and not events.latest(5, "faded")


async def test_a_fatal_punch_kills_at_once(world):
    bodies.update("tilly", place="square", health=80)
    bodies.update("rex", place="square", health=10)
    await _turn(world, "tilly", call("punch", villager="Rex"))
    assert bodies.get("rex").is_dead and bodies.get("rex").place == "square"


async def test_nothing_revives_the_dead_not_the_clinic_a_spell_or_the_overseer(world):
    _dead("rex", "clinic")
    bodies.update("mira", place="clinic")
    await _turn(world, "mira", call("treat_agent", villager="Rex"))
    assert bodies.get("rex").is_dead and bodies.get("rex").health == 0
    narrator = get_narrator_manager()
    with pytest.raises(ValueError, match="living"):
        narrator.god("influence", agent="Rex", stat="health", amount=50, message="")
    narrator.appear("clinic", None)
    with pytest.raises(ValueError, match="dead"):
        narrator.avatar("act", kind="heal", villager="Rex")
    assert "restore" not in votes.KINDS


async def test_carry_and_bury_are_offered_only_where_an_unburied_body_lies(world):
    _dead("rex", "market")
    bodies.update("tilly", place="market")
    bodies.update("silas", place="square")
    await _turn(world, "tilly", call("look_around"))
    await _turn(world, "silas", call("look_around"))
    assert {"carry_body", "bury"} <= set(world.offered("tilly"))
    assert not {"carry_body", "bury"} & set(world.offered("silas"))


async def test_a_villager_can_carry_a_body_to_the_graveyard_without_spending_energy(world):
    _dead("rex", "market")
    bodies.update("tilly", place="market", energy=60)
    await _turn(world, "tilly", call("carry_body", villager="Rex"))
    assert bodies.get("rex").place == "graveyard" and bodies.get("tilly").place == "graveyard"
    assert bodies.get("tilly").energy == 60
    assert events.latest(5, "carried_body")[-1]["target"] == "rex"


async def test_a_body_at_the_graveyard_can_be_buried_without_energy_and_gets_a_headstone(world):
    _dead("rex", "graveyard")
    bodies.update("agnes", place="graveyard", energy=50)
    await _turn(world, "agnes", call("bury", villager="Rex"))
    rex = bodies.get("rex")
    assert rex.is_buried and bodies.get("agnes").energy == 50
    buried = events.latest(5, "buried")[-1]
    assert buried["data"]["reach"] == "village" and "headstone" in buried["text"]
    assert events.latest(5, "worked")[-1]["data"]["burial"] == "rex"  # the keeper's shift
    bodies.update("tilly", place="graveyard")
    await _turn(world, "tilly", call("visit_grave", villager="Rex"))
    assert events.latest(5, "mourned")[-1]["target"] == "rex"


def test_an_unburied_body_saddens_those_at_the_same_place_each_hour(world):
    bodies.update("tilly", place="market", mood=50, place_since=None)
    bodies.update("silas", place="square", mood=50, place_since=None)
    calm_market = decay.hour_deltas(bodies.get("tilly"), 12)["mood"]
    _dead("rex", "market")
    assert decay.hour_deltas(bodies.get("tilly"), 12)["mood"] == calm_market - 2
    assert decay.hour_deltas(bodies.get("silas"), 12)["mood"] == calm_market


def test_the_keeper_is_reminded_of_each_body_that_waits(world):
    _dead("rex", "market")
    lines = [line for line in get_work_manager().todo("agnes") if "waits to be buried" in line]
    assert lines == ["Rex's body waits to be buried (at market)."]
    assert not [line for line in get_work_manager().todo("tilly") if "buried" in line]


def test_the_status_is_dead_and_old_faded_villagers_migrate_to_dead_and_buried(tmp_path):
    old = tmp_path / "old"
    old.mkdir()
    for sql in sorted(migrations.WORLD_DIR.glob("*.sql")):
        if sql.name < "0012":
            shutil.copy(sql, old / sql.name)
    db = tmp_path / "world.db"
    migrations.apply(db, old)
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute("INSERT INTO bodies (slug, name, role, home, place, status) "
                     "VALUES ('jonas', 'Jonas', 'busker', 9, 'park', 'faded')")  # fmt: skip
    assert migrations.apply(db, migrations.WORLD_DIR)[0] == "0012"
    with closing(sqlite3.connect(db)) as conn:
        row = conn.execute(
            "SELECT status, buried_round FROM bodies WHERE slug = 'jonas'"
        ).fetchone()
    assert row == ("dead", 0)
