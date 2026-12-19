"""Plan 39, feature 15: a quiet village gets a spark and a suffering one relief, by rules and the
seed, and the log says why."""

from __future__ import annotations

import random

import pytest

from app import defaults
from app.fleet.runtime_service.functions import numbers
from app.foundation.database_service.repositories import (
    bodies,
    events,
    public,
    rumours,
    world_state,
)
from app.foundation.sim_settings_service import get_sim_settings_manager
from app.sim.narrator_service import get_narrator_manager
from app.sim.narrator_service.functions import director, news, sparks, tension
from app.world.economy_service import get_economy_manager
from app.world.gathering_service import get_gathering_manager
from app.world.village_service import get_village_manager


@pytest.fixture(autouse=True)
def _factory_settings(world):
    for body in bodies.living():
        bodies.update(body.slug, status="awake", fullness=80)
    yield
    get_sim_settings_manager().reset()


def _set(level: str) -> None:
    get_sim_settings_manager().set_values({"DIRECTOR": level})


def _acts() -> list[dict]:
    return events.latest(100, kind="director")


def _days(hours: int) -> None:
    for round_no in range(1, hours):
        world_state.set_value("round", round_no)
        director.on_round(round_no)


def test_on_natural_no_day_passes_without_news(world):
    _days(120)
    rounds = [0, *sorted({e["round"] for e in events.since(0, news.BIG)}), 120]
    assert max(b - a for a, b in zip(rounds, rounds[1:], strict=False)) <= 24
    assert len({e["data"]["act"] for e in _acts()}) >= 3


def test_every_act_says_why_and_no_villager_sees_it(world):
    _days(40)
    act = _acts()[0]
    assert act["text"].startswith("The Story Director: quiet for 12 hours, so ")
    assert not act["public"] and act["target"] is None and act["place"] is None


def test_off_means_off(world):
    _set("off")
    _days(80)
    assert _acts() == [] and events.last_round_of(news.BIG) is None


@pytest.mark.parametrize(("level", "first"), [("calm", 26), ("natural", 12), ("dramatic", 5)])
def test_the_setting_is_how_soon_it_acts(world, level, first):
    _set(level)
    _days(60)
    assert _acts()[0]["round"] == first


def test_the_same_state_and_seed_give_the_same_spark(world):
    acts = tuple(sparks.Act(key, 1, lambda _rng, _round, key=key: key) for key in "abcdefgh")
    picked = []
    for _ in range(2):
        state = director._state()
        assert director._play(acts, state, 12, "quiet")
        picked += state["played"]
    assert picked[0] == picked[1]


def test_hard_times_bring_relief_and_not_more_trouble(world):
    for body in bodies.living():
        bodies.update(body.slug, sick=True, fullness=10)
    for n in range(4):
        events.append(1, "died", text=f"{n}")
    assert tension.now(1) >= 75
    for round_no in range(1, 16):
        if round_no > 1:
            events.append(round_no, "killed", text="x")
        director.on_round(round_no)
    acts = _acts()
    assert len(acts) == 1 and acts[0]["data"]["act"] in {a.key for a in sparks.RELIEF}


def _play(key: str, round_no: int = 12) -> str | None:
    act = next(a for a in (*sparks.SPARKS, *sparks.RELIEF) if a.key == key)
    return act.play(random.Random(1), round_no)


def test_a_lost_wallet_makes_no_money(world):
    bodies.update("hugo", credits=60)
    before = sum(b.credits for b in bodies.living())
    assert "lost" in _play("wallet")
    assert sum(b.credits for b in bodies.living()) == before
    both = events.latest(2)
    assert all(not e["public"] for e in both) and len({e["target"] for e in both}) == 2


def test_a_trader_raises_one_price_for_a_day_only(world):
    village = get_village_manager()
    assert _play("trader")
    assert list(village.price_factors().values()) == [1.5]
    sparks.end_trades(35)
    assert village.price_factors()
    sparks.end_trades(36)
    assert village.price_factors() == {}


def test_a_leaked_secret_reaches_one_more_person(world):
    assert _play("secret") is None  # there is none
    found = rumours.add("agnes", "Agnes stole parts.", "t", 10, trait="honest", sign=-1,
                        weight=25, secret=True)  # fmt: skip
    rumours.add_hop(found, "agnes", 10)
    assert _play("secret") and len(rumours.learnt(found)) == 2
    assert events.latest(1, kind="secret_found")


def test_aid_goes_only_to_a_poor_treasury(world):
    assert _play("aid") is None
    world_state.set_value("treasury", 20)
    assert _play("aid") and get_economy_manager().treasury() == 170


@pytest.mark.parametrize("key", [a.key for a in (*sparks.SPARKS, *sparks.RELIEF)])
def test_every_act_can_be_played_or_declines(world, key):
    bodies.update("rosa", sick=True)
    assert _play(key) is None or isinstance(_play(key, 300), str | None)


async def test_a_contest_has_a_winner(world):
    assert _play("contest")
    event = public.events_planned()[0]
    for body in bodies.living():
        bodies.update(body.slug, fullness=80, energy=80)
    scene = get_gathering_manager().starting(event["round"], set())[0]
    await get_gathering_manager().hold(scene, event["round"])
    assert " wins" in events.latest(1)[0]["text"]


def test_an_older_save_gets_the_calm_director(world):
    world_state.set_value("numbers", "doc35")
    assert numbers.pin(populated=True) == ["DIRECTOR"] and defaults.DIRECTOR == "calm"


def test_the_desk_can_see_the_mood_of_the_story(world):
    _days(14)
    found = get_narrator_manager().mood_of_the_story(13)
    assert found["setting"] == "natural" and found["played"] and 0 <= found["tension"] <= 100
