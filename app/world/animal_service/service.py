"""Facade of the animal domain: the Farm's goats and hens, and pets."""

from __future__ import annotations

from typing import Any

from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.world.animal_service.functions import farm as animal_farm
from app.world.animal_service.functions import pets as animal_pets
from app.world.item_service import get_item_manager
from app.world.village_service import get_village_manager

__all__ = ["AnimalManager"]


class AnimalManager:
    """Keeps the animals; stateless."""

    def settle(self, round_no: int) -> None:
        """A new or opened world: the herd and the first pet are there before the first hour."""
        animal_farm.settle()
        animal_pets.settle(round_no)

    async def on_round(self, round_no: int) -> None:
        animal_farm.give(round_no, self._grant)
        animal_pets.on_round(round_no, get_village_manager().boat_docked())

    @staticmethod
    def _grant(keeper: str | None, kind: str, count: int) -> None:
        """To the Farm's keeper, or to the Market stall when the Farm has none (or hands full)."""
        items, made = get_item_manager(), 0
        if keeper:
            try:
                made = items.grant(keeper, kind, count)
            except Refused:  # hands full: it all goes to the stall
                made = 0
        if count > made:
            get_village_manager().add_to_market(kind, count - made)

    def view(self) -> dict[str, Any]:
        """For the map: the Farm's herd and every pet with where it is."""
        pets = [{**p, "at": animal_pets.where(p)} for p in animal_pets.load()]
        return {"farm": animal_farm.load(), "pets": pets}

    def flags(self, run: TurnRun) -> set[str]:
        return animal_pets.flags(run)

    def todo(self, slug: str) -> list[str]:
        return animal_pets.todo(slug)

    def tools(self) -> tuple[ToolDef, ...]:
        return animal_pets.TOOLS
