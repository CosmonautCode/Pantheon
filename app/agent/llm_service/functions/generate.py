"""One model run: pinned key, rate-limited tool loop, reasoning and usage.

The key rotates between turns and fails over once to another key on HTTP 429. The run is retried
at most ``RATE_LIMIT_ATTEMPTS`` times only when the model streamed nothing yet: a run that
already called a tool is never repeated, so a world action cannot happen twice.
"""

from __future__ import annotations

import logging
from collections.abc import Sequence

from pydantic_ai import Tool
from pydantic_ai.exceptions import (
    AgentRunError,
    FallbackExceptionGroup,
    ModelAPIError,
    UserError,
)
from pydantic_ai.usage import UsageLimits

from app.agent.llm_service.errors import LlmGenerationError, LlmRateLimitedError
from app.agent.llm_service.functions import agent as llm_agent
from app.agent.llm_service.functions import client as llm_client
from app.agent.llm_service.functions import errors as llm_errors
from app.agent.llm_service.functions import history as llm_history
from app.agent.llm_service.functions import limiter as llm_limiter
from app.agent.llm_service.functions import pick as llm_pick
from app.agent.llm_service.functions import route as llm_route
from app.agent.llm_service.functions import settings as llm_settings
from app.agent.llm_service.functions import stats as llm_stats
from app.agent.llm_service.functions import stream as llm_stream
from app.agent.llm_service.models.generation import (
    DeltaCallback,
    GenerationRequest,
    GenerationResult,
)
from app.config import get_settings

__all__ = ["RATE_LIMIT_ATTEMPTS", "generate"]

logger = logging.getLogger(__name__)
RATE_LIMIT_ATTEMPTS = 3


def _prompt(request: GenerationRequest) -> str:
    return f"{request.context}\n\n{request.user_text}" if request.context else request.user_text


async def _run(agent, request, history, trace, on_event, priority, turn_key):
    with llm_limiter.priority_context(priority, turn_key):
        started = llm_stats.call_started()
        try:
            result = await agent.run(
                _prompt(request),
                message_history=history,
                instructions=request.instructions,
                model_settings=llm_settings.to_model_settings(request.sampling),
                event_stream_handler=llm_stream.make_handler(trace, on_event),
                deps=request.deps,
                retries=get_settings().LLM_MAX_RETRIES,
                usage_limits=UsageLimits(request_limit=request.request_limit),
            )
        except (ModelAPIError, FallbackExceptionGroup) as err:
            if isinstance(err, FallbackExceptionGroup):  # Hybrid: NVIDIA and local both failed
                err = err.exceptions[-1]
            mapped, state = llm_errors.map_provider_error(err)
            if state is not None:
                llm_client.set_state(state, str(err))
            llm_stats.call_finished(started, type(mapped).__name__)
            raise mapped from err
        except (AgentRunError, UserError) as err:
            llm_stats.call_finished(started, "LlmGenerationError")
            raise LlmGenerationError(f"{type(err).__name__}: {err}") from err
        usage = result.usage
        llm_stats.call_finished(
            started, tokens=(usage.input_tokens or 0) + (usage.output_tokens or 0)
        )
        return result


async def generate(
    request: GenerationRequest,
    tools: Sequence[Tool],
    *,
    on_event: DeltaCallback | None = None,
) -> GenerationResult:
    """One run. Raises an ``LlmError`` subclass on failure."""
    agent = llm_agent.get_agent(tuple(tools), request.model)
    history = llm_history.rebuild(request.history_json)
    attempts = RATE_LIMIT_ATTEMPTS if request.retry_rate_limit else 1
    priority = request.retry_rate_limit
    turn_key = llm_limiter.next_turn_key()
    for attempt in range(1, attempts + 1):
        trace = llm_stream.StreamTrace()
        try:
            result = await _run(agent, request, history, trace, on_event, priority, turn_key)
            break
        except LlmRateLimitedError:
            if attempt == attempts or trace.events:
                raise
            logger.warning("Rate limited; retrying model call (attempt %s)", attempt)
    if llm_route.using() == "nvidia":
        llm_client.set_state("ready")
    new_messages = result.new_messages()
    text, tagged_reasoning = llm_stream.split_think_tags(str(result.output))
    usage = result.usage
    return GenerationResult(
        output_text=text,
        history_json=llm_history.dump_turn(
            new_messages, sent=_prompt(request), keep=request.user_text
        ),
        prompt_tokens=usage.input_tokens or None,
        completion_tokens=usage.output_tokens or None,
        reasoning_text=llm_history.reasoning_of(new_messages) or tagged_reasoning,
        first_token_ms=trace.first_token_ms,
        model=llm_pick.label(),
    )
