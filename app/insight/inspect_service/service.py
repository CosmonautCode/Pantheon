"""Facade of the inspect domain: read-only views of agents and turns."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from app.insight.inspect_service.functions import agent_view as inspect_agent
from app.insight.inspect_service.functions import place_view as inspect_place
from app.insight.inspect_service.functions import village_view as inspect_village

__all__ = ["InspectManager"]


class InspectManager:
    """Reads agents' stores for the Desk; stateless."""

    def agents(self) -> list[dict[str, Any]]:
        return inspect_agent.summary()

    def agent(self, slug: str) -> dict[str, Any] | None:
        return inspect_agent.detail(slug)

    def turn(self, slug: str, turn_id: int) -> dict[str, Any] | None:
        return inspect_agent.turn(slug, turn_id)

    def place(self, key: str) -> dict[str, Any] | None:
        return inspect_place.place(key)

    def matrix(self) -> dict[str, Any]:
        return inspect_village.matrix()

    def town(self) -> dict[str, Any]:
        return inspect_village.town_view()

    def economy(self) -> dict[str, Any]:
        return inspect_village.economy()

    def export(self) -> Iterator[str]:
        return inspect_village.export_lines()

    def days(self) -> list[dict[str, Any]]:
        return inspect_village.days()

    def timeline(self) -> dict[str, Any]:
        return inspect_village.timeline()
