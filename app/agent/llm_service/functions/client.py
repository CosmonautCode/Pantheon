"""The OpenAI-compatible client for the online provider (NVIDIA or another, plan 41).

Module-level state: one pooled ``AsyncOpenAI`` client (timeout and retries
built in), the model id, and the last known provider state.
"""

from __future__ import annotations

import email.utils
import logging
import math
import time
from collections.abc import Sequence

import httpx
from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AsyncOpenAI,
    AuthenticationError,
    PermissionDeniedError,
    RateLimitError,
)
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai_compatible import OpenAICompatibleProvider

from app.agent.llm_service.errors import LlmNotReady
from app.agent.llm_service.functions import chat_model as llm_chat_model
from app.agent.llm_service.functions import limiter as llm_limiter
from app.agent.llm_service.functions import provider_log, request_shape
from app.agent.llm_service.functions import route as llm_route
from app.agent.llm_service.models.generation import ModelState
from app.foundation.common_service.clock import now_ms

__all__ = [
    "PROVIDER_NAME",
    "build_model",
    "check",
    "close",
    "configure",
    "model_id",
    "reset",
    "set_state",
    "state",
]

PROVIDER_NAME = "nvidia"
logger = logging.getLogger(__name__)
MAX_RETRY_WAIT_SECONDS = llm_limiter.MAX_RETRY_WAIT_SECONDS

_client: AsyncOpenAI | None = None
_model_id = "unconfigured"
_state = ModelState(state="unconfigured", model="unconfigured")


def _cap_retry_after(response: httpx.Response) -> None:
    for header, divisor in (("retry-after-ms", 1000), ("retry-after", 1)):
        value = response.headers.get(header)
        if value is None:
            continue
        try:
            delay = float(value) / divisor
        except ValueError:
            if header != "retry-after":
                continue
            try:
                date = email.utils.parsedate_tz(value)
                if date is None:
                    continue
                delay = email.utils.mktime_tz(date) - time.time()
            except (TypeError, ValueError, OverflowError, OSError):
                continue
        if math.isfinite(delay):
            delay = min(max(delay, 0.0), MAX_RETRY_WAIT_SECONDS)
            response.headers[header] = str(delay * divisor)


class _RateLimitedTransport(httpx.AsyncBaseTransport):
    def __init__(
        self, api_keys: Sequence[str], transport: httpx.AsyncBaseTransport | None = None,
        profile: dict | None = None,
    ) -> None:
        self._api_keys = tuple(api_keys)
        self._profile = profile or {}
        self._transport = transport if transport is not None else httpx.AsyncHTTPTransport()

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        if not llm_route.allow_nvidia():  # Hybrid: NVIDIA cools off, the local model answers
            return httpx.Response(503, headers={"x-should-retry": "false"}, request=request,
                                  json={"error": {"message": "NVIDIA is cooling off"}})  # fmt: skip
        key_index = llm_limiter.current_key_index()
        async with llm_limiter.slot(priority=llm_limiter.current_priority(), key_index=key_index):
            # A transport made before the keys changed may hold fewer keys than the limiter.
            api_key = self._api_keys[key_index % len(self._api_keys)]
            request = request_shape.shape(request, self._profile)
            if api_key:
                request.headers["Authorization"] = f"Bearer {api_key}"
            else:  # a server on this computer (Ollama, LM Studio) takes no key
                request.headers.pop("Authorization", None)
            try:
                response = await self._transport.handle_async_request(request)
            except httpx.TimeoutException:
                llm_route.failed("a timeout")
                raise
            if response.status_code == 429 or response.status_code >= 500:
                llm_route.failed(f"HTTP {response.status_code}")
            if response.status_code == 429:
                _cap_retry_after(response)
                llm_limiter.backoff(key_index)
                fallback_index = llm_limiter.failover_on_429()
                rate_headers = {
                    name: value
                    for name, value in response.headers.items()
                    if name.lower() == "retry-after" or "ratelimit" in name.lower()
                }
                route = (
                    f"failing over to key slot {fallback_index + 1}"
                    if fallback_index != key_index
                    else "no unused key remains for this turn"
                )
                logger.warning(
                    "NVIDIA returned HTTP 429 for key slot %s/%s; %s; rate headers: %s",
                    key_index + 1,
                    len(self._api_keys),
                    route,
                    rate_headers or "none",
                )
                provider_log.add(
                    "http_429",
                    f"HTTP 429 (too many requests) on key slot {key_index + 1} of "
                    f"{len(self._api_keys)}: {route}.",
                )
            elif response.is_success:
                llm_limiter.recovered(key_index)
                llm_route.succeeded()
                logger.debug(
                    "NVIDIA request succeeded with key slot %s/%s",
                    key_index + 1,
                    len(self._api_keys),
                )
            return response

    async def aclose(self) -> None:
        await self._transport.aclose()


def configure(
    *, api_keys: Sequence[str], base_url: str, model: str, timeout: float, max_retries: int,
    profile: dict | None = None, keyless: bool = False,
) -> None:
    """``keyless``: the provider takes no key (one slot, no Authorization header)."""
    global _client, _model_id, _state
    _model_id = model
    api_keys = tuple(dict.fromkeys(key.strip() for key in api_keys if key and key.strip()))
    if not api_keys and keyless:
        api_keys = ("",)
    if not api_keys or not base_url or not model:
        detail = "no API key" if not api_keys else "no address" if not base_url else "no model"
        _client, _state = None, ModelState(state="unconfigured", model=model, detail=detail)
        return
    transport = _RateLimitedTransport(api_keys, profile=profile)
    _client = AsyncOpenAI(
        api_key=api_keys[0] or "none",
        base_url=base_url,
        timeout=timeout,
        max_retries=max_retries,
        http_client=httpx.AsyncClient(transport=transport),
    )
    _state = ModelState(state="unknown", model=model)


def reset() -> None:
    """Forget the client without closing it (tests)."""
    global _client, _model_id, _state
    _client, _model_id = None, "unconfigured"
    _state = ModelState(state="unconfigured", model="unconfigured")


async def close() -> None:
    if _client is not None:
        await _client.close()


def model_id() -> str:
    return _model_id


def state() -> ModelState:
    return _state


def set_state(name: str, detail: str | None = None) -> ModelState:
    global _state
    _state = ModelState(state=name, model=_model_id, detail=detail, checked_at=now_ms())
    return _state


def build_model(model: str | None = None) -> OpenAIChatModel:
    """The configured model, or ``model`` on the same endpoint (one villager's own, D3)."""
    if _client is None:
        raise LlmNotReady(f"LLM provider is {_state.state}: {_state.detail or 'not configured'}")
    provider = OpenAICompatibleProvider(PROVIDER_NAME, openai_client=_client)
    return llm_chat_model.build(model or _model_id, provider)


async def check() -> ModelState:
    """List the provider's models and record whether ours is served. Never raises."""
    if _client is None:
        return _state
    try:
        with llm_limiter.priority_context(False, llm_limiter.next_turn_key()):
            page = await _client.models.list()
    except (AuthenticationError, PermissionDeniedError) as err:
        return set_state("auth_failed", err.message)
    except RateLimitError as err:
        return set_state("rate_limited", err.message)
    except (APIConnectionError, APITimeoutError) as err:
        return set_state("unreachable", str(err))
    except APIStatusError as err:
        return set_state("unreachable", f"HTTP {err.status_code}: {err.message}")
    served = {model.id for model in page.data}
    if _model_id not in served:
        return set_state("model_missing", f"{_model_id} is not in the provider's model list")
    return set_state("ready")
