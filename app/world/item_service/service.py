"""Facade of the item domain: inventories, the catalogue, recipes, place goods."""

from __future__ import annotations

from app.foundation.common_service.models.tools import ToolDef
from app.world.item_service.functions import boat_trade as item_boat_trade
from app.world.item_service.functions import buy_orders as item_buy_orders
from app.world.item_service.functions import catalogue as item_catalogue
from app.world.item_service.functions import hunger as item_hunger
from app.world.item_service.functions import inventory as item_inventory
from app.world.item_service.functions import kitchen as item_kitchen
from app.world.item_service.functions import menu_price as item_menu_price
from app.world.item_service.functions import place_stock as item_place_stock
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

    def grant(self, slug: str, kind: str, count: int = 1) -> int:
        return item_inventory.grant(slug, kind, count)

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

    def place_stock(self, place: str) -> dict[str, int]:
        return item_place_stock.stock_of(place)

    def set_place_stock(self, place: str, counts: dict[str, int]) -> dict[str, int]:
        return item_place_stock.set_stock(place, counts)

    def set_place_prices(self, place: str, prices: dict[str, int]) -> None:
        item_place_stock.set_prices(place, prices)

    async def on_round(self, round_no: int) -> None:
        item_shop_tools.seed_shelves()
        item_restock.standing_order(round_no)  # doc 34, O4: once a day while the boat is in
        item_menu_price.update()  # doc 34, O10

    def pantry_todo(self, slug: str, round_no: int) -> list[str]:
        return (item_hunger.todo(slug, round_no) + item_kitchen.todo(slug, round_no)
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
            + item_boat_trade.TOOLS
            + item_restock.TOOLS
            + item_buy_orders.TOOLS
        )
