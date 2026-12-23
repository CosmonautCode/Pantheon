"""Facade of the village domain: the clock, the population and the snapshot."""

from __future__ import annotations

from typing import Any

from app import defaults
from app.foundation.common_service import village_time
from app.foundation.common_service.agents import AgentProfile
from app.world.map_service import get_map_manager
from app.world.village_service.functions import boat as village_boat
from app.world.village_service.functions import calendar as village_calendar
from app.world.village_service.functions import clock as village_clock
from app.world.village_service.functions import closures as village_closures
from app.world.village_service.functions import conditions as village_conditions
from app.world.village_service.functions import hearths as village_hearths
from app.world.village_service.functions import housing as village_housing
from app.world.village_service.functions import log as village_log
from app.world.village_service.functions import market as village_market
from app.world.village_service.functions import overgrowth as village_overgrowth
from app.world.village_service.functions import populate as village_populate
from app.world.village_service.functions import prices as village_prices
from app.world.village_service.functions import regime_style as village_regime_style
from app.world.village_service.functions import replay as village_replay
from app.world.village_service.functions import snapshot as village_snapshot

__all__ = ["VillageManager"]


class VillageManager:
    """Reads and moves the world clock; stateless."""

    def government_style(self) -> str:
        """The government type the banners show."""
        return village_regime_style.style()

    def current_round(self) -> int:
        return village_clock.current_round()

    def advance(self) -> int:
        return village_clock.advance()

    def seed(self) -> int:
        return village_clock.seed()

    def set_seed(self, value: int) -> None:
        village_clock.set_seed(value)

    def is_paused(self) -> bool:
        return village_clock.is_paused()

    def set_paused(self, paused: bool) -> None:
        village_clock.set_paused(paused)

    def speed(self, default: float) -> float:
        return village_clock.speed(default)

    def set_speed(self, seconds: float) -> None:
        village_clock.set_speed(seconds)

    def populated(self) -> bool:
        return village_populate.populated()

    def apply_ties(self, added: list[str]) -> None:
        village_populate.apply_ties(added)

    def populate(self, profiles: list[AgentProfile]) -> list[str]:
        village_populate.rehome()
        added = village_populate.populate(profiles, village_clock.current_round())
        village_populate.arm_watchman()
        return added

    def snapshot(self, *, include_map: bool = True) -> dict[str, Any]:
        return village_snapshot.snapshot(include_map=include_map)

    def events_after(self, event_id: int, limit: int = 500) -> list[dict]:
        return village_log.after(event_id, limit)

    def latest_events(self, limit: int = 100) -> list[dict]:
        return village_log.latest(limit)

    def close_for(self, place: str, until_round: int) -> None:
        village_closures.close_for(place, until_round)

    def closed_now(self) -> set[str]:
        shut = village_closures.closed_now(village_clock.current_round())
        return shut | village_conditions.closed()

    def condition(self, place: str) -> int:
        return village_conditions.get(place)

    def change_condition(self, place: str, delta: int) -> int:
        return village_conditions.change(place, delta)

    def set_condition(self, place: str, value: int) -> int:
        return village_conditions.set_value(place, value)

    def describe_condition(self, place: str, name: str) -> str:
        return village_conditions.describe(place, name)

    def destroyed(self, place: str) -> bool:
        return village_conditions.destroyed(place)

    def overgrowth(self, place: str) -> int:
        return village_overgrowth.level(place)

    def clear_overgrowth(self, place: str, amount: int, round_no: int) -> int:
        return village_overgrowth.clear(place, amount, round_no)

    def paused_agents(self) -> set[str]:
        return village_clock.paused_agents()

    def set_agent_paused(self, slug: str, paused: bool) -> None:
        village_clock.set_agent_paused(slug, paused)

    def replay(self, round_no: int) -> dict[str, Any]:
        return village_replay.at_round(round_no)

    def boat_docked(self) -> bool:
        return village_boat.docked()

    async def on_round(self, round_no: int) -> None:
        village_boat.on_round(round_no)
        village_housing.settle(round_no)
        village_housing.leave_if_overdue(round_no, village_boat.docked(round_no))
        village_housing.name_houses()
        village_calendar.on_round(round_no)
        maps = get_map_manager()
        places = [p.key for p in maps.places()]  # houses wear too
        weather = maps.weather(village_clock.seed(), round_no)
        village_conditions.on_hour(places, weather, village_time.hour_of(round_no) == 0)
        village_overgrowth.on_hour(round_no)  # doc 35

    # --- Fires and firewood (plan 39) ------------------------------------------------------

    def warm(self, place: str, round_no: int) -> bool:
        return village_hearths.warm(place, round_no)

    def feed_fire(self, place: str, round_no: int) -> None:
        village_hearths.feed(place, round_no)

    def wood_pile(self) -> int:
        return village_hearths.pile()

    def add_wood(self, count: int) -> int:
        return village_hearths.add_wood(count)

    def take_wood(self) -> bool:
        return village_hearths.take_wood()

    # --- Housing (doc 34) ----------------------------------------------------------------

    def name_houses(self) -> None:
        """Call each house after who lives there (also when a world opens)."""
        village_housing.name_houses()

    def residents(self, home: int) -> list[str]:
        return village_housing.residents(home)

    def empty_houses(self) -> list[int]:
        return village_housing.empty_houses()

    def move_in(self, slug: str, home: int, round_no: int) -> None:
        village_housing.move_in(slug, home, round_no)

    def homeless(self) -> dict[str, int]:
        return village_housing.homeless()

    def calendar_active(self, name: str, round_no: int) -> bool:
        return village_calendar.active(name, round_no)

    def calendar_today(self, round_no: int) -> tuple | None:
        return village_calendar.today(round_no)

    def calendar_todo(self, round_no: int) -> list[str]:
        return village_calendar.todo(round_no)

    def price(self, key: str, base: int) -> int:
        return village_prices.price(key, base)

    def price_factors(self) -> dict[str, float]:
        return village_prices.factors()

    def set_price_factor(self, key: str, value: float) -> None:
        village_prices.set_factor(key, value)

    def map_key(self) -> str:
        return village_clock.map_key()

    def set_map_key(self, key: str) -> None:
        village_clock.set_map_key(key)

    def market_stock(self) -> dict[str, int]:
        return village_market.stock()

    def set_market_stock(self, values: dict[str, int]) -> dict[str, int]:
        return village_market.set_stock(values)

    def take_from_market(self, kind: str) -> bool:
        return village_market.take(kind)

    def add_to_market(self, kind: str, count: int = 1) -> None:
        village_market.add(kind, count)

    def boat_cargo(self) -> dict[str, int]:
        return village_market.cargo()

    def take_boat_cargo(self, kind: str) -> bool:
        return village_market.take_cargo(kind)

    def boat_manifest(self) -> dict[str, int]:
        return village_market.manifest()

    def set_boat_manifest(self, values: dict[str, int]) -> dict[str, int]:
        return village_market.set_manifest(values)

    def scarce(self, kind: str) -> bool:
        return village_market.stock().get(kind, 0) <= defaults.MARKET_SCARCE

    def plentiful(self, kind: str) -> bool:
        """Doc 34, O10: more than twice the stall's target; the price falls by a quarter."""
        target = defaults.MARKET_STOCK.get(kind, 0)
        return bool(target) and village_market.stock().get(kind, 0) > 2 * target

    def closed_until(self, place: str) -> int | None:
        return village_closures.until(place)
