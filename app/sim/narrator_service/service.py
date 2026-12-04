"""Facade of the narrator domain: the Overseer and the system characters."""

from __future__ import annotations

from app.sim.narrator_service.functions import overseer as narrator_overseer

__all__ = ["NarratorManager"]


class NarratorManager:
    """Speaks for the world; stateless."""

    def overseer_message(self, slug: str | None, text: str) -> int:
        return narrator_overseer.message(slug, text)

    def world_event(self, kind: str, text: str) -> int:
        return narrator_overseer.world_event(kind, text)
