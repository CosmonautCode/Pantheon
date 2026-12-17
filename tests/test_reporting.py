"""Doc 35 (the user's rule of 2026-12-16): crimes are not charged by themselves. Witnesses report
them to the constable or the watchman, who must find the suspect and arrest them; only then does
the Warden rule."""

from __future__ import annotations

from app.foundation.common_service import agents
from app.foundation.database_service.repositories import bodies, events, justice, town, turns
from app.sim.turn_service import get_turn_manager
from app.world.justice_service import get_justice_manager
from app.world.justice_service.functions import curfew, witness
from tests.fakes import call

END = [call("end_turn", mood="fine", intention="carry on")]


async def _act(world, slug: str, *parts, round_no: int = 3) -> list[dict]:
    world.script[slug] = [list(parts), END]
    outcome = await get_turn_manager().run_turn(slug, "regular", round_no)
    with agents.use(slug):
        return turns.calls_of(outcome.turn_id)


def _crime(actor: str, victim: str, place: str, round_no: int = 3) -> int:
    return events.append(round_no, "punched", actor=actor, target=victim, place=place,
                         text=f"{actor} punched {victim}.")  # fmt: skip


def _clear(place: str) -> None:
    for body in bodies.at_place(place):
        bodies.update(body.slug, place="square")


async def test_an_unreported_crime_is_never_punished(world):
    _clear("park")
    bodies.update("vince", place="park", credits=50)
    bodies.update("mira", place="park")
    _crime("vince", "mira", "park")
    justice_manager = get_justice_manager()
    for r in range(4, 8):
        await justice_manager.on_round(r)
    assert justice.complaints(limit=50) == []
    assert bodies.get("vince").credits == 50 and bodies.get("vince").status == "awake"


async def test_a_witness_is_told_to_report_what_they_saw(world):
    _clear("park")
    bodies.update("vince", place="park")
    bodies.update("mira", place="park")
    bodies.update("odette", place="park")
    _crime("vince", "mira", "park")
    await get_justice_manager().on_round(4)
    assert any("Report it" in line for line in get_justice_manager().todo("odette"))


async def test_a_report_waits_until_an_officer_arrests_the_suspect(world):
    _clear("park")
    bodies.update("vince", place="park", credits=50)
    bodies.update("mira", place="park")
    _crime("vince", "mira", "park")
    await get_justice_manager().on_round(4)
    bodies.update("mira", place="watch_house")
    found = await _act(world, "mira", call("report_crime", villager="Vince"), round_no=5)
    assert found[0]["refused"] == 0
    await get_justice_manager().on_round(6)
    await get_justice_manager().on_round(7)
    assert justice.complaints("reported") and bodies.get("vince").credits == 50  # not ruled


async def test_an_officer_must_be_at_the_suspects_place_to_arrest(world):
    witness.report({"event": _crime("vince", "mira", "park"), "accused": "vince",
                    "kind": "punched", "victim": "mira"}, "mira", 3)  # fmt: skip
    bodies.update("vince", place="park", credits=50)
    bodies.update("rex", place="square")
    found = await _act(world, "rex", call("arrest_suspect", villager="Vince"), round_no=5)
    assert found[0]["refused"] == 1 and "Find them first" in found[0]["result"]
    bodies.update("rex", place="park")
    found = await _act(world, "rex", call("arrest_suspect", villager="Vince"), round_no=6)
    assert found[0]["refused"] == 0
    assert bodies.get("vince").status == "detained" and bodies.get("vince").place == "watch_house"
    await get_justice_manager().on_round(7)  # the Warden rules on the arrested
    assert justice.complaints("upheld") and bodies.get("vince").credits < 50


async def test_nobody_is_arrested_without_a_report(world):
    bodies.update("vince", place="park")
    bodies.update("rex", place="park")
    found = await _act(world, "rex", call("arrest_suspect", villager="Vince"))
    assert found[0]["refused"] == 1


async def test_an_officer_who_sees_a_crime_reports_it_at_once(world):
    _clear("park")
    bodies.update("vince", place="park")
    bodies.update("rex", place="park")
    _crime("vince", "mira", "park")
    await get_justice_manager().on_round(4)
    assert [c["accused"] for c in justice.complaints("reported")] == ["vince"]
    assert any("Wanted: Vince" in line for line in get_justice_manager().todo("rex"))


def test_the_curfew_catches_only_those_an_officer_sees(world):
    town.add_law(None, "curfew", "Curfew.", {"from": 21, "to": 6}, 1)
    night = 18  # 00:00
    for body in bodies.all_bodies():
        bodies.update(body.slug, status="asleep", place=body.home_place)
    bodies.update("vince", status="awake", place="park")
    assert curfew.on_round(night) == []
    bodies.update("rex", status="awake", place="park")
    assert curfew.on_round(night + 1) == ["vince"]
