"""Facade of the inspect domain: read-only views of agents and turns."""

from __future__ import annotations

from typing import Any

from app.insight.inspect_service.functions import agent_view as inspect_agent

__all__ = ["InspectManager"]


class InspectManager:
    """Reads agents' stores for the Desk; stateless."""

    def agents(self) -> list[dict[str, Any]]:
        return inspect_agent.summary()

    def agent(self, slug: str) -> dict[str, Any] | None:
        return inspect_agent.detail(slug)

    def turn(self, slug: str, turn_id: int) -> dict[str, Any] | None:
        return inspect_agent.turn(slug, turn_id)
