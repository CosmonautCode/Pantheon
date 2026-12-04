"""The event log, read for the Viewer feed, replay and export."""

from __future__ import annotations

from app.foundation.database_service.repositories import events

__all__ = ["after", "latest"]


def after(event_id: int, limit: int) -> list[dict]:
    return events.after(event_id, min(max(1, limit), 2000))


def latest(limit: int) -> list[dict]:
    return events.latest(min(max(1, limit), 500))
