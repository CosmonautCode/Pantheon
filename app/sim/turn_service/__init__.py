"""The turn engine: scheduler, pipeline, perception, reactions, the clock loop (doc 03)."""

from app.sim.turn_service.service import TurnManager

__all__ = ["TurnManager", "get_turn_manager"]

_manager = TurnManager()


def get_turn_manager() -> TurnManager:
    return _manager
