"""Facade of the runtime domain: open, start, pause, step and stop the world."""

from __future__ import annotations

import time

from app.agent.llm_service import get_llm_manager
from app.config import Settings
from app.fleet.registry_service import get_registry_manager
from app.fleet.runtime_service.functions import sims as runtime_sims
from app.fleet.runtime_service.functions import world as runtime_world
from app.foundation.common_service import agents
from app.sim.turn_service import get_turn_manager
from app.world.village_service import get_village_manager

__all__ = ["RuntimeManager"]


class RuntimeManager:
    """Lifecycle of the one world in this process; stateless."""

    def open(self, settings: Settings) -> list[str]:
        return runtime_world.open_world(settings)

    def start(self, settings: Settings) -> None:
        if settings.AUTOSTART:
            get_village_manager().set_paused(False)
        get_turn_manager().start(settings.SECONDS_PER_ROUND)

    def pause(self) -> None:
        get_village_manager().set_paused(True)

    def resume(self) -> None:
        get_village_manager().set_paused(False)
        get_turn_manager().wake()

    def step(self, rounds: int = 1) -> None:
        get_turn_manager().step(rounds)

    def update_agent(self, slug: str, **fields: object) -> bool:
        """Change persona, colour, temperament or model in the registry; it applies next turn."""
        registry = get_registry_manager()
        if slug not in agents.slugs() or not registry.update_agent(slug, **fields):
            return False
        agents.register(registry.agents())
        return True

    def pause_agent(self, slug: str, paused: bool) -> bool:
        if slug not in agents.slugs():
            return False
        get_village_manager().set_agent_paused(slug, paused)
        return True

    def set_speed(self, seconds: float) -> None:
        get_village_manager().set_speed(seconds)
        get_turn_manager().wake()

    def saves(self, settings: Settings) -> list[dict]:
        return runtime_sims.list_saves(settings)

    def save(self, settings: Settings, name: str) -> dict:
        return runtime_sims.save(settings, name)

    async def load(self, settings: Settings, name: str) -> dict:
        """Stop the clock, put the saved world in place, reopen it paused."""
        await get_turn_manager().stop()
        meta = runtime_sims.restore(settings, name)
        runtime_world.open_world(settings)
        get_village_manager().set_paused(True)
        get_turn_manager().start(settings.SECONDS_PER_ROUND)
        return meta

    async def new(self, settings: Settings, map_key: str, seed: int) -> dict:
        """Autosave the current world, then start a fresh one on ``map_key``, paused."""
        await get_turn_manager().stop()
        backup = runtime_sims.save(settings, f"autosave-{int(time.time())}")
        runtime_sims.delete_world(settings)
        runtime_world.open_world(settings, map_key=map_key, seed=seed)
        get_village_manager().set_paused(True)
        get_turn_manager().start(settings.SECONDS_PER_ROUND)
        return {"map": map_key, "seed": seed, "autosave": backup["name"]}

    async def close(self) -> None:
        await get_turn_manager().stop()
        await get_llm_manager().close()
