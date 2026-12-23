"""Facade of the item domain: inventories, the catalogue, recipes, place goods."""

from __future__ import annotations

from app.foundation.common_service.models.tools import ToolDef, TurnRun
from app.foundation.database_service.repositories import hall_store as item_hall_store
from app.world.item_service.functions import bar as item_bar
from app.world.item_service.functions import boat_trade as item_boat_trade
from app.world.item_service.functions import buy_orders as item_buy_orders
from app.world.item_service.functions import buying as item_buying
from app.world.item_service.functions import catalogue as item_catalogue
from app.world.item_service.functions import firewood as item_firewood
from app.world.item_service.functions import food_order as item_food_order
from app.world.item_service.functions import food_sources as item_food_sources
from app.world.item_service.functions import hunger as item_hunger
from app.world.item_service.functions import inventory as item_inventory
from app.world.item_service.functions import kitchen as item_kitchen
from app.world.item_service.functions import menu_price as item_menu_price
from app.world.item_service.functions import place_stock as item_place_stock
from app.world.item_service.functions import quality as item_quality
from app.world.item_service.functions import restock as item_restock
from app.world.item_service.functions import selling as item_selling
from app.world.item_service.functions import shelf as item_shelf
from app.world.item_service.functions import shop_tools as item_shop_tools
from app.world.item_service.functions import tools_basic as item_tools_basic
from app.world.item_service.functions import tools_places as item_tools_places
from app.world.item_service.functions import tools_quarter as item_tools_quarter
from app.world.item_service.functions import trade as item_trade

__all__ = ["ItemManager"]


class ItemManager:
    """Moves items between agents; stateless."""

    def describe(self, slug: str, held_in: str = "hand") -> str:
        return item_inventory.describe(slug, held_in)

    def carried(self, slug: str) -> dict[str, int]:
        return dict(item_inventory.carried(slug))

    def grant(self, slug: str, kind: str, count: int = 1, made: str = "plain") -> int:
        """``made``: plain, good or fine (plan 39)."""
        return item_inventory.grant(slug, kind, count, made)

    def quality_for(self, maker: str) -> str:
        """How well this villager makes things now."""
        return item_quality.of_maker(maker)

    def take(self, slug: str, kind: str) -> int:
        return item_inventory.take(slug, kind)

    def give(self, giver: str, receiver: str, kind: str) -> None:
        item_inventory.give(giver, receiver, kind)

    def delete_custom(self, kind: str) -> bool:
        return item_catalogue.delete_custom(kind)

    def is_food(self, kind: str) -> bool:
        return item_catalogue.is_food(kind)

    def shelf_hint(self, slug: str, kind: str) -> str:
        return item_shelf.hint(slug, kind)

    def carry_limit(self, slug: str) -> int:
        return item_inventory.carry_limit(slug)

    def hall_count(self, kind: str) -> int:
        """How many of ``kind`` the Government Hall's store holds."""
        return item_hall_store.count(kind)

    def hall_put(self, kind: str, number: int) -> None:
        item_hall_store.put(kind, number)

    def hall_take(self, kind: str, number: int, to: str | None = None) -> int:
        return item_hall_store.take(kind, number, to)

    def place_stock(self, place: str) -> dict[str, int]:
        return item_place_stock.stock_of(place)

    def set_place_stock(self, place: str, counts: dict[str, int]) -> dict[str, int]:
        return item_place_stock.set_stock(place, counts)

    def set_place_prices(self, place: str, prices: dict[str, int]) -> None:
        item_place_stock.set_prices(place, prices)

    async def on_round(self, round_no: int) -> None:
        item_shop_tools.seed_shelves()
        item_restock.standing_order(round_no)  # doc 34, O4: once a day while the boat is in
        item_food_order.order(round_no)  # then food enough that the balance is not below zero
        item_menu_price.update()  # doc 34, O10
        item_firewood.on_round(round_no)  # plan 39: fires in winter, the Clerk's count in autumn

    def flags(self, run: TurnRun) -> set[str]:
        return item_firewood.flags(run)

    def cut_wood(self, slug: str, count: int, round_no: int, *, paid: bool) -> str:
        """A winter shift: wood for the village pile. Returns a note for the worker."""
        return item_firewood.cut(slug, count, round_no, paid=paid)

    def stores(self) -> dict[str, int]:
        """Days of food and firewood in the village."""
        return item_firewood.stores()

    def urgent_todo(self, slug: str, round_no: int) -> list[str]:
        """Hunger and an empty kitchen: kept near the top, where the to-do is never cut."""
        return (item_hunger.todo(slug, round_no) + item_firewood.todo(slug, round_no)
                + item_selling.shelf_todo(slug))  # fmt: skip

    def eat_here(self, slug: str) -> str | None:
        return item_food_sources.eat_here(slug)

    def where_to_eat(self, slug: str, round_no: int) -> str:
        return item_food_sources.where(slug, round_no)

    def stall_line(self, slug: str) -> str:
        return item_food_sources.stall_line(slug)

    def stall_hint(self, slug: str, text: str) -> str:
        return item_food_sources.stall_hint(slug, text)

    def drinks(self) -> int:
        return item_bar.count()

    def refill_bar(self) -> int:
        return item_bar.refill()

    def pantry_todo(self, slug: str, round_no: int) -> list[str]:
        return (item_kitchen.todo(slug, round_no)
                + item_buy_orders.todo(slug)
                + item_boat_trade.trader_todo(slug, round_no)
                + item_selling.todo(slug, round_no))  # fmt: skip

    def pantry(self, slug: str) -> dict[str, int]:
        return item_kitchen.pantry(slug)

    def catalogue(self) -> list[dict]:
        return item_catalogue.all_kinds()

    def wholesale_price(self, kind: str) -> int:
        return item_boat_trade.wholesale_price(kind)

    def known(self, kind: str) -> str | None:
        found = item_catalogue.get(kind)
        return found.kind if found else None

    def tools(self) -> tuple[ToolDef, ...]:
        return (
            item_tools_basic.TOOLS
            + item_tools_places.TOOLS
            + item_tools_quarter.TOOLS
            + item_shop_tools.TOOLS
            + item_kitchen.TOOLS
            + item_trade.TOOLS
            + item_buying.TOOLS
            + item_boat_trade.TOOLS
            + item_restock.TOOLS
            + item_buy_orders.TOOLS
            + item_firewood.TOOLS
        )
