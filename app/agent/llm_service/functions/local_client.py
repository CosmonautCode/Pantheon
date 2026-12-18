"""The OpenAI-compatible client for the local engine (llama-server, plan 28).

No key, no rate limit: llama-server serves one request at a time and queues the rest.

Module-level state: one pooled ``AsyncOpenAI`` client and the local model's name.
"""

from __future__ import annotations

from openai import APIConnectionError, APIStatusError, APITimeoutError, AsyncOpenAI
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai_compatible import OpenAICompatibleProvider

from app.agent.llm_service.errors import LlmNotReady
from app.agent.llm_service.functions import chat_model as llm_chat_model

__all__ = ["PROVIDER_NAME", "build_model", "check", "close", "configure", "model_id", "ready",
           "reset"]  # fmt: skip

PROVIDER_NAME = "local"
PLACEHOLDER_KEY = "local"  # llama-server takes any key; the client needs one

_client: list[AsyncOpenAI | None] = [None]
_model: list[str | None] = [None]


def configure(base_url: str | None, model: str | None, timeout: float = 600.0) -> None:
    """``base_url`` None: no local engine is running."""
    _client[0] = None
    _model[0] = model
    if base_url and model:
        _client[0] = AsyncOpenAI(
            api_key=PLACEHOLDER_KEY, base_url=base_url, timeout=timeout, max_retries=1
        )


def reset() -> None:
    _client[0], _model[0] = None, None


def ready() -> bool:
    return _client[0] is not None


def model_id() -> str | None:
    return _model[0]


def build_model() -> OpenAIChatModel:
    if _client[0] is None or not _model[0]:
        raise LlmNotReady("the local model is not running")
    provider = OpenAICompatibleProvider(PROVIDER_NAME, openai_client=_client[0])
    return llm_chat_model.build(_model[0], provider)


async def check() -> str:
    """``ready`` or ``unreachable``. Never raises."""
    if _client[0] is None:
        return "unconfigured"
    try:
        await _client[0].models.list()
    except (APIConnectionError, APITimeoutError, APIStatusError):
        return "unreachable"
    return "ready"


async def close() -> None:
    if _client[0] is not None:
        await _client[0].close()
