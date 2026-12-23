"""Plan 39, feature 1: every villager wants something the game can measure. It comes from their
profile or from their own diary, moves with what they do, and ends when it comes true or cannot."""

from __future__ import annotations

import json

import pytest

from app.fleet.registry_service.functions import store
from app.fleet.registry_service.functions.ambitions import AMBITIONS
from app.foundation.common_service import agents
from app.foundation.common_service.text_budget import estimate_tokens
from app.foundation.database_service.functions import sqlite
from app.foundation.database_service.repositories import (
    ambitions,
    bodies,
    events,
    jobs,
    journal,
    observations,
    relationships,
    town,
    turns,
    world_state,
)
from app.sim.ambition_service import get_ambition_manager
from app.sim.ambition_service.functions import choose, kinds
from app.sim.narrator_service.functions import night
from app.sim.turn_service.functions import pipeline
from app.world.map_service import get_map_manager

NIGHT = 20  # 02:00 after the first day


def _life(slug: str) -> dict:
    return next(a for a in ambitions.open_(slug) if a["rank"] == 0)


async def test_every_built_in_villager_starts_with_an_ambition_that_fits_the_world(world):
    await get_ambition_manager().on_round(0)
    assert set(AMBITIONS) == {b.slug for b in bodies.living()}
    for slug, want in AMBITIONS.items():
        found = _life(slug)
        assert (found["kind"], found["status"]) == (want["kind"], "open"), slug
        assert found["progress"] < 100


async def test_what_a_villager_reads_about_it_stays_short(world):
    manager = get_ambition_manager()
    await manager.on_round(0)
    for body in bodies.living():
        text = "\n".join([manager.line(body.slug), *manager.todo(body.slug)])
        assert text and estimate_tokens(text) <= 80, (body.slug, text)


@pytest.mark.parametrize(("slug", "want", "start", "end"), [
    ("rosa", ("wealth", "", 400), 25, 100),
    ("kodi", ("mastery", "crafting", 3), 66, 100),
    ("vince", ("place", "tavern", 0), 0, 100),
    ("cyrus", ("office", "governor", 0), 25, 100),
    ("rex", ("rival", "vince", 0), 50, 100),
    ("bram", ("friend", "odette", 80), 0, 100),
    ("moba", ("marry", "crash", 0), 95, 100),
    ("agnes", ("escape", "", 400), 25, 95),
])  # fmt: skip
async def test_each_kind_is_measured(world, monkeypatch, slug, want, start, end):
    for body in bodies.living():
        bodies.update(body.slug, credits=100)
    kind, target, amount = want
    found = kinds.Want(kind, target, amount)
    for a, b in ((slug, target), (target, slug)):
        if kind in ("friend", "marry"):
            with agents.use(a):
                relationships.update(b, trust=50, feeling=0, romance=95)
    ranks = {slug: 50, target: 50}
    monkeypatch.setattr(
        "app.mind.relationship_service.functions.standing.all_standing", lambda: ranks
    )
    assert kinds.progress(slug, found) == start
    bodies.update(slug, credits=500, skills={"crafting": 3})
    town.set_office("mayor", slug, 0)
    if kind == "place":  # Nell leaves the Anchor and he takes it over
        jobs.clear("nell")
        jobs.set_job(slug, place="tavern", post="keeper", round_no=0)
    ranks[slug] = 60
    world_state.set_value("marriages", json.dumps([{"a": slug, "b": target, "round": 0}]))
    for a, b in ((slug, target), (target, slug)):
        if kind == "friend":
            with agents.use(a):
                relationships.update(b, trust=85, feeling=85)
    assert kinds.progress(slug, found) == end


async def test_a_building_gets_nearer_as_it_is_built(world, monkeypatch):
    want = kinds.Want("legacy", "fire_station")
    assert kinds.progress("crash", want) == 0
    contract = {"id": 1, "kind": "fire_station", "status": "building",
                "have": {"hours": 15}, "need": {"hours": 30}}  # fmt: skip
    world_state.set_value("build_contracts", json.dumps([contract]))
    assert kinds.progress("crash", want) == 72
    assert kinds.say(want) == "see a fire station built on the island"


async def test_coming_true_lifts_the_mood_and_the_village_hears_it(world):
    manager = get_ambition_manager()
    await manager.on_round(0)
    before = bodies.get("rosa").mood
    bodies.update("rosa", credits=450)
    await manager.on_round(1)
    assert bodies.get("rosa").mood > before
    assert manager.view("rosa")[0]["status"] == "reached"
    told = [e for e in events.latest(10) if e["kind"] == "ambition_reached"]
    assert told and told[0]["data"]["reach"] == "village" and "Rosa" in told[0]["text"]
    assert told[0]["place"] == bodies.get("rosa").place  # the recap's card has a picture


async def test_a_secret_wish_coming_true_is_not_news(world, monkeypatch):
    manager = get_ambition_manager()
    await manager.on_round(0)
    monkeypatch.setattr(kinds, "progress", lambda slug, want: 100 if slug == "rex" else 10)
    await manager.on_round(1)
    told = next(e for e in events.latest(10) if e["actor"] == "rex")
    assert told["public"] is False and told["target"] == "rex"


async def test_the_death_of_who_they_love_ends_it(world):
    manager = get_ambition_manager()
    await manager.on_round(0)
    bodies.update("kodi", status="dead")
    await manager.on_round(1)
    assert manager.view("finch")[0]["status"] == "lost"
    assert manager.line("finch") == ""


async def test_rivals_and_those_who_want_the_same_seat_know_it(world):
    manager = get_ambition_manager()
    await manager.on_round(0)
    assert "Nell wants to beat you too" in manager.line("tilly")
    ambitions.end(_life("silas")["id"], "changed", 0)
    ambitions.add("silas", 0, "office", "governor", 0, "power suits me", 0)
    assert "Silas wants the same" in manager.line("cyrus")
    assert "Cyrus wants the same" in manager.line("silas")


async def test_the_ambition_is_in_every_turn(world):
    await get_ambition_manager().on_round(0)
    outcome = await pipeline.run_turn("cyrus", "regular", 4)
    with agents.use("cyrus"):
        layers = {v["key"]: v["text"] for v in json.loads(turns.get(outcome.turn_id)["layers"])}
    assert "What you want most is to be the island's governor" in layers["soul"]
    assert "Toward what you want most" in layers["todo"]


def _forget(slug: str) -> None:
    for row in ambitions.open_(slug):
        ambitions.end(row["id"], "changed", -100)


async def test_a_villager_without_one_chooses_it_in_the_diary(world):
    _forget("rosa")
    ambitions.add("rosa", 0, "wealth", "", 1, "", -100)
    _forget("rosa")
    with agents.use("rosa"):
        observations.add(NIGHT - 2, "said", "Bram talked about the sea.")
    asked = get_ambition_manager().ask("rosa", NIGHT)
    assert "AMBITION:" in asked
    world.script["rosa"] = [
        "A long day on the water.\nAMBITION: friend | Bram | 70 | he listens to my stories."
    ]
    await night.night_due(NIGHT)
    found = _life("rosa")
    assert (found["kind"], found["target"], found["amount"]) == ("friend", "bram", 70)
    with agents.use("rosa"):
        entry = journal.diary(1)[0]["text"]
    assert entry == "A long day on the water."


def test_a_wish_that_does_not_fit_is_not_taken_and_they_still_get_one(world):
    for slug in ("rosa",):
        text = choose.take(slug, "Fine.\nAMBITION: marry | Santa | 0 | why not", NIGHT)
        assert text == "Fine." and not ambitions.open_(slug)
        choose.settle(slug, NIGHT)
        assert _life(slug)["kind"] == "mastery"  # what she is best at


def test_one_that_goes_nowhere_may_be_given_up_but_not_at_once(world):
    ambitions.add("cyrus", 0, "office", "governor", 0, "order", 0)
    line = "Enough.\nAMBITION: wealth | none | 300 | money is simpler"
    choose.take("cyrus", line, 24)
    assert _life("cyrus")["kind"] == "office"
    choose.take("cyrus", line, choose.CHANGE_AFTER)
    assert (_life("cyrus")["kind"], _life("cyrus")["amount"]) == ("wealth", 300)
    assert [a["status"] for a in ambitions.of("cyrus")] == ["open", "changed"]


def test_a_small_goal_sits_beside_the_ambition_and_is_dropped_in_time(world):
    ambitions.add("cyrus", 0, "office", "governor", 0, "order", 0)
    choose.take("cyrus", "Well.\nGOAL: friend | Hugo | 60 | I need his vote", NIGHT)
    assert [(a["rank"], a["kind"]) for a in ambitions.open_("cyrus")] == [
        (0, "office"), (1, "friend"),
    ]  # fmt: skip
    choose.settle("cyrus", NIGHT + choose.GOAL_HOURS)
    assert [a["rank"] for a in ambitions.open_("cyrus")] == [0]


def test_nobody_dreams_of_a_building_that_stands(world):
    assert get_map_manager().exists("library")
    with pytest.raises(ValueError):
        kinds.clean("odette", "legacy", "library", 0, "")


def test_an_older_simulation_gives_its_villagers_their_ambitions(world, settings):
    path = store.path()
    with sqlite.write(path) as conn:
        conn.execute("ALTER TABLE agents DROP COLUMN ambition")
    store.configure(path)
    found = {a.slug: a.ambition for a in store.agents()}
    assert found["cyrus"] == AMBITIONS["cyrus"]
