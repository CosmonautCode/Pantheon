"""One agent turn, steps 1 to 10 of doc 03. Only step 5 uses the model."""

from __future__ import annotations

import json
import logging

from app.agent.llm_service import get_llm_manager
from app.agent.llm_service.service import GenerationRequest, LlmError, Sampling
from app.agent.tool_service import get_tool_manager
from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import FREE_REFUSALS, TurnRun
from app.foundation.database_service.repositories import bodies, journal, observations, turns
from app.foundation.events_service import get_event_hub
from app.mind.social_service import get_social_manager
from app.sim.ambition_service import get_ambition_manager
from app.sim.turn_service.functions import budgets, live, perceive, prompts, view
from app.sim.turn_service.models.turn import TurnOutcome
from app.world.disaster_service import get_disaster_manager
from app.world.governance_service import get_governance_manager
from app.world.map_service import get_map_manager

__all__ = ["configure", "run_turn"]

logger = logging.getLogger(__name__)
_sampling = Sampling()
_history_turns = 2


def configure(*, sampling: Sampling, history_turns: int) -> None:
    global _sampling, _history_turns
    _sampling, _history_turns = sampling, history_turns


def _finish_ok(run: TurnRun, prepared, result, composed) -> None:
    intention = run.intention or "carry on"
    bodies.update(run.slug, mood_word=run.mood, intention=intention)
    journal.add_todo(intention, run.round, kind="intention")
    if prepared.last_observation_id is not None:
        observations.mark_seen(prepared.last_observation_id)
    turns.finish(
        run.turn_id, status="done", mood=run.mood, intention=intention,
        instructions=composed.text, layers=json.dumps([v.model_dump() for v in composed.layers]),
        history_json=result.history_json, output_text=result.output_text,
        reasoning=result.reasoning_text, prompt_tokens=result.prompt_tokens,
        completion_tokens=result.completion_tokens,
    )  # fmt: skip


def _finish_cut(run: TurnRun, prepared, composed, err: Exception) -> None:
    """The budget was spent but the model kept asking: keep the turn, note the cut."""
    intention = run.intention or "carry on"
    bodies.update(run.slug, mood_word=run.mood, intention=intention)
    if prepared.last_observation_id is not None:
        observations.mark_seen(prepared.last_observation_id)
    turns.finish(run.turn_id, status="done", mood=run.mood, intention=intention,
                 instructions=composed.text, error=f"cut: {type(err).__name__}")  # fmt: skip


async def run_turn(slug: str, kind: str, round_no: int, trigger: list[dict] | None = None):
    """Run one turn for ``slug``. Never raises for model trouble: the outcome says so."""
    trigger = trigger or []
    if agents.is_player(slug):  # the user's own villager never gets a model turn (plan 27)
        return TurnOutcome(slug, kind, None, "skipped")
    hub = get_event_hub()
    with agents.use(slug):
        body = bodies.get(slug)
        if body is None or body.status not in ("awake", "detained"):
            return TurnOutcome(slug, kind, None, "skipped")
        calls, minutes = budgets.for_turn(kind, slug, round_no)
        run = TurnRun(slug=slug, round=round_no, turn_id=turns.start(round_no, kind), kind=kind,
                      calls_left=calls, minutes_left=minutes, place=body.place)  # fmt: skip
        prepared = view.prepare(run, trigger)
        social = get_social_manager()
        layers = await social.build_layers(
            where=prepared.where, who=prepared.who, who_slugs=prepared.who_slugs,
            tools=prepared.tools_text, recently=prepared.recently, laws=prepared.laws,
            extra_todo=prepared.todo, query=prepared.query, round_no=round_no,
            places=frozenset(p.key for p in get_map_manager().places()),
            office=[*(get_governance_manager().governor_briefing(slug) or []),
                    get_ambition_manager().line(slug)],
        )  # fmt: skip
        composed = social.compose(layers)
        shared, own = social.split(composed)
        request = GenerationRequest(
            user_text=prompts.opening(kind, round_no, trigger,
                                      get_disaster_manager().danger(slug)),
            instructions=shared, context=own,
            history_json=tuple(turns.history(_history_turns)), sampling=_sampling, deps=run,
            request_limit=calls + 3 + FREE_REFUSALS,  # refused calls are given back
            model=agents.profile(slug).model,
        )  # fmt: skip
        hub.publish("turn.started", agent=slug, kind=kind, turn_id=run.turn_id, round=round_no,
                    place=run.place)  # fmt: skip
        streamer = live.Streamer(slug, run.turn_id)
        tools = get_tool_manager().tools_for(prepared.view)
        run.offered = frozenset(tool.name for tool in tools)
        try:
            result = await get_llm_manager().generate(request, tools, on_event=streamer)
        except LlmError as err:
            streamer.flush()
            if run.ended or run.calls_left <= 0:  # the model kept going after its budget
                _finish_cut(run, prepared, composed, err)
                outcome = TurnOutcome(slug, kind, run.turn_id, "done", tuple(run.events))
                return _ended(hub, run, outcome)
            logger.warning("Turn of %s failed: %s", slug, err)
            turns.finish(run.turn_id, status="error", error=f"{type(err).__name__}: {err}",
                         instructions=composed.text)  # fmt: skip
            outcome = TurnOutcome(slug, kind, run.turn_id, "error", tuple(run.events), str(err))
        else:
            streamer.flush()
            _finish_ok(run, prepared, result, composed)
            outcome = TurnOutcome(slug, kind, run.turn_id, "done", tuple(run.events))
    return _ended(hub, run, outcome)


def _ended(hub, run: TurnRun, outcome: TurnOutcome) -> TurnOutcome:
    perceive.deliver_new()
    hub.publish("turn.ended", agent=run.slug, kind=run.kind, turn_id=run.turn_id,
                status=outcome.status, mood=run.mood, intention=run.intention)  # fmt: skip
    return outcome
