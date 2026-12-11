"""System analytics: the machinery under the simulation (model provider, limiter, turns)."""

from __future__ import annotations

from collections import Counter
from typing import Any

from app.agent.llm_service import get_llm_manager
from app.foundation.common_service import agents, mathstats
from app.foundation.database_service.repositories import stats, turns

__all__ = ["system"]


def _turns() -> dict[str, Any]:
    seconds, prompt, status, kinds = [], [], Counter(), Counter()
    for slug in agents.slugs():
        with agents.use(slug):
            for t in turns.recent(300):
                status[t["status"]] += 1
                kinds[t["kind"]] += 1
                if t["finished_ms"] and t["started_ms"]:
                    seconds.append((t["finished_ms"] - t["started_ms"]) / 1000)
                if t["prompt_tokens"]:
                    prompt.append(t["prompt_tokens"])
    return {
        "count": sum(status.values()), "status": dict(status), "kinds": dict(kinds),
        "seconds": mathstats.summary(seconds), "prompt_tokens": mathstats.summary(prompt),
    }  # fmt: skip


def system() -> dict[str, Any]:
    llm = get_llm_manager()
    state = llm.state()
    hourly = [{"round": s["round"], **s["model"]} for s in stats.snapshots(500) if s.get("model")]
    return {
        "provider": {
            "name": "NVIDIA",
            "model": state.model,
            "state": state.state,
            "detail": state.detail,
        },  # fmt: skip
        "limiter": llm.usage(),
        "calls": llm.stats(),
        "turns": _turns(),
        "hourly": hourly,
        "logs": llm.logs(),
    }
