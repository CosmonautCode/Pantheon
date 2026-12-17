"""Doc 35: a villager boards up their own home. Nobody gets in or out, no zombie reaches them, and
they take the boards down when they choose to leave."""

from __future__ import annotations

from app.foundation.common_service import agents
from app.foundation.database_service.repositories import bodies, turns
from app.sim.turn_service import get_turn_manager
from app.world.disaster_service.functions import outbreak
from app.world.map_service import get_map_manager
from app.world.village_service import get_village_manager
from tests.fakes import call

END = [call("end_turn", mood="fine", intention="carry on")]


async def _act(world, slug: str, *parts, kind: str = "regular") -> list[dict]:
    world.script[slug] = [list(parts), END]
    outcome = await get_turn_manager().run_turn(slug, kind, 7)
    with agents.use(slug):
        return turns.calls_of(outcome.turn_id)


def _home(slug: str = "mira") -> str:
    home = bodies.get(slug).home_place
    bodies.update(slug, place=home, status="awake")
    return home


async def test_a_boarded_home_keeps_its_villager_in_until_they_unboard_it(world):
    home = _home()
    found = await _act(world, "mira", call("board_up_home"), call("go_to", place="square"))
    assert [c["refused"] for c in found[:2]] == [0, 1]
    assert get_map_manager().boarded(home) and bodies.get("mira").place == home
    found = await _act(world, "mira", call("unboard_home"), call("go_to", place="square"))
    assert [c["refused"] for c in found[:2]] == [0, 0]
    assert bodies.get("mira").place == "square" and not get_map_manager().boarded(home)


async def test_boarding_up_works_in_the_moment_a_zombie_is_seen(world):
    home = _home()
    found = await _act(world, "mira", call("board_up_home"), kind="reaction")
    assert found[0]["refused"] == 0 and get_map_manager().boarded(home)


async def test_nobody_boards_up_away_from_home(world):
    bodies.update("mira", place="square", status="awake")
    await _act(world, "mira", call("board_up_home"))
    assert not get_map_manager().boarded("square")


async def test_nobody_walks_into_a_boarded_home(world):
    get_map_manager().board(_home(), 7)
    bodies.update("kodi", place="square", status="awake")
    found = await _act(world, "kodi", call("go_to", place=bodies.get("mira").home_place))
    assert found[0]["refused"] == 1 and bodies.get("kodi").place == "square"


def test_zombies_never_enter_a_boarded_home(world):
    home = _home()
    get_map_manager().board(home, 7)
    outbreak.start("vince", 0)
    outbreak.on_round(outbreak.TURN)
    bodies.update("vince", place="square")
    for body in bodies.all_bodies():  # the only living villager left is behind the boards
        if body.slug not in ("mira", "vince"):
            bodies.update(body.slug, status="away")
    for round_no in range(8, 20):
        outbreak.on_round(round_no)
        assert outbreak.attack(round_no) == []
    assert bodies.get("vince").place != home and "mira" not in outbreak.infected()


def test_boards_come_down_when_nobody_lives_behind_them(world):
    home = _home()
    get_map_manager().board(home, 7)
    assert get_map_manager().tidy_boards() == []
    bodies.update("mira", place="square")
    if not bodies.at_place(home):
        assert get_map_manager().tidy_boards() == [home]


def test_the_map_shows_the_boards(world):
    home = _home()
    get_map_manager().board(home, 7)
    states = get_village_manager().snapshot(include_map=False)["place_states"]
    assert states[home]["boarded"] and not states["library"]["boarded"]
