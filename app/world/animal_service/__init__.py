"""Animals (plan 39, feature 11): the Farm's goats and hens, and the villagers' pets."""

from app.world.animal_service.service import AnimalManager

__all__ = ["AnimalManager", "get_animal_manager"]

_manager = AnimalManager()


def get_animal_manager() -> AnimalManager:
    return _manager
