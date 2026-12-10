"""The roster for new simulations (Finch's name and friends; no Pia, no Ines) and the
watchman's revolver."""

from __future__ import annotations

from app.foundation.common_service import agents
from app.foundation.database_service.repositories import bodies
from app.mind.relationship_service import get_relationship_manager
from app.sim.turn_service import get_turn_manager
from app.world.item_service import get_item_manager
from tests.fakes import call

END = [call("end_turn", mood="calm", intention="carry on")]


async def _turn(world, slug: str, *calls) -> None:
    world.script[slug] = [list(calls), END]
    await get_turn_manager().run_turn(slug, "regular", 2)


def test_finch_is_just_finch_and_pia_and_ines_are_not_in_the_village(world):
    assert bodies.get("finch").name == "Finch"
    assert bodies.get("pia") is None and bodies.get("ines") is None


def test_finch_starts_as_friends_with_kodi_waffles_and_moba(world):
    for friend in ("kodi", "waffles", "moba"):
        for a, b in (("finch", friend), (friend, "finch")):
            with agents.use(a):
                assert get_relationship_manager().row(b)["trust"] >= 75, (a, b)


def test_the_watchman_starts_with_a_revolver_and_no_armour(world):
    kit = get_item_manager().carried("rex")
    assert kit.get("revolver") == 1 and "armour" not in kit and "m-9_pistol" not in kit
