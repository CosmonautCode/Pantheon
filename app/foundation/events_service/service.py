"""Facade of the live events domain."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

from app.foundation.events_service.functions import hub as events_hub

__all__ = ["EventHub"]


class EventHub:
    """Publishes world events to the Viewer; stateless."""

    def publish(self, kind: str, **data: Any) -> None:
        events_hub.publish(kind, **data)

    def subscribe(self) -> AsyncIterator[dict[str, Any]]:
        return events_hub.subscribe()

    def subscriber_count(self) -> int:
        return events_hub.subscriber_count()
