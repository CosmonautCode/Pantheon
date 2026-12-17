"""Doc 35 sections 2b to 2d: the Radio Station, aid from the Mainland by helicopter (medics,
firefighters, food, soldiers) and evacuation."""

from __future__ import annotations

import json

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import TurnRun
from app.foundation.database_service.repositories import (
    bodies,
    events,
    items,
    town,
    turns,
    world_state,
)
from app.sim.narrator_service import get_narrator_manager
from app.sim.turn_service import get_turn_manager
from app.sim.turn_service.functions import ending, perceive, scheduler
from app.world.disaster_service import get_disaster_manager
from app.world.disaster_service.functions import (
    aid,
    evacuation,
    fire,
    flights,
    radio,
    troops,
    visitors,
)
from app.world.economy_service import get_economy_manager
from app.world.village_service import get_village_manager
from tests.fakes import call

END = [call("end_turn", mood="fine", intention="carry on")]


async def _act(world, slug: str, *parts, round_no: int = 3) -> list[dict]:
    world.script[slug] = [list(parts), END]
    outcome = await get_turn_manager().run_turn(slug, "regular", round_no)
    with agents.use(slug):
        return turns.calls_of(outcome.turn_id)


def test_a_radio_order_comes_on_the_next_boat(world):
    found = radio.orders()
    world_state.set_value("radio_orders", json.dumps(
        [*found, {"slug": "kodi", "item": "tea", "count": 2, "round": 3}]))  # fmt: skip
    before = items.count("kodi", "tea")
    assert radio.deliver(5) == 0  # no boat yet
    world_state.set_value("boat_until", 30)
    assert radio.deliver(24) == 1 and items.count("kodi", "tea") == before + 2


async def test_only_the_governor_calls_aid_and_only_with_a_helipad(world):
    town.set_office("mayor", "cyrus", 1)
    bodies.update("cyrus", place="town_hall")
    found = await _act(world, "cyrus", call("call_aid", kind="medics"))
    assert found[0]["refused"] == 1 and "Helipad" in found[0]["result"]


def test_overseer_aid_lands_at_once_on_the_square_without_a_helipad(world):
    get_disaster_manager().send_aid("medics", 3)
    assert events.latest(3, kind="aid_landed")  # no waiting for the next hour
    assert {v["place"] for v in visitors.all_()} <= {
        "square",
        *(b.place for b in bodies.all_bodies()),
    }
    assert len(visitors.all_()) == flights.CREW and aid.on_round(4, "clear") == []


def test_firefighters_walk_to_the_fire_put_it_out_and_walk_back_to_leave(world):
    fire.start("workshop", 40, 3, "test")
    get_disaster_manager().send_aid("firefighters", 3)
    assert {v["place"] for v in visitors.all_()} == {"square"}  # out of the helicopter first
    been, phases = [], []
    for _ in range(80):
        get_disaster_manager().mission_tick(3)
        been += [p for p in {v["place"] for v in visitors.all_()} if p not in been]
        phases += [f["phase"] for f in flights.all_()]
    assert been == ["square", "workshop"] and "boarding" in phases
    assert fire.level("workshop") == 0 and events.latest(5, kind="fire_out")
    assert events.latest(5, kind="aid_left") and not flights.all_() and not visitors.all_()


def test_soldiers_spread_out_and_stay_until_they_are_dismissed(world):
    get_disaster_manager().send_aid("soldiers", 3)
    for _ in range(60):
        get_disaster_manager().mission_tick(3)
    assert len({v["place"] for v in visitors.all_()}) == flights.CREW  # one at each busy place
    assert get_disaster_manager().recall_aid(3) == 1
    assert {v["place"] for v in visitors.all_()} == {"square"}  # back to the helicopter
    for _ in range(20):
        get_disaster_manager().mission_tick(3)
    assert not flights.all_() and not visitors.all_()


def test_responders_left_over_from_an_older_save_go_home(world):
    world_state.set_value("visitors", json.dumps([{"id": 1, "role": "medic", "place": "park"}]))
    assert get_disaster_manager().mission_tick(3) and not visitors.all_()


async def test_only_the_governor_dismisses_aid(world):
    town.set_office("mayor", "cyrus", 1)
    get_disaster_manager().send_aid("soldiers", 3)
    bodies.update("cyrus", place="town_hall")
    found = await _act(world, "cyrus", call("dismiss_aid", kind="soldiers"))
    assert found[0]["refused"] == 0 and flights.all_()[0]["phase"] == "boarding"
    found = await _act(world, "mira", call("dismiss_aid", kind="soldiers"))
    assert all(c["refused"] for c in found if c["name"] == "dismiss_aid")


def test_a_storm_grounds_a_governors_helicopter_until_it_passes(world):
    aid.send("food", 3, free=False)  # due at round 5
    assert aid.on_round(5, "storm") == []
    assert aid.on_round(6, "clear") == ["food"]


def test_medics_treat_the_sick_and_hurt(world):
    bodies.update("mira", place="park", health=40, sick=True)
    for body in bodies.all_bodies():
        if body.slug != "mira":
            bodies.update(body.slug, health=100, sick=False)
    visitors.arrive("medic", 4, "square")
    crew = visitors.all_()
    assert visitors.work(crew, 4) == "park"  # they walk there
    visitors.work(crew, 4)
    body = bodies.get("mira")
    assert body.health == 65 and not body.sick


def test_firefighters_go_to_the_biggest_fire_first(world):
    fire.start("library", 60, 3, "test")
    fire.start("workshop", 20, 3, "test")
    visitors.arrive("firefighter", 4, "square")
    assert visitors.work(visitors.all_(), 4) == "library"


async def test_the_food_crate_gives_four_food_each(world):
    visitors.drop_crate("square")
    bodies.update("mira", place="square")
    before = len(items.held("mira"))
    found = await _act(world, "mira", call("open_crate"))
    assert found[0]["refused"] == 0 and len(items.held("mira")) == before + 4
    assert json.loads(world_state.get("aid_crate"))["left"] == visitors.CRATE - 4


async def test_soldiers_shoot_on_the_governors_order_and_the_village_knows(world):
    town.set_office("mayor", "cyrus", 1)
    visitors.arrive("soldier", 4, "square")
    bodies.update("cyrus", place="town_hall")
    found = await _act(world, "cyrus", call("order_troops", order="shoot", target="Vince"))
    assert found[0]["refused"] == 0
    bodies.update("vince", place="park", health=100)
    troops.on_round(4)
    assert bodies.get("vince").is_dead
    shot = events.latest(5, kind="shot")[-1]
    assert "Cyrus" in shot["text"] and shot["data"]["reach"] == "village"


async def test_only_the_governor_commands_the_soldiers(world):
    town.set_office("mayor", "cyrus", 1)
    visitors.arrive("soldier", 4, "square")

    def run(slug: str) -> TurnRun:
        return TurnRun(slug=slug, round=3, turn_id=0, kind="regular", calls_left=5,
                       minutes_left=60, place="square")  # fmt: skip

    assert troops.flags(run("mira")) == set() and troops.flags(run("cyrus")) == {"commands_troops"}


def test_visitors_are_never_counted_as_villagers(world):
    visitors.arrive("soldier", 4, "square")
    assert len(scheduler.order(3, bodies.all_bodies())) <= len(bodies.all_bodies())
    assert all(v["role"] == "soldier" for v in get_disaster_manager().visitors())
    assert not ending.check(3)


def test_a_democracy_evacuation_lets_villagers_choose(world):
    get_disaster_manager().evacuate(3, None, forced=False)
    found = evacuation.state()
    found["boarding"] = ["mira"]
    found["staying"] = ["kodi"]
    world_state.set_value("evacuation", json.dumps(found))
    world_state.set_value("boat_until", 30)
    evacuation.on_round(24)  # 06:00, the boat is in
    assert bodies.get("mira").status == "away" and bodies.get("kodi").status != "away"


def test_a_dictators_evacuation_takes_everyone_and_ends_the_world(world):
    evacuation.start(3, "cyrus", forced=True, crime=True)
    world_state.set_value("boat_until", 30)
    evacuation.on_round(24)
    assert all(b.status == "away" for b in bodies.all_bodies() if not agents.is_player(b.slug)
               and not b.is_dead)  # fmt: skip
    assert ending.check(24)
    assert "evacuated" in ending.current()["reason"]


def test_helicopter_flights_take_four_at_a_time_and_cost_the_treasury(world, monkeypatch):
    evacuation.start(3, None, forced=False, crime=False)
    found = evacuation.state()
    found["boarding"] = [b.slug for b in bodies.all_bodies()][:6]
    world_state.set_value("evacuation", json.dumps(found))
    monkeypatch.setattr(evacuation, "get_map_manager", lambda: type("M", (), {
        "exists": staticmethod(lambda key: key == "helipad")})())  # fmt: skip
    treasury = get_economy_manager().treasury()
    evacuation.on_round(4)  # 10:00, an even hour
    gone = [b for b in bodies.all_bodies() if b.status == "away"]
    assert len(gone) == 4 and get_economy_manager().treasury() == treasury - evacuation.FLIGHT


def test_the_overseers_aid_is_sent_to_the_map_at_once(world, monkeypatch):
    sent = []
    hub = type("Hub", (), {"publish": staticmethod(lambda topic, **data: sent.append(data))})()
    monkeypatch.setattr(perceive, "get_event_hub", lambda: hub)
    get_narrator_manager().god("send_aid", key="firefighters", message="")
    kinds = [d["event"]["kind"] for d in sent if "event" in d]
    assert kinds.count("aid_landed") == 1  # at once, and only once
    perceive.deliver_new()
    assert [d["event"]["kind"] for d in sent if "event" in d].count("aid_landed") == 1


def test_a_governors_call_shows_as_inbound_with_its_eta(world):
    aid.send("medics", 3, free=False)
    inbound = get_village_manager().snapshot(include_map=False)["aid_inbound"]
    assert inbound == [{"kind": "medics", "due": 3 + aid.DELAY, "free": False}]
