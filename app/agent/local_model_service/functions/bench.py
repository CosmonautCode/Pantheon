"""The speed test: one request of about ``PROMPT_WORDS`` words to the running engine, then the
engine's own timings (plan 28, 6.2). The result replaces the estimate on the AI page."""

from __future__ import annotations

import time
from typing import Any

import httpx

from app.agent.local_model_service.errors import EngineFailed

__all__ = ["PROMPT_WORDS", "WRITE_TOKENS", "post", "run"]

PROMPT_WORDS = 3000
WRITE_TOKENS = 128
_TEXT = ("The villagers of the island wake at dawn, check their needs, and choose what to do "
         "next: work a shift, buy food, visit a friend, or rest at home. ")  # fmt: skip


async def post(url: str, body: dict[str, Any]) -> dict[str, Any]:
    """One chat request (tests patch this at the I/O boundary)."""
    async with httpx.AsyncClient(timeout=600.0) as client:
        reply = await client.post(f"{url}/v1/chat/completions", json=body)
        reply.raise_for_status()
        return reply.json()


async def run(url: str, model_id: str) -> dict[str, Any]:
    words = _TEXT.split()
    prompt = " ".join(words[i % len(words)] for i in range(PROMPT_WORDS))
    message = {"role": "user", "content": f"{prompt}\n\nTell a short story."}
    body = {"model": model_id, "max_tokens": WRITE_TOKENS, "temperature": 0.7,
            "cache_prompt": False, "messages": [message]}  # fmt: skip
    try:
        reply = await post(url, body)
    except httpx.HTTPError as err:
        raise EngineFailed(f"the speed test failed: {err}") from err
    timings = reply.get("timings") or {}
    read, write = timings.get("prompt_per_second"), timings.get("predicted_per_second")
    if not read or not write:
        raise EngineFailed("the engine gave no timings")
    return {"read_tps": round(float(read)), "write_tps": round(float(write), 1),
            "at": int(time.time())}  # fmt: skip
