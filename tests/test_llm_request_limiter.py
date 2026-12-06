from __future__ import annotations

import httpx
import pytest
from openai import AsyncOpenAI

from app.agent.llm_service.functions import client as llm_client
from app.agent.llm_service.functions import limiter as llm_limiter


@pytest.mark.asyncio
async def test_sdk_retry_takes_a_limiter_slot_for_each_http_request(monkeypatch) -> None:
    calls = 0
    slots = 0

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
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

    async def take_token() -> None:
        nonlocal slots
        slots += 1

    monkeypatch.setattr(llm_limiter, "_take_token", take_token)
    transport = llm_client._RateLimitedTransport(httpx.MockTransport(handler))
    async with AsyncOpenAI(
        api_key="test-key",
        base_url="https://nvidia.test/v1",
        max_retries=1,
        http_client=httpx.AsyncClient(transport=transport),
    ) as client:
        await client.chat.completions.create(
            model="test-model", messages=[{"role": "user", "content": "hello"}]
        )

    assert calls == 2
    assert slots == 2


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

    await llm_limiter._take_token()
    await llm_limiter._take_token()

    assert llm_limiter.usage()["tokens"] == 0.0
    assert waits == pytest.approx([1.5])
