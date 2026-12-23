"""Facade of the map domain: places, tiles, distances, hearing, weather and opening hours."""

from __future__ import annotations

from app.foundation.common_service.models.tools import ToolDef, TurnRun
from app.world.map_service.functions import boards as map_boards
from app.world.map_service.functions import check as map_check
from app.world.map_service.functions import custom as map_custom
from app.world.map_service.functions import hearing as map_hearing
from app.world.map_service.functions import house_names as map_house_names
from app.world.map_service.functions import opening as map_opening
from app.world.map_service.functions import paths as map_paths
from app.world.map_service.functions import places as map_places
from app.world.map_service.functions import preview as map_preview
from app.world.map_service.functions import seasons as map_seasons
from app.world.map_service.functions import site_names as map_site_names
from app.world.map_service.functions import tiles as map_tiles
from app.world.map_service.functions import tools as map_tools
from app.world.map_service.functions import walking as map_walking
from app.world.map_service.functions import weather as map_weather
from app.world.map_service.models import MapData, Place

__all__ = ["MapData", "MapManager", "Place"]


class MapManager:
    """Answers questions about space and weather; stateless."""

    def select_map(self, key: str) -> str:
        return map_places.select(key).key

    def current_map(self) -> str:
        return map_places.current().key

    def preview(self, key: str) -> dict:
        return map_preview.preview(key)

    def maps(self) -> list[dict]:
        """The maps you can start on: not a simulation's private copy (``key@sim``), and not a
        retired map (Halden)."""
        return [{"key": m.key, "label": m.label, "width": m.width, "height": m.height,
                 "builtin": m.key in map_custom.BUILT_IN}
                for m in map_places.MAPS.values()
                if "@" not in m.key and m.key not in map_custom.RETIRED]  # fmt: skip

    def map_data(self, key: str) -> MapData:
        return map_custom.to_data(key)

    def register_map(self, data: MapData) -> str:
        return map_custom.register(data)

    def unregister_map(self, key: str) -> None:
        map_custom.unregister(key)

    def check_map(self, data: MapData) -> list[dict]:
        return map_check.problems(data)

    def place_kinds(self) -> list[dict]:
        return map_custom.kinds()

    def blank_map(self, key: str, label: str, width: int, height: int) -> MapData:
        return map_custom.blank(key, label, width, height)

    def is_complete(self, data: MapData) -> bool:
        return not map_custom.missing(data) and bool(data.homes)

    def name_houses(self, residents: dict[int, list[str]]) -> None:
        """Call each house after who lives there (house number to first names)."""
        map_house_names.name_houses(map_places.PLACES, residents)

    def name_sites(self, names: dict[str, tuple[str, str]]) -> None:
        """Call each building site after what will stand there (key to name and blurb)."""
        map_site_names.name_sites(map_places.PLACES, names)

    def places(self) -> list[Place]:
        return list(map_places.PLACES.values())

    def exists(self, key: str) -> bool:
        return map_places.exists(key)

    def boarded(self, place: str | None) -> bool:
        return map_boards.boarded(place)

    def board(self, place: str, round_no: int) -> None:
        map_boards.board(place, round_no)

    def unboard(self, place: str) -> None:
        map_boards.unboard(place)

    def tidy_boards(self) -> list[str]:
        return map_boards.tidy()

    def or_fallback(self, key: str) -> str:
        return map_places.or_fallback(key)

    def place(self, key: str) -> Place | None:
        return map_places.get(key)

    def resolve(self, text: str, own_home: int | None = None) -> str | None:
        return map_places.resolve(text, own_home)

    def home_key(self, home: int) -> str:
        return map_places.home_key(home)

    def walkable(self) -> str:
        """The tiles a villager walks on (doc 34: the viewer walks the same paths)."""
        return "".join(sorted(map_tiles.WALKABLE))

    def grid(self) -> tuple[str, ...]:
        return map_tiles.grid()

    def distance(self, a: str, b: str) -> int:
        return map_paths.distance(a, b)

    def walk_minutes(self, a: str, b: str, *, storm: bool = False) -> int:
        return map_paths.walk_minutes(a, b, storm=storm)

    async def walk(self, run: TurnRun, key: str, *, carry: bool = True) -> str:
        return await map_walking.walk(run, key, carry=carry)

    def bring(self, slug: str, key: str, round_no: int) -> int | None:
        return map_walking.bring(slug, key, round_no)

    def late(self, slug: str, round_no: int) -> int:
        """Minutes of this hour a villager spent finishing last hour's walk."""
        return map_walking.late(slug, round_no)

    async def on_round(self, round_no: int) -> None:
        map_walking.on_round(round_no)
        map_seasons.settle(round_no, map_walking.sky(round_no))

    # --- The year (plan 39) --------------------------------------------------------------

    def season(self, round_no: int) -> str | None:
        """spring, summer, autumn or winter; ``None`` in a world without seasons."""
        found = map_seasons.index(round_no)
        return None if found is None else map_seasons.NAMES[found]

    def is_winter(self, round_no: int) -> bool:
        return map_seasons.index(round_no) == map_seasons.WINTER

    def days_to_winter(self, round_no: int) -> int | None:
        return map_seasons.days_to_winter(round_no)

    def half_way(self, round_no: int) -> bool:
        return map_seasons.half_way(round_no)

    def describe_season(self, round_no: int) -> str:
        return map_seasons.describe(round_no)

    def season_yield(self, place: str, round_no: int) -> float:
        return map_seasons.yields(place, round_no)

    def snow(self) -> int:
        return map_seasons.snow()

    def begin_snow(self, round_no: int) -> None:
        """A world that starts in winter starts under snow."""
        map_seasons.begin(round_no)

    def walk_energy(self, a: str, b: str) -> int:
        return map_paths.walk_energy(a, b)

    def hearing_places(self, key: str) -> set[str]:
        return map_hearing.hearing_places(key)

    def shout_places(self, key: str) -> set[str]:
        return map_hearing.shout_places(key)

    def weather(self, seed: int, round_no: int) -> str:
        return map_weather.weather_at(seed, round_no)

    def forecast(self, seed: int, round_no: int, days: int = 3) -> list[tuple[int, str]]:
        return map_weather.forecast(seed, round_no, days)

    def set_weather(self, kind: str, start: int, hours: int) -> None:
        map_weather.set_override(kind, start, hours)

    def weather_kinds(self) -> tuple[str, ...]:
        return map_weather.KINDS

    def describe_weather(self, kind: str) -> str:
        return map_weather.describe(kind)

    def hours_of(self, key: str) -> tuple[int, int] | None:
        return map_opening.hours_of(key)

    def set_hours(self, key: str, hours: tuple[int, int] | None) -> None:
        map_opening.set_hours(key, hours)

    def reset_hours(self, key: str) -> None:
        map_opening.reset_hours(key)

    def closed_reason(
        self, key: str, round_no: int, weather: str, closed_by_law: frozenset[str] = frozenset()
    ) -> str | None:
        return map_opening.closed_reason(key, round_no, weather, closed_by_law)

    def tools(self) -> tuple[ToolDef, ...]:
        return map_tools.TOOLS
