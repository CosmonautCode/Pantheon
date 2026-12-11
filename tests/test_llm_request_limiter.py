from __future__ import annotations

import asyncio
import logging

import httpx
import pytest
from openai import AsyncOpenAI

from app.agent.llm_service import get_llm_manager
from app.agent.llm_service.functions import agent as llm_agent
from app.agent.llm_service.functions import client as llm_client
from app.agent.llm_service.functions import generate as llm_generate
from app.agent.llm_service.functions import limiter as llm_limiter
from app.agent.llm_service.functions import provider_log
from app.agent.llm_service.models.generation import GenerationRequest


@pytest.mark.asyncio
async def test_keys_rotate_per_turn_and_fail_over_on_429() -> None:
    calls = 0
    auth_headers = []

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        auth_headers.append(request.headers["authorization"])
        if calls == 1:
            return httpx.Response(
                429,
                headers={"retry-after": "0"},
                json={"error": {"message": "slow down", "type": "rate_limit_error"}},
                request=request,
            )
        return httpx.Response(
            200,
            json={
                "id": "completion",
                "object": "chat.completion",
                "created": 0,
                "model": "test-model",
                "choices": [
                    {
                        "index": 0,
                        "message": {"role": "assistant", "content": "ok"},
                        "finish_reason": "stop",
                    }
                ],
            },
            request=request,
        )

    llm_limiter.configure(max_concurrency=4, rpm=100_000, first_pause=0, key_count=2)
    transport = llm_client._RateLimitedTransport(("key-a", "key-b"), httpx.MockTransport(handler))
    async with AsyncOpenAI(
        api_key="test-key",
        base_url="https://nvidia.test/v1",
        max_retries=1,
        http_client=httpx.AsyncClient(transport=transport),
    ) as client:
        turn_key = llm_limiter.next_turn_key()
        with llm_limiter.priority_context(True, turn_key):
            await client.chat.completions.create(
                model="test-model", messages=[{"role": "user", "content": "hello"}]
            )
            await client.chat.completions.create(
                model="test-model", messages=[{"role": "user", "content": "again"}]
            )
        turn_key = llm_limiter.next_turn_key()
        with llm_limiter.priority_context(True, turn_key):
            await client.chat.completions.create(
                model="test-model", messages=[{"role": "user", "content": "next turn"}]
            )

    assert calls == 4
    assert auth_headers == ["Bearer key-a", "Bearer key-b", "Bearer key-b", "Bearer key-b"]
    assert llm_limiter.usage()["keys"] == 2
    assert llm_limiter.usage()["rpm"] == 200_000


@pytest.mark.asyncio
async def test_successful_failover_is_logged_with_key_slot(caplog) -> None:
    caplog.set_level(logging.DEBUG)  # a success is logged at debug level
    auth_headers = []

    async def handler(request: httpx.Request) -> httpx.Response:
        auth_headers.append(request.headers["authorization"])
        if len(auth_headers) < 3:
            return httpx.Response(429, json={"error": "slow down"}, request=request)
        return httpx.Response(200, json={"ok": True}, request=request)

    llm_limiter.configure(max_concurrency=4, rpm=100_000, first_pause=0, key_count=3)
    transport = llm_client._RateLimitedTransport(
        ("key-a", "key-b", "key-c"), httpx.MockTransport(handler)
    )
    async with httpx.AsyncClient(transport=transport) as client:
        turn_key = llm_limiter.next_turn_key()
        with llm_limiter.priority_context(True, turn_key):
            for attempt in range(3):
                response = await client.get("https://nvidia.test/v1/models")
                assert response.status_code == (200 if attempt == 2 else 429)

    assert auth_headers == ["Bearer key-a", "Bearer key-b", "Bearer key-c"]
    assert "NVIDIA request succeeded with key slot 3/3" in caplog.text


@pytest.mark.asyncio
async def test_rate_limiter_paces_requests_without_burst_capacity(monkeypatch) -> None:
    now = 100.0
    waits = []

    def monotonic() -> float:
        return now

    async def sleep(seconds: float) -> None:
        nonlocal now
        waits.append(seconds)
        now += seconds

    monkeypatch.setattr(llm_limiter.time, "monotonic", monotonic)
    monkeypatch.setattr(llm_limiter.asyncio, "sleep", sleep)
    monkeypatch.setattr(llm_limiter, "_status", lambda *args: None)
    llm_limiter.configure(max_concurrency=4, rpm=40)

    await llm_limiter._take_token(0)
    await llm_limiter._take_token(0)

    assert llm_limiter.usage()["tokens"] == 0.0
    assert llm_limiter.usage()["rpm"] == 40
    assert waits == pytest.approx([1.5])


@pytest.mark.asyncio
async def test_request_waiting_for_concurrency_does_not_spend_rate_token() -> None:
    llm_limiter.configure(max_concurrency=1, rpm=40)
    semaphore = llm_limiter._sem()
    await semaphore.acquire()
    entered = asyncio.Event()

    async def request() -> None:
        async with llm_limiter.slot(priority=True, key_index=0):
            entered.set()

    task = asyncio.create_task(request())
    try:
        await asyncio.sleep(0)
        assert llm_limiter._buckets[0].tokens == 1
    finally:
        semaphore.release()

    await task
    assert entered.is_set()
    assert llm_limiter._buckets[0].tokens == 0


@pytest.mark.asyncio
async def test_rate_limiter_rechecks_after_at_most_ten_seconds(monkeypatch) -> None:
    now = 100.0
    waits = []

    def monotonic() -> float:
        return now

    async def sleep(seconds: float) -> None:
        nonlocal now
        waits.append(seconds)
        now += seconds

    monkeypatch.setattr(llm_limiter.time, "monotonic", monotonic)
    monkeypatch.setattr(llm_limiter.asyncio, "sleep", sleep)
    monkeypatch.setattr(llm_limiter, "_status", lambda *args: None)
    llm_limiter.configure(max_concurrency=4, rpm=40, first_pause=0)
    llm_limiter._buckets[0].cooldown_until = now + 60

    await llm_limiter._take_token(0)

    assert sum(waits) == pytest.approx(60)
    assert max(waits) == pytest.approx(60)


class _Hub:
    def __init__(self) -> None:
        self.sent: list[tuple[str, dict]] = []

    def publish(self, topic: str, **data: object) -> None:
        self.sent.append((topic, data))


@pytest.mark.asyncio
async def test_a_backoff_goes_to_the_live_log_not_the_status_line(monkeypatch) -> None:
    now = 100.0
    statuses = []
    hub = _Hub()

    def monotonic() -> float:
        return now

    async def sleep(seconds: float) -> None:
        nonlocal now
        now += seconds

    monkeypatch.setattr(llm_limiter.time, "monotonic", monotonic)
    monkeypatch.setattr(llm_limiter.asyncio, "sleep", sleep)
    monkeypatch.setattr(llm_limiter, "_status", lambda *args: statuses.append(args))
    monkeypatch.setattr(provider_log, "get_event_hub", lambda: hub)
    provider_log.reset()
    llm_limiter.configure(max_concurrency=4, rpm=40, first_pause=5, key_count=2)
    llm_limiter.backoff(1)

    await llm_limiter._take_token(1)

    assert statuses == []
    line = provider_log.recent()[0]
    assert line["kind"] == "backoff" and line["text"].startswith("NVIDIA asked Key B to slow down")
    assert hub.sent == [("system.log", line)]


def test_exponential_backoff_is_capped_at_max_backoff() -> None:
    llm_limiter.configure(max_concurrency=4, rpm=40, first_pause=5, max_backoff=60)

    try:
        assert [llm_limiter.backoff(0) for _ in range(3)] == [5, 10, 20]
    finally:
        llm_limiter.reset()


def test_provider_retry_after_headers_are_capped() -> None:
    response = httpx.Response(
        429,
        headers={
            "retry-after": "Wed, 21 Oct 2099 07:28:00 GMT",
            "retry-after-ms": "30000",
        },
    )

    llm_client._cap_retry_after(response)

    assert float(response.headers["retry-after"]) <= 60
    assert float(response.headers["retry-after-ms"]) <= 60_000


@pytest.mark.asyncio
async def test_generate_assigns_one_key_per_turn(monkeypatch) -> None:
    seen_keys = []

    class RunResult:
        output = "ok"
        usage = type("Usage", (), {"input_tokens": 1, "output_tokens": 1})()

        def new_messages(self):
            return []

    class FakeAgent:
        async def run(self, *args, **kwargs):
            seen_keys.append(llm_limiter.current_key_index())
            return RunResult()

    llm_limiter.configure(max_concurrency=4, rpm=40, key_count=2)
    monkeypatch.setattr(llm_generate.llm_agent, "get_agent", lambda *args: FakeAgent())

    request = GenerationRequest(user_text="hello", instructions="", retry_rate_limit=False)
    await llm_generate.generate(request, ())
    await llm_generate.generate(request, ())

    assert seen_keys == [0, 1]


def test_settings_accept_second_nvidia_key(monkeypatch) -> None:
    from app.config import Settings

    monkeypatch.setenv("PANTHEON_NVIDIA_API_KEYS", '["first-secret", "second-secret"]')

    settings = Settings(_env_file=None)

    assert [key.get_secret_value() for key in settings.NVIDIA_API_KEYS] == [
        "first-secret",
        "second-secret",
    ]


@pytest.mark.asyncio
async def test_a_turn_from_before_the_keys_changed_keeps_a_valid_key() -> None:
    # A turn on slot 3 of 3, then the keys drop to one mid-run: its requests use the one key.
    auth_headers = []

    async def handler(request: httpx.Request) -> httpx.Response:
        auth_headers.append(request.headers["authorization"])
        if len(auth_headers) == 1:
            return httpx.Response(429, json={"error": "slow down"}, request=request)
        return httpx.Response(200, json={"ok": True}, request=request)

    llm_limiter.configure(max_concurrency=4, rpm=100_000, first_pause=0, key_count=3)
    turn_key = llm_limiter.next_turn_key()
    turn_key.key_index = 2
    llm_limiter.configure(max_concurrency=4, rpm=100_000, first_pause=0, key_count=1)
    transport = llm_client._RateLimitedTransport(("key-a",), httpx.MockTransport(handler))
    async with httpx.AsyncClient(transport=transport) as client:
        with llm_limiter.priority_context(True, turn_key):
            assert (await client.get("https://nvidia.test/v1/models")).status_code == 429
            assert (await client.get("https://nvidia.test/v1/models")).status_code == 200

    assert auth_headers == ["Bearer key-a", "Bearer key-a"]


@pytest.mark.asyncio
async def test_a_stale_transport_with_fewer_keys_than_the_limiter_still_sends_a_key() -> None:
    # The log's case: an agent cached on a one-key client while the limiter has three keys.
    auth_headers = []

    async def handler(request: httpx.Request) -> httpx.Response:
        auth_headers.append(request.headers["authorization"])
        return httpx.Response(200, json={"ok": True}, request=request)

    llm_limiter.configure(max_concurrency=4, rpm=100_000, key_count=3)
    turn_key = llm_limiter.next_turn_key()
    turn_key.key_index = 2
    transport = llm_client._RateLimitedTransport(("key-a",), httpx.MockTransport(handler))
    async with httpx.AsyncClient(transport=transport) as client:
        with llm_limiter.priority_context(True, turn_key):
            assert (await client.get("https://nvidia.test/v1/models")).status_code == 200

    assert auth_headers == ["Bearer key-a"]


def test_new_keys_rebuild_the_cached_agents(monkeypatch) -> None:
    built = []
    monkeypatch.setattr(llm_client, "build_model", lambda model=None: built.append(model) or "m")
    monkeypatch.setattr(llm_agent, "Agent", lambda **kw: object())
    llm_agent.get_agent(())
    llm_agent.get_agent(())
    get_llm_manager().configure(
        api_keys=["key-a", "key-b"], base_url="https://nvidia.test/v1", model="m", timeout=5,
        max_retries=0, max_concurrency=4, rpm=40, first_pause=1, max_backoff=2,
    )  # fmt: skip
    llm_agent.get_agent(())
    assert len(built) == 2
