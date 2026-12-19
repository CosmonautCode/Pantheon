"""Plan 39, feature 5: the village gathers when something happens. A marriage books a wedding, a
burial a funeral; those expected walk there, speak in turn, and remember who came."""

from __future__ import annotations

import pytest

from app.foundation.common_service import agents, village_time
from app.foundation.common_service.text_budget import estimate_tokens
from app.foundation.database_service.repositories import (
    bodies,
    events,
    observations,
    public,
    relationships,
    town,
    world_state,
)
from app.mind.memory_service import get_memory_manager
from app.sim.turn_service import get_turn_manager
from app.sim.turn_service.functions import prompts
from app.world.disaster_service import get_disaster_manager
from app.world.gathering_service import get_gathering_manager

TEN = 4


async def _begin() -> None:
    for body in bodies.living():
        bodies.update(body.slug, place="cafe", status="awake", fullness=80, energy=80)
    await get_gathering_manager().on_round(TEN)  # from here on, causes count


def _happens(kind: str, **fields: object) -> None:
    events.append(TEN, kind, text=kind, **fields)


async def _next() -> dict | None:
    await get_gathering_manager().on_round(TEN + 1)
    return next(iter(public.events_planned()), None)


def _feels(slug: str, other: str, feeling: int) -> None:
    with agents.use(slug):
        relationships.ensure(other)
        relationships.update(other, feeling=feeling)


async def _play(event: dict) -> list:
    for body in bodies.living():  # the hours between did not wear them out
        bodies.update(body.slug, needs_round=event["round"])
    world_state.set_value("round", event["round"])
    return await get_turn_manager().run_round()


async def test_a_marriage_books_a_wedding_for_the_next_day(world):
    await _begin()
    _happens("married", actor="kodi", target="finch")
    event = await _next()
    assert event["scene"] == "wedding" and event["title"] == "the wedding of Finch and Kodi"
    assert village_time.day_of(event["round"]) == 2
    assert {"finch", "kodi"} <= set(public.rsvps(event["id"]))
    assert len(public.rsvps(event["id"])) <= 9
    booked = events.latest(1)[0]
    assert booked["kind"] == "occasion_booked" and booked["data"]["reach"] == "village"


async def test_a_burial_books_a_funeral_led_by_whoever_was_closest(world):
    await _begin()
    _feels("rosa", "jonas", 90)
    bodies.update("jonas", status="dead", health=0, place="graveyard")
    _happens("buried", actor="moba", target="jonas")
    event = await _next()
    assert (event["scene"], event["leader"], event["place"]) == ("funeral", "rosa", "graveyard")


async def test_a_new_place_is_opened_and_a_new_governor_takes_office(world):
    await _begin()
    town.set_office("mayor", "cyrus", TEN)
    _happens("place_built", place="library")
    _happens("election_result", data={"winner": "cyrus"})
    await _next()
    found = {e["scene"]: e for e in public.events_planned()}
    assert found["opening"]["place"] == "library" and found["opening"]["leader"] == "cyrus"
    assert found["inauguration"]["leader"] == "cyrus"


async def test_what_happened_before_occasions_existed_is_not_celebrated_now(world):
    _happens("married", actor="kodi", target="finch")
    await get_gathering_manager().on_round(TEN + 1)
    await get_gathering_manager().on_round(TEN + 2)
    assert public.events_planned() == []


async def test_those_expected_walk_there_speak_and_remember_it(world):
    await _begin()
    _happens("married", actor="kodi", target="finch")
    event = await _next()
    outcomes = await _play(event)
    scene = [o for o in outcomes if o.kind.startswith("event_")]
    assert scene[0].slug == event["leader"] and scene[0].kind == "event_leader"
    assert {"finch", "kodi"} <= {o.slug for o in scene} and len(scene) <= 8
    spoke = [o.slug for o in scene]
    assert not [o for o in outcomes if o.kind == "regular" and o.slug in spoke]
    held = next(e for e in events.latest(200) if e["kind"] == "event_held")
    assert {"finch", "kodi", event["leader"]} <= set(held["data"]["there"])
    with agents.use("finch"):
        assert any("the wedding of" in m.content for m in get_memory_manager().all())


async def test_each_is_told_what_the_occasion_asks_of_them(world):
    await _begin()
    _happens("married", actor="kodi", target="finch")
    event = await _next()
    steps = get_gathering_manager().starting(event["round"], set())[0]["steps"]
    asked = {s["slug"]: prompts.opening(s["kind"], event["round"], [s["trigger"]]) for s in steps}
    assert "You lead the wedding" in asked[event["leader"]] and "your vow" in asked["finch"]
    assert "You are a guest" in asked[steps[-1]["slug"]]


async def test_the_hungry_the_sleeping_and_those_at_work_are_excused(world, monkeypatch):
    await _begin()
    _happens("married", actor="kodi", target="finch")
    event = await _next()
    guests = [s for s in public.rsvps(event["id"])
              if s not in ("finch", "kodi", event["leader"])]  # fmt: skip
    asleep, hungry, works = guests[:3]
    bodies.update(asleep, status="asleep")
    bodies.update(hungry, fullness=1)
    world_state.set_value("round", event["round"])
    scene = get_gathering_manager().starting(event["round"], {works})[0]
    assert scene["missing"][asleep] == "asleep" and scene["missing"][works] == "at work"
    assert scene["missing"][hungry] == "not well enough"
    await get_gathering_manager().hold(scene, event["round"])
    with agents.use(event["leader"]):
        row = relationships.get(works) or {}
    assert not (row.get("feeling") or 0) < 0


async def test_someone_who_cannot_stand_them_stays_away_and_it_is_remembered(world):
    await _begin()
    _happens("married", actor="kodi", target="finch")
    event = await _next()
    guest = next(s for s in public.rsvps(event["id"])
                 if s not in ("finch", "kodi", event["leader"]))  # fmt: skip
    _feels(guest, "finch", -60)
    with agents.use("finch"):
        before = (relationships.get(guest) or {}).get("feeling") or 0
    scene = get_gathering_manager().starting(event["round"], set())[0]
    assert scene["missing"][guest] == "absent" and bodies.get(guest).place == "cafe"
    await get_gathering_manager().hold(scene, event["round"])
    with agents.use("finch"):
        assert relationships.get(guest)["feeling"] < before


async def test_a_wedding_is_called_off_when_one_of_them_dies(world):
    await _begin()
    _happens("married", actor="kodi", target="finch")
    event = await _next()
    bodies.update("finch", status="dead", health=0)
    assert get_gathering_manager().starting(event["round"], set()) == []
    assert public.events_planned() == [] and events.latest(1)[0]["kind"] == "occasion_cancelled"


async def test_a_fire_at_the_place_puts_it_off_a_day(world, monkeypatch):
    await _begin()
    _happens("married", actor="kodi", target="finch")
    event = await _next()
    monkeypatch.setattr(type(get_disaster_manager()), "fires", lambda self: {event["place"]: 2})
    assert get_gathering_manager().starting(event["round"], set()) == []
    assert public.events_planned()[0]["round"] == event["round"] + 24


@pytest.mark.parametrize("treasury", [1000, 50])
async def test_a_feast_feeds_people_only_when_the_treasury_can_pay(world, treasury):
    await _begin()
    world_state.set_value("treasury", treasury)
    get_gathering_manager().book("feast", TEN, about=["nell"], hosts=["nell"], leader="nell")
    event = public.events_planned()[0]
    for body in bodies.living():
        bodies.update(body.slug, fullness=50)
    scene = get_gathering_manager().starting(event["round"], set())[0]
    await get_gathering_manager().hold(scene, event["round"])
    fed, left = bodies.get("nell").fullness, world_state.get_int("treasury", 0)
    assert (fed > 50 and left < treasury) if treasury > 300 else (fed == 50 and left == treasury)


async def test_a_villager_reads_one_short_line_about_the_next_occasion(world):
    await _begin()
    _happens("married", actor="kodi", target="finch")
    event = await _next()
    lines = get_gathering_manager().todo("finch", event["round"] - 3)
    assert len(lines) == 1 and "the wedding of" in lines[0] and estimate_tokens(lines[0]) <= 40
    assert get_gathering_manager().todo("finch", event["round"] - 30) == []


async def test_the_users_villager_is_not_walked_anywhere(world, monkeypatch):
    await _begin()
    _happens("married", actor="kodi", target="finch")
    event = await _next()
    monkeypatch.setattr(agents, "is_player", lambda slug: slug == "kodi")
    get_gathering_manager().starting(event["round"], set())
    assert bodies.get("kodi").place == "cafe"


async def test_guests_see_each_other_arrive(world):
    await _begin()
    _happens("married", actor="kodi", target="finch")
    event = await _next()
    await _play(event)
    with agents.use("finch"):
        seen = " ".join(o["text"] for o in observations.recent(60))
    assert "arrived at" in seen
