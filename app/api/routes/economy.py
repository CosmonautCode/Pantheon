"""The Economy page's controls: Market stock, the boat's cargo, item prices."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.world.item_service import get_item_manager
from app.world.village_service import get_village_manager

__all__ = ["router"]

router = APIRouter(prefix="/api/economy")


class MarketChange(BaseModel):
    stock: dict[str, int] | None = None  # kind: how many on the stalls
    manifest: dict[str, int] | None = None  # kind: how many the boat brings each docking
    prices: dict[str, int] | None = None  # kind: price in pounds


@router.post("/market")
async def change_market(body: MarketChange) -> dict:
    village = get_village_manager()
    known = {i["kind"]: i["price"] for i in get_item_manager().catalogue()}
    for values in (body.stock, body.manifest, body.prices):
        unknown = set(values or {}) - set(known)
        if unknown:
            raise HTTPException(422, f"unknown items: {', '.join(sorted(unknown))}")
    if body.stock is not None:
        village.set_market_stock(body.stock)
    if body.manifest is not None:
        village.set_boat_manifest(body.manifest)
    for kind, price in (body.prices or {}).items():
        village.set_price_factor(kind, max(0, price) / max(1, known[kind]))
    return {"stock": village.market_stock(), "manifest": village.boat_manifest(),
            "factors": village.price_factors()}  # fmt: skip
