"""Facade of the item domain: inventories, the catalogue, recipes, place goods."""

from __future__ import annotations

from app.foundation.common_service.models.tools import ToolDef
from app.world.item_service.functions import catalogue as item_catalogue
from app.world.item_service.functions import inventory as item_inventory
from app.world.item_service.functions import kitchen as item_kitchen
from app.world.item_service.functions import shop_tools as item_shop_tools
from app.world.item_service.functions import tools_basic as item_tools_basic
from app.world.item_service.functions import tools_places as item_tools_places
from app.world.item_service.functions import tools_quarter as item_tools_quarter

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

    def pantry_todo(self, slug: str, round_no: int) -> list[str]:
        return item_kitchen.todo(slug, round_no)

    def pantry(self, slug: str) -> dict[str, int]:
        return item_kitchen.pantry(slug)

    def catalogue(self) -> list[dict]:
        return item_catalogue.all_kinds()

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
        )
