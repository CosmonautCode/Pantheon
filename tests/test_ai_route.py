"""Plan 28: the provider mode and the Hybrid breaker, and a run that falls back to the local
model when a NVIDIA request fails."""

from __future__ import annotations

import time

import httpx
import pytest
from pydantic_ai.exceptions import ModelHTTPError
from pydantic_ai.models.function import FunctionModel

from app.agent.llm_service import get_llm_manager
from app.agent.llm_service.functions import client as llm_client
from app.agent.llm_service.functions import local_client, provider_log
from app.agent.llm_service.functions import route as llm_route
from app.agent.llm_service.service import GenerationRequest


def _hybrid(limit=2, window=60.0, cooloff=30.0):
    llm_route.configure("hybrid", fail_limit=limit, window=window, cooloff=cooloff)


def test_hybrid_opens_after_the_fail_limit_inside_the_window():
    _hybrid(limit=3)
    llm_route.failed("HTTP 429")
    llm_route.failed("HTTP 429")
    assert llm_route.using() == "nvidia" and llm_route.allow_nvidia()
    llm_route.failed("HTTP 429")
    assert llm_route.using() == "local" and not llm_route.allow_nvidia()
    assert any("local model takes the requests" in line["text"] for line in provider_log.recent())


def test_old_failures_outside_the_window_do_not_count(monkeypatch):
    _hybrid(limit=2, window=10.0)
    now = [1000.0]
    monkeypatch.setattr(time, "time", lambda: now[0])
    llm_route.failed("a timeout")
    now[0] += 11
    llm_route.failed("a timeout")
    assert llm_route.snapshot()["breaker"] == "closed"


def test_after_the_cool_off_one_trial_goes_to_nvidia_and_a_success_closes(monkeypatch):
    _hybrid(limit=1, cooloff=30.0)
    now = [1000.0]
    monkeypatch.setattr(time, "time", lambda: now[0])
    llm_route.failed("HTTP 503")
    now[0] += 31
    assert llm_route.allow_nvidia()  # the trial
    assert not llm_route.allow_nvidia()  # only one trial at a time
    llm_route.succeeded()
    assert llm_route.snapshot()["breaker"] == "closed" and llm_route.using() == "nvidia"


def test_a_failed_trial_doubles_the_cool_off(monkeypatch):
    _hybrid(limit=1, cooloff=30.0)
    now = [1000.0]
    monkeypatch.setattr(time, "time", lambda: now[0])
    llm_route.failed("HTTP 429")
    now[0] += 31
    assert llm_route.allow_nvidia()
    llm_route.failed("HTTP 429")
    assert llm_route.snapshot()["cooloff_left"] == 60


def test_nvidia_mode_never_counts_failures():
    llm_route.configure("nvidia")
    for _ in range(10):
        llm_route.failed("HTTP 429")
    assert llm_route.using() == "nvidia" and llm_route.allow_nvidia()


def test_an_unknown_mode_is_refused():
    with pytest.raises(ValueError):
        llm_route.configure("cloud")


async def test_the_nvidia_transport_refuses_at_once_while_nvidia_cools_off():
    _hybrid(limit=1)
    llm_route.failed("HTTP 429")
    calls = []
    inner = httpx.MockTransport(lambda request: calls.append(request) or httpx.Response(200))
    transport = llm_client._RateLimitedTransport(["nvapi-a"], inner)
    reply = await transport.handle_async_request(httpx.Request("POST", "https://x/v1/chat"))
    assert reply.status_code == 503 and reply.headers["x-should-retry"] == "false"
    assert calls == []  # the keys were not used


async def test_hybrid_gives_a_failed_nvidia_request_to_the_local_model(monkeypatch):
    async def refused(messages, info):
        raise ModelHTTPError(429, "nvidia", "too many requests")
        yield ""  # an async generator, as a streamed model is

    async def local(messages, info):
        yield "from the local model"

    monkeypatch.setattr(
        llm_client, "build_model", lambda model=None: FunctionModel(stream_function=refused)
    )
    monkeypatch.setattr(local_client, "ready", lambda: True)
    monkeypatch.setattr(local_client, "build_model", lambda: FunctionModel(stream_function=local))
    _hybrid()
    result = await get_llm_manager().generate(
        GenerationRequest(user_text="hello", instructions="be brief", retry_rate_limit=False)
    )
    assert result.output_text == "from the local model"


async def test_local_mode_uses_only_the_local_model(monkeypatch):
    async def nvidia(messages, info):
        raise AssertionError("NVIDIA must not be asked")
        yield ""

    async def local(messages, info):
        yield "local only"

    monkeypatch.setattr(
        llm_client, "build_model", lambda model=None: FunctionModel(stream_function=nvidia)
    )
    monkeypatch.setattr(local_client, "build_model", lambda: FunctionModel(stream_function=local))
    llm_route.configure("local")
    result = await get_llm_manager().generate(
        GenerationRequest(user_text="hello", instructions="be brief", retry_rate_limit=False)
    )
    assert result.output_text == "local only"
