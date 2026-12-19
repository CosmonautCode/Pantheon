"""Plan 39, feature 7: serious crimes end in a courtroom. Five villagers decide from what they heard
and what they think of the two sides, so they are sometimes wrong; the log keeps the truth."""

from __future__ import annotations

import pytest

from app.foundation.common_service import agents
from app.foundation.database_service.repositories import (
    bodies,
    events,
    justice,
    public,
    relationships,
    world_state,
)
from app.foundation.sim_settings_service import get_sim_settings_manager
from app.sim.turn_service.functions import prompts
from app.world.gathering_service import get_gathering_manager
from app.world.governance_service.functions import regime
from app.world.justice_service import get_justice_manager
from app.world.justice_service.functions import court

TEN = 4


@pytest.fixture(autouse=True)
def _awake(world):
    for body in bodies.living():
        bodies.update(body.slug, status="awake", fullness=90, energy=90, place="cafe")
    yield
    get_sim_settings_manager().reset()


async def _arrested_for(kind: str, *, saw: tuple[str, ...] = ("rosa",), **data: object) -> int:
    """Vince does it in front of ``saw``, is reported and arrested. Returns the complaint."""
    await get_justice_manager().on_round(TEN)
    for slug in ("vince", *saw):
        bodies.update(slug, place="library")
    event = events.append(TEN, kind, actor="vince", target="bram", place="library",
                          text=f"Vince: {kind} at the Library.",
                          data={"crime": True, "victim": "bram", **data})  # fmt: skip
    await get_justice_manager().on_round(TEN + 1)
    cid = justice.add_complaint("bram", "vince", f"Reported (event #{event})", TEN)
    bodies.update("vince", status="detained", status_until=TEN + 3, place="watch_house")
    await get_justice_manager().on_round(TEN + 1)
    return cid


def _opinion(of: str, value: int) -> None:
    for slug in agents.slugs():
        if slug != of:
            with agents.use(slug):
                relationships.ensure(of)
                relationships.update(of, feeling=value)


async def _hold(event: dict) -> None:
    scene = get_gathering_manager().starting(event["round"], set())[0]
    await get_gathering_manager().hold(scene, event["round"])


async def test_an_arson_with_a_witness_is_tried_at_the_government_hall(world):
    cid = await _arrested_for("arson")
    assert justice.get(cid)["status"] == "trial"
    event = public.events_planned()[0]
    assert (event["scene"], event["place"], event["leader"]) == ("trial", "town_hall", "bram")
    roles = event["roles"]
    assert roles["witnesses"] == ["rosa"] and len(roles["jury"]) == 5
    assert not set(roles["jury"]) & {"vince", "bram", "rosa"}
    body = bodies.get("vince")
    assert body.status == "detained" and body.status_until > event["round"]


async def test_the_accused_is_brought_to_court_and_each_is_told_their_part(world):
    await _arrested_for("arson")
    event = public.events_planned()[0]
    scene = get_gathering_manager().starting(event["round"], set())[0]
    assert (bodies.get("vince").place, bodies.get("vince").status) == ("town_hall", "awake")
    said = {s["slug"]: prompts.opening(s["kind"], event["round"], [s["trigger"]])
            for s in scene["steps"]}  # fmt: skip
    assert "You bring the charge" in said["bram"] and "You are accused" in said["vince"]
    assert "You are a witness" in said["rosa"] and len(scene["steps"]) <= 8
    assert not set(event["roles"]["jury"]) - set(event["roles"]["words"]) & set(said)


async def test_a_jury_that_dislikes_him_convicts_and_the_warden_punishes(world):
    cid = await _arrested_for("arson", saw=("rosa", "nell"))
    _opinion("vince", -80)
    bodies.update("vince", credits=100)
    await _hold(public.events_planned()[0])
    verdict = events.latest(1, kind="verdict")[0]
    assert "guilty" in verdict["text"] and "not guilty" not in verdict["text"]
    assert len(verdict["data"]["votes"]) == 5 and verdict["data"]["guilty_in_truth"]
    assert justice.get(cid)["status"] == "upheld"
    assert bodies.get("vince").status == "detained" and bodies.get("vince").credits < 100


async def test_a_jury_of_friends_can_set_a_guilty_man_free_for_good(world):
    cid = await _arrested_for("arson", saw=())
    _opinion("vince", 100)
    await _hold(public.events_planned()[0])
    verdict = events.latest(1, kind="verdict")[0]
    assert "not guilty" in verdict["text"] and verdict["data"]["guilty_in_truth"]
    assert justice.get(cid)["status"] == "acquitted" and bodies.get("vince").status == "awake"
    justice.add_complaint("bram", "vince", "he burned it", TEN)
    await get_justice_manager().on_round(TEN + 40)
    assert public.events_planned() == []  # nobody is tried twice for one crime


@pytest.mark.parametrize(("kind", "data", "tried"), [
    ("stole", {"credits": 5}, False), ("stole", {"credits": 40}, True),
    ("punched", {}, False), ("attacked", {}, True),
])  # fmt: skip
async def test_only_serious_crimes_need_a_jury(world, kind, data, tried):
    cid = await _arrested_for(kind, **data)
    assert (justice.get(cid)["status"] == "trial") is tried


async def test_under_a_dictatorship_or_with_juries_off_the_warden_rules_alone(world):
    regime.set_regime("dictatorship")
    assert justice.get(await _arrested_for("arson"))["status"] == "upheld"
    assert public.events_planned() == []


async def test_juries_can_be_switched_off(world):
    get_sim_settings_manager().set_values({"JURY_TRIALS": False})
    assert justice.get(await _arrested_for("arson"))["status"] == "upheld"


async def test_when_the_accused_dies_the_case_is_closed_by_the_warden(world):
    cid = await _arrested_for("arson")
    event = public.events_planned()[0]
    bodies.update("vince", status="dead", health=0)
    assert get_gathering_manager().starting(event["round"], set()) == []
    await get_justice_manager().on_round(event["round"] + 1)
    assert justice.get(cid)["status"] == "upheld" and public.events_planned() == []


async def test_the_same_trial_gives_the_same_votes(world):
    cid = await _arrested_for("arson")
    roles, seed = public.events_planned()[0]["roles"], world_state.get_int("seed", 7)
    votes = [[court._guilty(j, "vince", "bram", 2, seed, cid) for j in roles["jury"]]
             for _ in range(2)]  # fmt: skip
    assert votes[0] == votes[1]
