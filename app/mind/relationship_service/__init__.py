"""Trust, feeling, levels, deeds and reviews between agents (from HyenaBot)."""

from app.mind.relationship_service.service import RelationshipManager

__all__ = ["RelationshipManager", "get_relationship_manager"]

_manager = RelationshipManager()


def get_relationship_manager() -> RelationshipManager:
    return _manager
