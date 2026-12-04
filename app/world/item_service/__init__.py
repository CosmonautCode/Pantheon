"""Items: what agents carry, eat, make, buy and sell (doc 04)."""

from app.world.item_service.service import ItemManager

__all__ = ["ItemManager", "get_item_manager"]

_manager = ItemManager()


def get_item_manager() -> ItemManager:
    return _manager
