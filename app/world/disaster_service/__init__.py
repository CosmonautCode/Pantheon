"""Disasters (doc 35): fire, fire insurance, and later aid, evacuation and the outbreak."""

from app.world.disaster_service.service import DisasterManager

__all__ = ["DisasterManager", "get_disaster_manager"]

_manager = DisasterManager()


def get_disaster_manager() -> DisasterManager:
    return _manager
