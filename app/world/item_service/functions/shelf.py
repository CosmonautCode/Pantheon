"""A shopkeeper's shelf is not in their hands. When a shopkeeper tries to hand over or offer
food that is only on their shop's shelf, the refusal tells them how the shelf is sold: small
models learn more from the answer to a mistake than from the prompt."""

from __future__ import annotations

from app.foundation.database_service.repositories import items
from app.world.economy_service import get_economy_manager

__all__ = ["SHOPS", "hint"]

SHOPS = {"cafe": "the Kettle", "tavern": "the Anchor", "black_market": "the Black Market",
         "market": "your stall"}  # fmt: skip
_CAFE_HOW = (" Customers buy from it themselves with buy_meal. To feed someone yourself, use "
             "buy_meal with for_villager: free for you, it uses your stock.")  # fmt: skip


def hint(slug: str, kind: str) -> str:
    """The sentence to add to a refusal when ``kind`` is on ``slug``'s shop shelf, else ""."""
    if items.count(slug, kind, "shop") <= 0:
        return ""
    economy = get_economy_manager()
    shop = next((s for s in SHOPS if economy.shop_owner(s) == slug), None)
    where = SHOPS.get(shop or "", "your shop")
    how = _CAFE_HOW if shop == "cafe" else " Customers buy from it at your shop."
    return f" The {kind} is on {where}'s shelf, not in your hands, so you cannot hand it over.{how}"
