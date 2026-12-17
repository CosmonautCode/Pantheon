"""A villager arrives in a running world (plan 27, doc 34): the user's own villager, or a
newcomer from the character library. One path for both: the registry entry (so a save keeps
them), the body, their own store, and a place in every villager's relationships."""

from __future__ import annotations

from app.config import Settings
from app.fleet.registry_service import get_registry_manager
from app.fleet.runtime_service.functions import world
from app.foundation.common_service import agents
from app.foundation.common_service.agents import AgentProfile
from app.foundation.database_service.repositories import relationships
from app.world.village_service import get_village_manager

__all__ = ["add_villager"]


def add_villager(settings: Settings, profile: AgentProfile) -> None:
    registry = get_registry_manager()
    registry.add_agent(profile)
    agents.register(registry.agents())
    get_village_manager().populate([profile])
    world.open_agent(settings, profile, agents.slugs())
    for other in agents.slugs():
        if other != profile.slug:
            with agents.use(other):
                relationships.ensure(profile.slug)
