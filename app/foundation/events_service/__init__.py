"""Live world events for the Viewer."""

from app.foundation.events_service.service import EventHub

__all__ = ["EventHub", "get_event_hub"]

_hub = EventHub()


def get_event_hub() -> EventHub:
    return _hub
