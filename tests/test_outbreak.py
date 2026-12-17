"""Doc 35 section 4: the zombie outbreak. Only the Overseer starts or cures it. The bitten turn
within the hour with no cure; zombies take no model turns, follow noise, and go down after one
shot or 3 punches; every punch at one risks a bite; a soldier's shot does not."""

from __future__ import annotations

from app.agent.tool_service.functions import registry
from app.foundation.common_service import agents
from app.foundation.database_service.repositories import bodies, custom_items, events, items, turns
from app.sim.turn_service import get_turn_manager
from app.sim.turn_service.functions import ending, scheduler
from app.world.disaster_service import get_disaster_manager
from app.world.disaster_service.functions import (
    flights,
    noise,
    outbreak,
    panic,
    troops,
    visitors,
)
from tests.fakes import call

END = [call("end_turn", mood="fine", intention="carry on")]


async def _act(world, slug: str, *parts, round_no: int = 3) -> list[dict]:
    world.script[slug] = [list(parts), END]
    outcome = await get_turn_manager().run_turn(slug, "regular", round_no)
    with agents.use(slug):
        return turns.calls_of(outcome.turn_id)


def _zombie(slug: str, place: str = "park") -> None:
    outbreak.start(slug, 0)
    outbreak.on_round(outbreak.TURN)  # it turns (and may shamble off)
    bodies.update(slug, place=place)  # then it stands where the test wants it


def test_a_bitten_villager_turns_within_the_hour(world):
    outbreak.start("vince", 3)
    outbreak.on_round(3)
    assert bodies.get("vince").status != "zombie"
    outbreak.on_round(4)
    assert bodies.get("vince").status == "zombie" and events.latest(3, kind="turned")


async def test_medicine_does_not_cure_the_infected(world):
    outbreak.start("mira", 3)
    items.add("medicine", "mira")
    await _act(world, "mira", call("eat", item="medicine"))
    assert "mira" in outbreak.infected()


def test_a_zombie_takes_no_model_turns(world):
    _zombie("vince")
    assert "vince" not in scheduler.order(7, bodies.all_bodies())


def test_a_zombie_needs_three_punches(world):
    _zombie("vince")
    assert not outbreak.hit("vince", "rex", 7)
    assert not outbreak.hit("vince", "rex", 7)
    assert outbreak.hit("vince", "rex", 7) and bodies.get("vince").is_dead


async def test_a_punch_at_a_zombie_is_a_hit_not_a_crime(world):
    _zombie("vince")
    bodies.update("rex", place="park", health=100)
    found = await _act(world, "rex", call("punch", villager="Vince"), round_no=7)
    assert found[0]["refused"] == 0
    assert outbreak.zombies()["vince"] == 1 and not events.latest(5, kind="punched")


def test_punching_zombies_risks_a_bite(world):
    _zombie("vince")
    bitten = 0
    for r in range(7, 60):
        if outbreak.bite("vince", "rex", r, outbreak.PUNCH_BITE):
            bitten += 1
            break
    assert bitten == 1


def test_a_soldiers_shot_carries_no_bite(world):
    _zombie("vince", place="square")
    visitors.arrive("soldier", 3, "square")
    before = dict(outbreak.infected())
    assert troops.defend(visitors.all_(), 8)
    assert bodies.get("vince").is_dead and outbreak.infected() == before  # nobody bitten


def test_a_soldier_fires_until_the_place_is_clear(world):
    for slug in ("vince", "rex", "kodi"):
        _zombie(slug, place="park")
    for slug in ("vince", "rex", "kodi"):
        bodies.update(slug, place="park")
    visitors.arrive("soldier", 1, "park")
    troops.defend(visitors.all_(), 8)
    assert outbreak.zombies_at("park") == []
    assert all(bodies.get(slug).is_dead for slug in ("vince", "rex", "kodi"))


def test_soldiers_clear_the_place_they_land_at_before_they_go_anywhere(world):
    get_disaster_manager().send_aid("soldiers", 8)
    landed_at = visitors.all_()[0]["place"]
    _zombie("vince", place=landed_at)
    elsewhere = [b.slug for b in bodies.all_bodies() if b.slug != "vince"]
    for n, slug in enumerate(elsewhere):  # four busier places draw every soldier away
        bodies.update(slug, place=("market", "town_hall", "port", "park")[n % 4], status="awake")
    for _ in range(flights.LANDING + 1):
        get_disaster_manager().mission_tick(8)
    assert landed_at not in {v["place"] for v in visitors.all_()}  # they have left it
    assert bodies.get("vince").is_dead


def test_a_zombie_walks_toward_a_gunshot(world):
    _zombie("vince", place="park")
    events.append(8, "shot", actor="soldiers", place="market", text="Bang.")
    assert noise.heard("park", 8)[0][0] == "market"
    outbreak.on_round(8)
    assert bodies.get("vince").place == "market"


def test_a_whisper_draws_no_zombie(world):
    events.append(8, "whispered", actor="mira", place="market", text="psst")
    assert noise.heard("park", 8) == []


def test_a_zombie_goes_for_someone_still_at_its_place(world):
    _zombie("vince", place="graveyard")
    for body in bodies.at_place("graveyard"):
        if body.slug != "vince":
            bodies.update(body.slug, place="square")
    bodies.update("mira", place="graveyard")
    assert any(outbreak.attack(r) == ["mira"] for r in range(8, 40))


async def test_everyone_at_a_zombies_place_reacts_before_it_attacks(world, monkeypatch):
    _zombie("vince")
    for slug in ("mira", "kodi"):
        bodies.update(slug, place="park", status="awake")
    bodies.update("rex", place="park", status="asleep")
    order = []

    async def react(slug, kind, round_no, trigger):
        order.append((slug, kind, "ZOMBIE" in trigger[0]["text"]))

    monkeypatch.setattr(scheduler, "take_turn", react)
    monkeypatch.setattr(outbreak, "attack", lambda round_no: order.append("attack"))
    await scheduler._panic(8)
    assert order[-1] == "attack"
    assert {("mira", "reaction", True), ("kodi", "reaction", True), ("rex", "reaction", True)} <= {
        *order[:-1]
    }
    assert bodies.get("rex").status == "awake"  # nobody sleeps through it


async def test_a_villager_beside_a_zombie_is_told_to_flee_and_cannot_just_work(world):
    _zombie("vince")
    bodies.update("mira", place="park")
    assert "DANGER" in panic.danger("mira") and "flee" in panic.danger("mira")
    assert "work" in panic.banned("mira") and "flee" not in panic.banned("mira")
    bodies.update("mira", place="square")
    assert panic.danger("mira") is None and panic.banned("mira") == set()


async def test_the_watchmans_gun_puts_a_zombie_down_in_one_shot_without_a_bite(world):
    _zombie("vince")
    bodies.update("rex", place="park", status="awake", health=100)
    if panic.gun_of("rex") is None:
        custom_items.save("revolver", "Revolver", 50, "A gun.", {}, {"health": -100}, False, False)
        items.add("revolver", "rex")
    found = await _act(world, "rex", call("shoot_zombie"), round_no=7)
    assert [c["refused"] for c in found if c["name"] == "shoot_zombie"] == [0]
    assert bodies.get("vince").is_dead and "rex" not in outbreak.infected()


def test_mundane_tools_are_real_tools(world):
    assert panic.MUNDANE <= {d.name for d in registry.all_defs()}


def test_the_world_ends_when_only_zombies_remain(world):
    for body in bodies.all_bodies():
        if not agents.is_player(body.slug):
            bodies.update(body.slug, status="zombie")
    assert ending.check(30)
    assert "The dead walk the island" in ending.current()["reason"]


def test_the_overseer_cure_turns_everyone_back(world):
    _zombie("vince")
    outbreak.start("mira", 7)
    assert outbreak.cure_all(8) >= 2  # the turning zombie may have bitten a bystander too
    assert bodies.get("vince").status == "awake" and not outbreak.infected()
    assert not outbreak.zombies()
