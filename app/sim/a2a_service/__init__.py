"""Agent to agent: speech, offers, commitments, help, repair, conflict (doc 05)."""

from app.sim.a2a_service.service import A2AManager

__all__ = ["A2AManager", "get_a2a_manager"]

_manager = A2AManager()


def get_a2a_manager() -> A2AManager:
    return _manager
