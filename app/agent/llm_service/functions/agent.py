"""Pydantic AI agents. Instructions come per run, so a persona change needs no rebuild.

Module-level state: one agent per tool set. A tool set is keyed by each tool's
name and description, so a description edited in the console builds a new agent.
"""

from __future__ import annotations

from collections.abc import Sequence

from pydantic_ai import Agent, Tool

from app.agent.llm_service.functions import local_client
from app.agent.llm_service.functions import pick as llm_pick
from app.agent.llm_service.functions import route as llm_route

__all__ = ["get_agent", "reset"]

_agents: dict[tuple, Agent] = {}


def reset() -> None:
    _agents.clear()


def get_agent(tools: Sequence[Tool], model: str | None = None) -> Agent:
    """One agent per tool set, model and provider mode. ``model`` None: the configured default.
    The local engine starting or stopping changes the key, so the agent is built again."""
    provider = (llm_route.mode(), local_client.ready(), local_client.model_id())
    key = (model, provider, tuple((tool.name, tool.description or "") for tool in tools))
    agent = _agents.get(key)
    if agent is None:
        agent = Agent(model=llm_pick.build(model), tools=list(tools), deps_type=object)
        _agents[key] = agent
    return agent
