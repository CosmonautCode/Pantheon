"""Facade of the library domain (plan 18): the maps and agents the editors make, beside the
built-in ones. The map service draws and checks maps; the registry knows the built-in agents;
the work service knows the skills. Every method that touches files takes the library folder.
"""

from __future__ import annotations

from pathlib import Path

from app.fleet.library_service.functions import agents as library_agents
from app.fleet.library_service.functions import maps as library_maps
from app.fleet.library_service.functions import scenarios as library_scenarios
from app.fleet.library_service.models import AgentData
from app.foundation.common_service.agents import AgentProfile
from app.sim.scenario_service import ScenarioData
from app.world.map_service import MapData

__all__ = ["AgentData", "LibraryManager", "MapData"]


class LibraryManager:
    """Reads and writes the editors' maps and agents; stateless."""

    def __init__(self, maps, registry, work, scenarios) -> None:
        self._maps = maps
        self._registry = registry
        self._work = work
        self._scenarios = scenarios

    # Maps. A map being drawn (a draft) is saved as a file but is only playable, and offered
    # for new simulations, once it has every place and at least one house.
    def load_maps(self, root: Path) -> int:
        """Make every complete map in the library playable (at start-up)."""
        found = [m for m in library_maps.read_all(root) if self._maps.is_complete(m)]
        for data in found:
            self._maps.register_map(data)
        return len(found)

    def maps(self, root: Path) -> list[dict]:
        """For the map editor: the built-in maps, then yours (drafts too)."""
        built_in = [m for m in self._maps.maps() if m["builtin"]]
        mine = [{"key": m.key, "label": m.label, "width": m.width, "height": m.height,
                 "builtin": False, "playable": self._maps.is_complete(m)}
                for m in library_maps.read_all(root)]  # fmt: skip
        return [{**m, "playable": True} for m in built_in] + mine

    def map(self, root: Path, key: str) -> MapData:
        return library_maps.read_one(root, key) or self._maps.map_data(key)

    def save_map(self, root: Path, data: MapData) -> MapData:
        if data.key in {m["key"] for m in self._maps.maps() if m["builtin"]}:
            raise ValueError(f"{data.key} is a built-in map; duplicate it to edit it")
        data = data.model_copy(update={"builtin": False})
        if self._maps.is_complete(data):
            self._maps.register_map(data)  # refuses a built-in key
        else:
            self._maps.unregister_map(data.key)  # a draft cannot be played yet
        library_maps.write(root, data)
        return data

    def delete_map(self, root: Path, key: str) -> bool:
        self._maps.unregister_map(key)
        return library_maps.delete(root, key)

    def _free_key(self, root: Path, label: str) -> str:
        taken = {m["key"] for m in self.maps(root)}
        return library_maps.copy_key(label, taken)

    def copy_map(self, root: Path, key: str, label: str) -> MapData:
        source = self.map(root, key)
        copy = source.model_copy(update={"key": self._free_key(root, label), "label": label,
                                         "based_on": key})  # fmt: skip
        return self.save_map(root, copy)

    def new_map(self, root: Path, label: str, width: int, height: int) -> MapData:
        """A blank map (all sea) to draw from scratch."""
        return self.save_map(root, self._maps.blank_map(self._free_key(root, label), label,
                                                        width, height))  # fmt: skip

    def place_kinds(self) -> list[dict]:
        return self._maps.place_kinds()

    def check_map(self, data: MapData) -> list[dict]:
        return self._maps.check_map(data)

    def snapshot_map(self, key: str, sim_id: str) -> MapData:
        return library_maps.snapshot(self._maps.map_data(key), sim_id)

    # Agents.
    def skills(self) -> tuple[str, ...]:
        return self._work.skills()

    def workplaces(self) -> tuple[str, ...]:
        """Plan 37: where an agent can start work (a place key; "" is none)."""
        return self._work.job_places()

    def agents(self, root: Path) -> list[AgentData]:
        built_in = [library_agents.as_data(p, True) for p in self._registry.factory()]
        return built_in + library_agents.read_all(root)

    def agent(self, root: Path, slug: str) -> AgentData:
        for found in self.agents(root):
            if found.slug == slug:
                return found
        raise KeyError(f"no agent called {slug}")

    def save_agent(self, root: Path, data: AgentData) -> AgentData:
        if data.slug in {p.slug for p in self._registry.factory()}:
            raise ValueError(f"{data.slug} is a built-in agent; duplicate it to edit it")
        unknown = set(data.skills) - set(self._work.skills())
        if unknown:
            raise ValueError(f"unknown skills: {sorted(unknown)}")
        if data.workplace and data.workplace not in self._work.job_places():
            raise ValueError(f"unknown workplace: {data.workplace}")
        data = data.model_copy(update={"builtin": False})
        library_agents.write(root, data)
        return data

    def delete_agent(self, root: Path, slug: str) -> bool:
        return library_agents.delete(root, slug)

    def copy_agent(self, root: Path, slug: str, name: str) -> AgentData:
        taken = {a.slug for a in self.agents(root)}
        source = self.agent(root, slug)
        copy = source.model_copy(update={"slug": library_agents.copy_slug(name, taken),
                                         "name": name, "based_on": slug})  # fmt: skip
        return self.save_agent(root, copy)

    def profiles(self, root: Path, slugs: list[str]) -> list[AgentProfile]:
        """The library agents among ``slugs``, ready to join a simulation."""
        mine = library_agents.read_all(root)
        return [library_agents.as_profile(a) for a in mine if a.slug in slugs]

    # Scenarios (plan 39).
    def scenarios(self, root: Path) -> list[ScenarioData]:
        return [*self._scenarios.built_in(), *library_scenarios.read_all(root, self._scenarios)]

    def scenario(self, root: Path, key: str) -> ScenarioData:
        for found in self.scenarios(root):
            if found.key == key:
                return found
        raise KeyError(f"no scenario called {key}")

    def save_scenario(self, root: Path, data: ScenarioData) -> ScenarioData:
        taken = {s.key for s in self.scenarios(root)}
        wrong = self._scenarios.problems(data)
        if data.map not in {m["key"] for m in self._maps.maps()}:
            wrong.append(f"there is no map called {data.map}")
        if wrong:
            raise ValueError("; ".join(wrong))
        return library_scenarios.write(root, data, taken)

    def delete_scenario(self, root: Path, key: str) -> bool:
        return library_scenarios.delete(root, key)

    def houses(self, wanted: dict[str, int], count: int) -> dict[str, int]:
        return library_agents.houses(wanted, count)
