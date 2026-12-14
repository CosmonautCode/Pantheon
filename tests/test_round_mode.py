"""Plan 31: round mode. Turn mode plays one turn at a time; dynamic mode plays turns at
different places at the same time, and turns at one place one at a time."""

from __future__ import annotations

import asyncio

import pytest

from app.foundation.common_service import walks
from app.foundation.database_service.repositories import bodies
from app.foundation.events_service import get_event_hub
from app.foundation.sim_settings_service import get_sim_settings_manager
from app.sim.turn_service import get_turn_manager
from app.sim.turn_service.functions import lanes
from tests.fakes import call

END = [call("end_turn", mood="fine", intention="carry on")]


def _mode(mode: str) -> None:
    get_sim_settings_manager().set_values({"TURN_MODE": mode})


def _place(**where: str) -> list[str]:
    """Put villagers at places; everyone else asleep. Returns the slugs in the given order."""
    assert set(where) <= {b.slug for b in bodies.all_bodies()}
    for body in bodies.all_bodies():
        if body.slug not in where:
            bodies.update(body.slug, status="asleep")
    for slug, place in where.items():
        bodies.update(slug, place=place, status="awake")
    return list(where)


class Recorder:
    """A fake ``play``: each job takes ``seconds``; records starts, ends and overlap."""

    def __init__(self, seconds: float = 0.05, follow=None, during=None) -> None:
        self.log: list[tuple[str, str]] = []
        self.now, self.most = 0, 0
        self.seconds, self.follow, self.during = seconds, follow, during

    async def __call__(self, job: lanes.Job):
        who = job.slug or f"talk@{job.place}"
        self.log.append(("start", who))
        self.now += 1
        self.most = max(self.most, self.now)
        if self.during:
            await self.during(job)
        await asyncio.sleep(self.seconds)
        self.now -= 1
        self.log.append(("end", who))
        return [], (self.follow(job) if self.follow else [])


def _starts(log: list[tuple[str, str]]) -> list[str]:
    return [who for what, who in log if what == "start"]


async def test_dynamic_mode_plays_turns_at_two_places_at_the_same_time(world):
    _mode("dynamic")
    slugs = _place(mira="cafe", jonas="tavern")
    play = Recorder()
    await lanes.run(slugs, play)
    assert play.most == 2
    assert play.log[:2] == [("start", "mira"), ("start", "jonas")]


async def test_villagers_at_one_place_act_one_at_a_time_in_order(world):
    _mode("dynamic")
    slugs = _place(mira="cafe", jonas="cafe", tilly="cafe", rex="tavern")
    play = Recorder()
    await lanes.run(slugs, play)
    cafe = [w for w in _starts(play.log) if w != "rex"]
    assert cafe == ["mira", "jonas", "tilly"]
    assert play.most == 2  # the cafe one at a time, the tavern beside it


async def test_turn_mode_plays_one_turn_at_a_time_with_follow_ups_first(world):
    _mode("turns")
    slugs = _place(mira="cafe", jonas="tavern")

    def follow(job: lanes.Job) -> list[lanes.Job]:
        return [lanes.Job("jonas", "reaction")] if job.slug == "mira" and job.kind == "regular" \
            else []  # fmt: skip

    play = Recorder(seconds=0.01, follow=follow)
    await lanes.run(slugs, play)
    assert play.most == 1
    assert _starts(play.log) == ["mira", "jonas", "jonas"]  # the reaction before the next turn


async def test_the_lane_cap_limits_the_turns_that_run_at_once(world):
    _mode("dynamic")
    lanes.set_cap_source(lambda: 2)
    slugs = _place(mira="cafe", jonas="tavern", tilly="market", rex="farm")
    play = Recorder()
    await lanes.run(slugs, play)
    assert play.most == 2


async def test_a_walk_into_a_busy_place_waits_until_it_is_free(world):
    _mode("dynamic")
    slugs = _place(jonas="tavern", mira="cafe")
    crossed: list[str] = []

    async def during(job: lanes.Job) -> None:
        if job.slug == "mira":
            await walks.cross("mira", "cafe", "tavern")
            crossed.append("mira")
            bodies.update("mira", place="tavern")

    play = Recorder(seconds=0.05, during=during)
    await lanes.run(slugs, play)
    assert play.log.index(("end", "jonas")) < len(play.log)
    assert crossed == ["mira"]
    # Mira reached the tavern only after Jonas ended there.
    assert play.log.index(("end", "jonas")) < play.log.index(("end", "mira"))


async def test_two_villagers_walking_past_each_other_do_not_deadlock(world):
    _mode("dynamic")
    slugs = _place(mira="cafe", jonas="tavern")
    other = {"mira": ("cafe", "tavern"), "jonas": ("tavern", "cafe")}

    async def during(job: lanes.Job) -> None:
        origin, target = other[job.slug]
        await walks.cross(job.slug, origin, target)
        bodies.update(job.slug, place=target)

    await asyncio.wait_for(lanes.run(slugs, Recorder(during=during)), timeout=5)


async def test_a_switch_to_dynamic_mid_round_starts_the_free_places_at_once(world):
    _mode("turns")
    slugs = _place(mira="cafe", jonas="tavern", tilly="market")

    async def during(job: lanes.Job) -> None:
        if job.slug == "mira":
            _mode("dynamic")
            get_turn_manager().wake()

    play = Recorder(seconds=0.05, during=during)
    await lanes.run(slugs, play)
    assert play.most == 3
    assert play.log[:3] == [("start", "mira"), ("start", "jonas"), ("start", "tilly")]


async def test_a_switch_to_turns_mid_round_lets_running_turns_finish_first(world):
    _mode("dynamic")
    slugs = _place(mira="cafe", jonas="tavern", tilly="market", rex="cafe", bram="tavern")

    async def during(job: lanes.Job) -> None:
        if job.slug == "mira":
            _mode("turns")

    play = Recorder(seconds=0.05, during=during)
    await lanes.run(slugs, play)
    first = play.log[:6]
    assert sorted(first) == sorted(
        [("start", "mira"), ("start", "jonas"), ("start", "tilly"),
         ("end", "mira"), ("end", "jonas"), ("end", "tilly")]
    )  # fmt: skip
    rest = play.log[6:]
    assert rest == [("start", "rex"), ("end", "rex"), ("start", "bram"), ("end", "bram")]


async def test_a_held_runner_starts_nothing_until_it_is_released(world):
    _mode("dynamic")
    slugs = _place(mira="cafe", jonas="tavern")
    lanes.hold()
    play = Recorder(seconds=0.01)
    task = asyncio.create_task(lanes.run(slugs, play))
    await asyncio.sleep(0.05)
    assert play.log == []
    lanes.release()
    await asyncio.wait_for(task, timeout=5)
    assert _starts(play.log) == ["mira", "jonas"]


async def test_a_failed_turn_ends_the_round_and_stops_the_other_lanes(world):
    _mode("dynamic")
    slugs = _place(mira="cafe", jonas="tavern")

    async def during(job: lanes.Job) -> None:
        if job.slug == "mira":
            raise RuntimeError("broken turn")

    with pytest.raises(RuntimeError, match="broken turn"):
        await lanes.run(slugs, Recorder(seconds=0.2, during=during))
    assert lanes.running() == 0


async def test_dynamic_round_gives_every_awake_villager_a_turn(world):
    _mode("dynamic")
    _place(mira="cafe", jonas="tavern", tilly="market")
    for slug in ("mira", "jonas", "tilly"):
        world.script[slug] = [END]
    outcomes = await get_turn_manager().run_round()
    assert sorted(o.slug for o in outcomes if o.kind == "regular") == ["jonas", "mira", "tilly"]


async def test_a_dynamic_conversation_plays_at_its_place(world):
    _mode("dynamic")
    _place(mira="cafe", jonas="cafe", tilly="market")
    world.script["mira"] = [
        [call("start_conversation", villager="Jonas", topic="the harvest")], END,
    ]  # fmt: skip
    world.script["jonas"] = [[call("accept_conversation")], END]
    for slug, other in (("mira", "Jonas"), ("jonas", "Mira")):
        for n in range(4):
            world.script[slug] += [[call("say_to", villager=other, text=f"line {n}")], END]
    world.script["tilly"] = [END]
    outcomes = await get_turn_manager().run_round()
    assert sum(o.kind == "conversation" for o in outcomes) >= 2


async def test_a_walker_waiting_outside_a_busy_place_gives_its_lane_to_another_place(world):
    _mode("dynamic")
    lanes.set_cap_source(lambda: 2)
    slugs = _place(rex="cafe", mira="tavern", jonas="farm")

    async def during(job: lanes.Job) -> None:
        if job.slug == "rex":
            await asyncio.sleep(0.3)  # a long turn at the cafe
        if job.slug == "mira":
            await walks.cross("mira", "tavern", "cafe")
            bodies.update("mira", place="cafe")

    play = Recorder(seconds=0.02, during=during)
    await asyncio.wait_for(lanes.run(slugs, play), timeout=5)
    # Jonas started while Mira waited at the cafe door, before Rex left the cafe.
    assert play.log.index(("start", "jonas")) < play.log.index(("end", "rex"))
    assert play.log.index(("end", "rex")) < play.log.index(("end", "mira"))


async def test_the_page_hears_when_a_walker_waits_at_a_busy_door_and_when_it_goes_in(world):
    """The page counts a waiting walker apart from the villagers who think (plan 31)."""
    _mode("dynamic")
    lanes.set_cap_source(lambda: 2)
    slugs = _place(rex="cafe", mira="tavern")
    heard: list[tuple[str, str, str]] = []

    async def listen() -> None:
        async for message in get_event_hub().subscribe():
            if message["type"].startswith("walk."):
                heard.append((message["type"], message["agent"], message["place"]))

    async def during(job: lanes.Job) -> None:
        if job.slug == "rex":
            await asyncio.sleep(0.2)  # a long turn at the cafe
        if job.slug == "mira":
            await walks.cross("mira", "tavern", "cafe")
            bodies.update("mira", place="cafe")

    listener = asyncio.create_task(listen())
    await asyncio.sleep(0)
    await asyncio.wait_for(lanes.run(slugs, Recorder(seconds=0.02, during=during)), timeout=5)
    await asyncio.sleep(0)
    listener.cancel()
    assert heard == [("walk.waiting", "mira", "cafe"), ("walk.resumed", "mira", "cafe")]
