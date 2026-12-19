"""Facade of the turn domain: rounds, turns, the running clock."""

from __future__ import annotations

from typing import Any

from app.agent.llm_service.service import Sampling
from app.foundation.common_service.models.tools import ToolDef
from app.sim.turn_service.errors import NotYourTurn
from app.sim.turn_service.functions import alerts as turn_alerts
from app.sim.turn_service.functions import budgets as turn_budgets
from app.sim.turn_service.functions import clock_loop as turn_clock
from app.sim.turn_service.functions import ending as turn_ending
from app.sim.turn_service.functions import extras as turn_extras
from app.sim.turn_service.functions import lanes as turn_lanes
from app.sim.turn_service.functions import missions as turn_missions
from app.sim.turn_service.functions import perceive as turn_perceive
from app.sim.turn_service.functions import pipeline as turn_pipeline
from app.sim.turn_service.functions import player as turn_player
from app.sim.turn_service.functions import player_view as turn_player_view
from app.sim.turn_service.functions import scheduler as turn_scheduler
from app.sim.turn_service.functions import timelapse as turn_timelapse
from app.sim.turn_service.functions import tools as turn_tools
from app.sim.turn_service.models import TurnOutcome

__all__ = ["NotYourTurn", "TurnManager", "TurnOutcome"]


class TurnManager:
    """Runs the village; stateless."""

    def configure(
        self, *, sampling: Sampling, history_turns: int, regular_calls: int, reaction_calls: int
    ) -> None:
        turn_pipeline.configure(sampling=sampling, history_turns=history_turns)
        turn_budgets.configure(regular_calls=regular_calls, reaction_calls=reaction_calls)

    async def run_round(self) -> list[TurnOutcome]:
        return await turn_scheduler.run_round()

    async def run_turn(self, slug: str, kind: str, round_no: int) -> TurnOutcome:
        return await turn_scheduler.take_turn(slug, kind, round_no)

    def deliver(self) -> int:
        return turn_perceive.deliver_new()

    def alert(self, slug: str, text: str) -> None:
        """``slug`` must act on this now: a reaction turn before every turn still waiting."""
        turn_alerts.add(slug, text)
        turn_lanes.wake()
        turn_clock.nudge()

    def add_round_hook(self, hook) -> None:
        turn_scheduler.add_round_hook(hook)

    def add_after_hook(self, hook) -> None:
        turn_scheduler.add_after_hook(hook)

    def add_view_provider(self, **providers) -> None:
        turn_extras.add_provider(**providers)

    def start(self, default_speed: float) -> None:
        turn_clock.start(default_speed)
        turn_missions.start()  # doc 35: the Mainland's helicopters work in real time

    async def stop(self) -> None:
        await turn_timelapse.stop()
        await turn_missions.stop()
        await turn_clock.stop()
        turn_alerts.reset()

    def step(self, rounds: int = 1) -> None:
        turn_clock.step(rounds)

    def wake(self) -> None:
        turn_clock.wake()
        turn_lanes.wake()

    # --- Round mode (plan 31) ----------------------------------------------------------

    def set_lane_cap(self, source) -> None:
        turn_lanes.set_cap_source(source)

    def hold_lanes(self) -> None:
        turn_lanes.hold()

    def release_lanes(self) -> None:
        turn_lanes.release()

    async def lanes_idle(self) -> None:
        await turn_lanes.idle()

    def acting(self) -> int:
        return turn_lanes.running()

    # --- The end of a world (doc 34) ------------------------------------------------------

    def ending(self) -> dict[str, Any] | None:
        return turn_ending.current()

    def check_ending(self, round_no: int) -> bool:
        ended = turn_ending.check(round_no)
        if ended:
            turn_clock.nudge()  # the clock says so now, not at the next hour
        return ended

    def run_on(self) -> None:
        """Let the ended, empty island run on: the hours pass, with no turns."""
        turn_ending.carry_on()
        turn_clock.wake()

    def deserted(self) -> bool:
        return turn_ending.deserted()

    def clear_ending(self) -> None:
        turn_ending.clear()
        turn_clock.wake()

    def is_running(self) -> bool:
        return turn_clock.is_running()

    def tools(self) -> tuple[ToolDef, ...]:
        return turn_tools.TOOLS

    # --- The user's own villager (plan 27) ---------------------------------------------

    def configure_player(self, *, turn_seconds: float, reply_seconds: float) -> None:
        turn_player.configure(turn_seconds=turn_seconds, reply_seconds=reply_seconds)

    def player_turn(self) -> dict[str, Any] | None:
        return turn_player.active()

    def player_view(self) -> dict[str, Any]:
        return turn_player_view.hud()

    async def player_act(self, tool: str, args: dict[str, Any]) -> str:
        return await turn_player.act(tool, args)

    def player_end(self, mood: str | None = None, intention: str | None = None) -> None:
        turn_player.end(mood, intention)

    # --- Watch the island (doc 35) ------------------------------------------------------

    def timelapse_start(self) -> bool:
        return turn_timelapse.start()

    async def timelapse_stop(self) -> None:
        await turn_timelapse.stop()

    def timelapse_running(self) -> bool:
        return turn_timelapse.running()
