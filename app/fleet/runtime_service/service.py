"""Facade of the runtime domain: open, start, pause, step and stop the world."""

from __future__ import annotations

import time
from typing import Any

from app.agent.llm_service import get_llm_manager
from app.config import Settings
from app.fleet.registry_service import get_registry_manager
from app.fleet.runtime_service.functions import ai as runtime_ai
from app.fleet.runtime_service.functions import compare as runtime_compare
from app.fleet.runtime_service.functions import newcomer as runtime_newcomer
from app.fleet.runtime_service.functions import player as runtime_player
from app.fleet.runtime_service.functions import rounds as runtime_rounds
from app.fleet.runtime_service.functions import sims as runtime_sims
from app.fleet.runtime_service.functions import simulations as runtime_simulations
from app.fleet.runtime_service.functions import snapshots as runtime_snapshots
from app.fleet.runtime_service.functions import world as runtime_world
from app.foundation.app_settings_service import get_app_settings_manager
from app.foundation.common_service import agents
from app.sim.scenario_service import ScenarioData, get_scenario_manager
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
        if get_turn_manager().ending() is not None:
            get_turn_manager().run_on()  # play in an ended world: the empty island runs on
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

    def join_player(self, settings: Settings, name: str, colour: str) -> dict:
        """The user's own villager comes onto the island (plan 27)."""
        return runtime_player.join(settings, name, colour)

    def newcomers(self, settings: Settings) -> list[dict]:
        return runtime_newcomer.candidates(settings.LIBRARY_DIR)

    def bring_newcomer(self, settings: Settings, slug: str) -> dict:
        """Doc 34: a library villager arrives by boat. Raises ``ValueError``."""
        return runtime_newcomer.bring(self.settings_for(settings), settings.LIBRARY_DIR, slug)

    def leave_player(self) -> None:
        turns = get_turn_manager()
        if turns.player_turn() is not None:
            turns.player_end()
        runtime_player.leave()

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

    # --- Simulations (plan 16) -----------------------------------------------------------

    def simulations(self, settings: Settings) -> list[dict]:
        return runtime_simulations.list_all(settings)

    def current(self) -> tuple[str | None, Settings | None]:
        return runtime_simulations.current()

    def settings_for(self, settings: Settings) -> Settings:
        """The open simulation's settings (its own data folder), else the app's."""
        return runtime_simulations.current()[1] or settings

    async def create_simulation(self, settings: Settings, name: str, map_key: str, seed: int,
                                values: dict, villagers: list[str] | None) -> dict:  # fmt: skip
        await self.close_simulation()
        sim_id, own, world_map = runtime_simulations.create(
            settings, name, map_key, seed, values, villagers
        )
        return await self._open(sim_id, own, map_key=world_map, seed=seed)

    async def play_scenario(self, settings: Settings, data: ScenarioData) -> dict:
        """Plan 39: a new simulation with a goal."""
        await self.close_simulation()
        scenarios = get_scenario_manager()
        sim_id, own, world_map = runtime_simulations.create(
            settings, data.label, data.map, data.seed, scenarios.settings_of(data),
            data.villagers, scenario=data.key,
        )  # fmt: skip
        found = await self._open(sim_id, own, map_key=world_map, seed=data.seed)
        scenarios.begin(data, get_village_manager().current_round())
        return found

    async def open_simulation(self, settings: Settings, sim_id: str) -> dict:
        await self.close_simulation()
        runtime_simulations.meta(settings, sim_id)  # refuses an unknown simulation
        return await self._open(sim_id, runtime_simulations.folder_settings(settings, sim_id))

    async def _open(self, sim_id: str, own: Settings, **new: object) -> dict:
        runtime_world.open_world(own, **new)  # type: ignore[arg-type]
        runtime_simulations.set_open(sim_id, own)
        get_village_manager().set_paused(True)  # opens paused; press play to run
        runtime_rounds.wire()
        await runtime_rounds.match_engine()  # dynamic mode wants more engine slots (plan 31)
        get_turn_manager().start(own.SECONDS_PER_ROUND)
        get_app_settings_manager().set_values({"last_simulation": sim_id})
        runtime_simulations.touch()
        return runtime_simulations.meta(own, sim_id)

    # --- Rewind and branch (plan 39) -----------------------------------------------------

    def days(self, settings: Settings, sim_id: str) -> list[dict]:
        """The nights kept of a simulation. Raises ``KeyError`` for an unknown one."""
        return runtime_snapshots.list_days(settings, sim_id)

    def pin_day(self, settings: Settings, sim_id: str, round_no: int, pinned: bool) -> dict:
        return runtime_snapshots.pin(settings, sim_id, round_no, pinned)

    def branch(self, settings: Settings, sim_id: str, round_no: int, name: str) -> dict:
        """A new simulation from a kept night; the one it came from is not touched."""
        return runtime_snapshots.branch(settings, sim_id, round_no, name)

    def compare(self, settings: Settings, first: str, second: str) -> dict:
        return runtime_compare.compare(settings, first, second)

    def job(self) -> dict:
        return runtime_simulations.job()

    def start_job(self, action: str, work) -> bool:
        """Run ``work`` (returns a coroutine giving the meta) in the background; refuses while
        another open or create is running."""
        return runtime_simulations.start_job(action, work)

    async def close_simulation(self) -> None:
        if runtime_simulations.current()[0] is None:
            return
        await get_turn_manager().stop()
        runtime_simulations.close()

    async def delete_simulation(self, settings: Settings, sim_id: str) -> None:
        if runtime_simulations.current()[0] == sim_id:
            await self.close_simulation()
        runtime_simulations.delete(settings, sim_id)

    def wipe_legacy(self, settings: Settings) -> list[str]:
        return runtime_simulations.wipe_legacy(settings)

    def reconfigure_model(self, settings: Settings) -> None:
        """Apply changed app settings (keys, model, pacing) to the model client now."""
        runtime_world.configure_model(settings)

    def switch_online_provider(self, settings: Settings, preset_id: str) -> None:
        """Plan 41: another online provider (``KeyError`` for an unknown one), applied now."""
        runtime_ai.switch_online(preset_id)
        runtime_world.configure_model(settings)

    async def list_online_models(self) -> list[str]:
        """The models the online provider serves (``ModelListFailed``)."""
        return await runtime_ai.list_models()

    def ai_status(self) -> dict[str, Any]:
        """Everything the AI page shows (plan 28)."""
        return runtime_ai.status()

    def ai_ready(self) -> dict[str, Any]:
        """Whether the chosen provider can answer: a simulation may start only then."""
        return runtime_ai.ready()

    async def set_ai_provider(self, values: dict[str, Any]) -> None:
        await runtime_ai.set_provider(values)

    async def use_local_model(self, model_id: str) -> dict[str, Any]:
        return await runtime_ai.use(model_id)

    def fetch_local_engine(self, pack: str | None = None) -> dict[str, Any]:
        return runtime_ai.fetch_engine(pack)

    async def stop_local_engine(self) -> None:
        await runtime_ai.stop_engine()

    def round_mode(self) -> dict[str, Any]:
        """The open simulation's round mode and what its warning needs (plan 31)."""
        return runtime_rounds.info()

    async def set_round_mode(self, mode: str, lanes: int | None = None) -> dict[str, Any]:
        return await runtime_rounds.set_mode(mode, lanes)

    async def close(self) -> None:
        await get_turn_manager().stop()
        await runtime_ai.stop_engine()  # the local engine is a child process: never leave it
        await get_llm_manager().close()
