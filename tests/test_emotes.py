"""A wave or a nod needs someone to see it: alone, or after walking on, there is no emote."""

from __future__ import annotations

from app.foundation.common_service import agents
from app.foundation.database_service.repositories import bodies, turns
from app.sim.turn_service import get_turn_manager
from tests.fakes import call

END = [call("end_turn", mood="fine", intention="carry on")]


def _alone_at(slug: str, place: str) -> None:
    for body in bodies.all_bodies():
        if body.slug != slug and body.place == place:
            bodies.update(body.slug, place="square")
    bodies.update(slug, place=place)


async def test_emote_is_not_offered_to_a_villager_alone(world):
    _alone_at("mira", "library")
    world.script["mira"] = [END]
    await get_turn_manager().run_turn("mira", "regular", 3)
    assert "emote" not in world.offered("mira")


async def test_emote_is_offered_with_company_and_refused_after_walking_away(world):
    for body in bodies.at_place("park"):
        bodies.update(body.slug, place="square")
    _alone_at("mira", "library")
    bodies.update("odette", place="library", status="awake")
    world.script["mira"] = [[call("go_to", place="park"), call("emote", kind="wave")], END]
    outcome = await get_turn_manager().run_turn("mira", "regular", 3)
    assert "emote" in world.offered("mira")
    with agents.use("mira"):
        found = [c for c in turns.calls_of(outcome.turn_id) if c["name"] == "emote"]
    assert found[0]["refused"] == 1 and "Nobody is here" in found[0]["result"]  # an empty Park
