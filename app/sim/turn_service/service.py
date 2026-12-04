"""Facade of the turn domain: rounds, turns, the running clock."""

from __future__ import annotations

from app.agent.llm_service.service import Sampling
from app.foundation.common_service.models.tools import ToolDef
from app.sim.turn_service.functions import budgets as turn_budgets
from app.sim.turn_service.functions import clock_loop as turn_clock
from app.sim.turn_service.functions import extras as turn_extras
from app.sim.turn_service.functions import perceive as turn_perceive
from app.sim.turn_service.functions import pipeline as turn_pipeline
from app.sim.turn_service.functions import scheduler as turn_scheduler
from app.sim.turn_service.functions import tools as turn_tools
from app.sim.turn_service.models import TurnOutcome

__all__ = ["TurnManager", "TurnOutcome"]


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
        return await turn_pipeline.run_turn(slug, kind, round_no)

    def deliver(self) -> int:
        return turn_perceive.deliver_new()

    def add_round_hook(self, hook) -> None:
        turn_scheduler.add_round_hook(hook)

    def add_view_provider(self, **providers) -> None:
        turn_extras.add_provider(**providers)

    def start(self, default_speed: float) -> None:
        turn_clock.start(default_speed)

    async def stop(self) -> None:
        await turn_clock.stop()

    def step(self, rounds: int = 1) -> None:
        turn_clock.step(rounds)

    def wake(self) -> None:
        turn_clock.wake()

    def is_running(self) -> bool:
        return turn_clock.is_running()

    def tools(self) -> tuple[ToolDef, ...]:
        return turn_tools.TOOLS
