"""Doc 25, phase 1: the Mayor is now the Governor; the nation starts as the Lemonos Republic and
the Governor may rename it; office proposals say governor; the Town data names the Watchman."""

from __future__ import annotations

from app.foundation.database_service.repositories import bodies, events, town
from app.insight.inspect_service import get_inspect_manager
from app.sim.turn_service import get_turn_manager
from app.world.governance_service import get_governance_manager
from app.world.governance_service.functions import laws
from tests.fakes import call

END = [call("end_turn", mood="calm", intention="carry on")]


async def _turn(world, slug: str, *calls) -> None:
    world.script[slug] = [list(calls), END]
    await get_turn_manager().run_turn(slug, "regular", 2)


def test_the_nation_starts_as_the_lemonos_republic_led_by_a_governor(world):
    nation = get_governance_manager().nation()
    assert nation["name"] == "Lemonos Republic"
    town.set_office("mayor", "cyrus", 0)
    assert "governor" in " ".join(laws.laws_text()).lower()
    assert "mayor" not in " ".join(laws.laws_text()).lower()


async def test_the_governor_renames_the_nation_and_the_village_hears(world):
    town.set_office("mayor", "cyrus", 0)
    await _turn(world, "cyrus", call("rename_nation", name="Kingdom of Lemonos", reason="glory"))
    assert get_governance_manager().nation()["name"] == "Kingdom of Lemonos"
    found = events.latest(5, "nation_renamed")[-1]
    assert "Lemonos Republic" in found["text"] and found["data"]["reach"] == "village"


async def test_only_the_governor_may_rename_the_nation(world):
    await _turn(world, "rex", call("rename_nation", name="Rexland", reason="why not"))
    assert get_governance_manager().nation()["name"] == "Lemonos Republic"
    assert "rename_nation" not in world.offered("rex")


async def test_an_office_proposal_for_governor_fills_the_governors_seat(world):
    bodies.update("cyrus", place="town_hall")
    await _turn(world, "cyrus", call("submit_proposal", kind="office", text="Me for governor",
                                     villager="Cyrus", office="governor"))  # fmt: skip
    proposal = town.proposals(limit=1)[0]
    assert proposal["details"]["office"] == "mayor"  # the stored key


def test_the_town_view_names_the_island_engineer(world):
    assert get_inspect_manager().town()["engineer"] == "crash"
