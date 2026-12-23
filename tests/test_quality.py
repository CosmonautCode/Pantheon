"""Plan 39, feature 9: a made thing is plain, good or fine by its maker's crafting skill. Good sells
for a quarter more and fine for 60% more (the user's choice), and a fine gift pleases more."""

from __future__ import annotations

from app.foundation.common_service import agents
from app.foundation.database_service.repositories import (
    bodies,
    events,
    items,
    relationships,
    world_state,
)
from app.sim.turn_service import get_turn_manager
from app.world.item_service.functions import inventory, quality
from tests.fakes import call

END = [call("end_turn", mood="fine", intention="carry on")]


def _skill(slug: str, level: int) -> None:
    body = bodies.get(slug)
    bodies.update(slug, skills={**body.skills, "crafting": level})


async def _turn(world, slug: str, step, round_no: int = 4) -> None:
    world.script[slug] = [[step], END]
    await get_turn_manager().run_turn(slug, "regular", round_no)


def test_the_maker_s_skill_sets_how_well_a_thing_is_made():
    assert quality.label("chair", "plain") == "chair"
    assert quality.label("chair", "fine") == "fine chair"
    assert (quality.factor("good"), quality.factor("fine"), quality.factor(None)) == (1.25, 1.6, 1)


async def test_a_skilled_maker_crafts_a_fine_thing_and_the_bag_says_so(world):
    _skill("kodi", 3)
    bodies.update("kodi", place="workshop")
    for _ in range(3):
        items.add("parts", "kodi")
    await _turn(world, "kodi", call("craft", recipe="chair"))
    [chair] = [i for i in items.held("kodi") if i["kind"] == "chair"] or [None]
    assert chair and chair["quality"] == "fine"
    assert "fine chair" in inventory.describe("kodi")
    assert events.latest(5, kind="crafted")[-1]["data"]["quality"] == "fine"


async def test_a_fine_thing_sells_to_the_boat_for_more_and_the_best_goes_first(world):
    world_state.set_value("boat_until", 99)  # the boat is in
    bodies.update("kodi", place="port", credits=0)
    items.add("chair", "kodi")
    items.add("chair", "kodi", quality="fine")
    await _turn(world, "kodi", call("sell_to_boat", item="chair"))
    fine = bodies.get("kodi").credits
    assert [i["quality"] for i in items.held("kodi") if i["kind"] == "chair"] == ["plain"]
    bodies.update("kodi", credits=0)
    await _turn(world, "kodi", call("sell_to_boat", item="chair"), round_no=5)
    assert fine > bodies.get("kodi").credits > 0


async def test_a_fine_gift_warms_the_receiver_more_than_a_plain_one(world):
    for slug, made in (("mira", "fine"), ("rex", "plain")):
        bodies.update(slug, place="square")
        items.add("lantern", "kodi", quality=made)
    bodies.update("kodi", place="square")
    await _turn(world, "kodi", call("give_item", villager="Mira", item="lantern"))
    await _turn(world, "kodi", call("give_item", villager="Rex", item="lantern"), round_no=5)
    get_turn_manager().deliver()
    feel = {}
    for slug in ("mira", "rex"):
        with agents.use(slug):
            feel[slug] = (relationships.get("kodi") or {}).get("feeling", 0)
    assert feel["mira"] > feel["rex"]
