"""Facade of the map domain: places, tiles, distances, hearing, weather and opening hours."""

from __future__ import annotations

from app.foundation.common_service.models.tools import ToolDef
from app.world.map_service.functions import hearing as map_hearing
from app.world.map_service.functions import opening as map_opening
from app.world.map_service.functions import paths as map_paths
from app.world.map_service.functions import places as map_places
from app.world.map_service.functions import tiles as map_tiles
from app.world.map_service.functions import tools as map_tools
from app.world.map_service.functions import weather as map_weather
from app.world.map_service.models import Place

__all__ = ["MapManager", "Place"]


class MapManager:
    """Answers questions about space and weather; stateless."""

    def places(self) -> list[Place]:
        return list(map_places.PLACES.values())

    def place(self, key: str) -> Place | None:
        return map_places.get(key)

    def resolve(self, text: str, own_home: int | None = None) -> str | None:
        return map_places.resolve(text, own_home)

    def home_key(self, home: int) -> str:
        return map_places.home_key(home)

    def grid(self) -> tuple[str, ...]:
        return map_tiles.grid()

    def distance(self, a: str, b: str) -> int:
        return map_paths.distance(a, b)

    def walk_minutes(self, a: str, b: str, *, storm: bool = False) -> int:
        return map_paths.walk_minutes(a, b, storm=storm)

    def walk_energy(self, a: str, b: str) -> int:
        return map_paths.walk_energy(a, b)

    def hearing_places(self, key: str) -> set[str]:
        return map_hearing.hearing_places(key)

    def shout_places(self, key: str) -> set[str]:
        return map_hearing.shout_places(key)

    def weather(self, seed: int, round_no: int) -> str:
        return map_weather.weather_at(seed, round_no)

    def describe_weather(self, kind: str) -> str:
        return map_weather.describe(kind)

    def closed_reason(
        self, key: str, round_no: int, weather: str, closed_by_law: frozenset[str] = frozenset()
    ) -> str | None:
        return map_opening.closed_reason(key, round_no, weather, closed_by_law)

    def tools(self) -> tuple[ToolDef, ...]:
        return map_tools.TOOLS
