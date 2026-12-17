"""Doc 35 sections 2b to 2d: the Radio Station, aid from the Mainland by helicopter (medics,
firefighters, food, soldiers) and evacuation."""

from __future__ import annotations

import asyncio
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
from app.sim.turn_service.functions import (
    alerts,
    clock_loop,
    ending,
    lanes,
    perceive,
    scheduler,
)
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
from app.world.map_service import get_map_manager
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


async def _hunt_for_vince(world, place: str, order: str = "shoot") -> None:
    """Soldiers are on the island, and the governor orders them to find Vince, at ``place``."""
    town.set_office("mayor", "cyrus", 1)
    bodies.update("cyrus", place="town_hall")
    get_disaster_manager().send_aid("soldiers", 3)
    for _ in range(flights.LANDING + 1):
        get_disaster_manager().mission_tick(3)
    bodies.update("vince", place=place, health=100, status="awake")
    found = await _act(world, "cyrus", call("order_troops", order=order, target="Vince"))
    assert found[0]["refused"] == 0


async def test_soldiers_search_for_the_villager_and_the_one_who_finds_them_fires(world):
    await _hunt_for_vince(world, "graveyard")
    assert bodies.get("vince").health == 100  # nobody knows where Vince is yet
    looked, health = set(), []
    for _ in range(400):
        get_disaster_manager().mission_tick(3)  # all in the same hour
        looked |= {v["place"] for v in visitors.all_()}
        health.append(bodies.get("vince").health)
        if bodies.get("vince").is_dead:
            break
    assert bodies.get("vince").is_dead and bodies.get("vince").home_place in looked
    assert [h for h in dict.fromkeys(health) if h > 0] == [100, 60, 20]  # one shot at a time
    shots = events.latest(50, kind="shot")
    assert len(shots) == 3 and all("A soldier shot Vince" in s["text"] for s in shots)
    assert all("Cyrus" in s["text"] for s in shots)
    assert sum(s["data"].get("reach") == "village" for s in shots) == 1  # told once
    assert troops.orders()["order"] == "spread"


async def test_a_soldier_already_beside_the_villager_fires_at_once(world):
    await _hunt_for_vince(world, "park")
    bodies.update("vince", place=visitors.all_()[0]["place"])
    get_disaster_manager().mission_tick(3)
    assert bodies.get("vince").health == 60


async def test_soldiers_hunt_nobody_while_the_world_is_paused(world):
    await _hunt_for_vince(world, "park")
    bodies.update("vince", place=visitors.all_()[0]["place"])
    for _ in range(20):
        get_disaster_manager().mission_tick(3, playing=False)
    assert bodies.get("vince").health == 100


async def test_soldiers_wait_at_the_door_of_a_boarded_up_home(world):
    home = bodies.get("vince").home_place
    await _hunt_for_vince(world, home)
    get_map_manager().board(home, 3)
    for _ in range(60):
        get_disaster_manager().mission_tick(3)
    assert bodies.get("vince").health == 100 and home in {v["place"] for v in visitors.all_()}
    get_map_manager().unboard(home)
    get_disaster_manager().mission_tick(3)
    assert bodies.get("vince").health == 60


async def test_soldiers_search_for_the_villager_they_must_arrest(world):
    await _hunt_for_vince(world, "graveyard", "arrest")
    troops.on_round(4)  # a new hour does not find Vince for them
    assert bodies.get("vince").status == "awake"
    for _ in range(400):
        get_disaster_manager().mission_tick(4)
        if bodies.get("vince").status == "detained":
            break
    vince = bodies.get("vince")
    assert vince.status == "detained" and vince.health == 100 and vince.status_until == 16
    assert vince.place in {v["place"] for v in visitors.all_()}  # one soldier goes along
    assert len(events.latest(50, kind="detained")) == 1 and troops.orders()["order"] == "spread"


async def test_soldiers_cannot_arrest_someone_behind_boards(world):
    home = bodies.get("vince").home_place
    await _hunt_for_vince(world, home, "arrest")
    get_map_manager().board(home, 3)
    for _ in range(60):
        get_disaster_manager().mission_tick(3)
    assert bodies.get("vince").status == "awake" and home in {v["place"] for v in visitors.all_()}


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


async def test_the_governor_is_told_at_once_and_decides_about_the_overseers_aid(world):
    town.set_office("mayor", "cyrus", 1)
    bodies.update("cyrus", place="town_hall", status="asleep")
    world.script["cyrus"] = [[call("order_troops", order="guard", target="market")], END]
    get_narrator_manager().god("send_aid", key="soldiers", message="")
    told = events.latest(1, kind="aid_alert")[0]
    assert told["target"] == "cyrus" and "under your control" in told["text"]
    assert bodies.get("cyrus").status == "awake"  # a call from the Mainland wakes him
    played = await scheduler.play_alerts()  # between hours: no waiting for his next turn
    assert [(o.slug, o.kind) for o in played] == [("cyrus", "reaction")]
    assert {v["place"] for v in visitors.all_()} == {"market"}
    assert await scheduler.play_alerts() == []


async def test_an_alert_goes_before_the_turns_still_waiting(world):
    played = []

    async def play(job):
        played.append((job.slug, job.kind))
        if job.slug == "mira":
            alerts.add("cyrus", "The Mainland has sent medics.")
        return [], []

    await lanes.run(["mira", "kodi"], play)
    assert played == [("mira", "regular"), ("cyrus", "reaction"), ("kodi", "regular")]


async def test_the_clock_plays_an_alert_between_hours_without_starting_the_next(world, monkeypatch):
    played = []

    async def play_alerts():
        played.append(alerts.take())

    monkeypatch.setattr(clock_loop.scheduler, "play_alerts", play_alerts)
    waiting = asyncio.create_task(clock_loop._between_hours(30))
    await asyncio.sleep(0.05)
    get_turn_manager().alert("cyrus", "The Mainland has sent medics.")
    await asyncio.sleep(0.05)
    assert len(played) == 1 and not waiting.done()
    clock_loop.wake()
    await asyncio.wait_for(waiting, 1)


async def test_the_governor_directs_medics_and_can_send_them_away(world):
    town.set_office("mayor", "cyrus", 1)
    bodies.update("cyrus", place="town_hall")
    for body in bodies.all_bodies():
        bodies.update(body.slug, health=100, sick=False)
    get_disaster_manager().send_aid("medics", 3)
    assert any("under your control" in line for line in get_disaster_manager().todo("cyrus"))
    found = await _act(world, "cyrus", call("direct_aid", kind="medics", place="library"))
    assert found[0]["refused"] == 0
    been = set()
    for _ in range(12):
        get_disaster_manager().mission_tick(3)
        been |= {v["place"] for v in visitors.all_()}
    assert "library" in been
    get_disaster_manager().send_aid("firefighters", 3)
    found = await _act(world, "cyrus", call("dismiss_aid", kind="all"))
    assert found[0]["refused"] == 0
    assert {f["phase"] for f in flights.all_()} == {"boarding"}


def test_nobody_is_alerted_when_the_island_has_no_governor(world):
    if town.holder("mayor"):
        bodies.update(town.holder("mayor"), status="away")
    assert get_disaster_manager().send_aid("medics", 3) == {}
