"""Facade of the LLM domain."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from pydantic_ai import Tool

from app.agent.llm_service.errors import (
    LlmAuthError,
    LlmCancelled,
    LlmContextTooLong,
    LlmError,
    LlmGenerationError,
    LlmModelNotFoundError,
    LlmNotReady,
    LlmRateLimitedError,
    LlmTimeoutError,
    LlmUnavailableError,
)
from app.agent.llm_service.functions import agent as llm_agent
from app.agent.llm_service.functions import client as llm_client
from app.agent.llm_service.functions import generate as llm_generate
from app.agent.llm_service.functions import limiter as llm_limiter
from app.agent.llm_service.functions import provider_log as llm_provider_log
from app.agent.llm_service.functions import stats as llm_stats
from app.agent.llm_service.models import (
    DeltaCallback,
    GenerationRequest,
    GenerationResult,
    ModelState,
    Sampling,
)

__all__ = [
    "GenerationRequest",
    "GenerationResult",
    "LlmAuthError",
    "LlmCancelled",
    "LlmContextTooLong",
    "LlmError",
    "LlmGenerationError",
    "LlmManager",
    "LlmModelNotFoundError",
    "LlmNotReady",
    "LlmRateLimitedError",
    "LlmTimeoutError",
    "LlmUnavailableError",
    "ModelState",
    "Sampling",
]


class LlmManager:
    """Runs the model; stateless."""

    def configure(
        self,
        *,
        api_keys: Sequence[str],
        base_url: str,
        model: str,
        timeout: float,
        max_retries: int,
        max_concurrency: int,
        rpm: int,
        first_pause: float,
        max_backoff: float,
    ) -> None:
        normalized_keys = tuple(
            dict.fromkeys(key.strip() for key in api_keys if key and key.strip())
        )
        llm_client.configure(
            api_keys=normalized_keys, base_url=base_url, model=model, timeout=timeout,
            max_retries=max_retries,
        )  # fmt: skip
        llm_limiter.configure(
            max_concurrency=max_concurrency, rpm=rpm, first_pause=first_pause,
            max_backoff=max_backoff, key_count=len(normalized_keys),
        )  # fmt: skip
        # Cached agents hold the old client and its old keys: build them again on the new one.
        llm_agent.reset()

    async def generate(
        self,
        request: GenerationRequest,
        tools: Sequence[Tool] = (),
        *,
        on_event: DeltaCallback | None = None,
    ) -> GenerationResult:
        return await llm_generate.generate(request, tools, on_event=on_event)

    async def check(self) -> ModelState:
        return await llm_client.check()

    def state(self) -> ModelState:
        return llm_client.state()

    def usage(self) -> dict[str, Any]:
        return llm_limiter.usage()

    def stats(self) -> dict[str, Any]:
        return llm_stats.snapshot()

    def logs(self) -> list[dict[str, Any]]:
        """The provider's live log, newest first (rate limits, back-offs, HTTP 429)."""
        return llm_provider_log.recent()

    async def close(self) -> None:
        await llm_client.close()
