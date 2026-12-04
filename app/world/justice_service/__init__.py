"""Justice: complaints, the Warden's rulings, detention (doc 05 section 8)."""

from app.world.justice_service.service import JusticeManager

__all__ = ["JusticeManager", "get_justice_manager"]

_manager = JusticeManager()


def get_justice_manager() -> JusticeManager:
    return _manager
