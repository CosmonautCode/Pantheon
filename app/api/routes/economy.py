"""The Economy page's controls: Market stock, the boat's cargo, item prices."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.world.economy_service import get_economy_manager
from app.world.governance_service import get_governance_manager
from app.world.item_service import get_item_manager
from app.world.map_service import get_map_manager
from app.world.needs_service import get_needs_manager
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


class BuildingChange(BaseModel):
    place: str
    condition: int | None = Field(None, ge=0, le=100)
    open_from: int | None = Field(None, ge=0, le=23)
    open_until: int | None = Field(None, ge=1, le=24)
    always_open: bool = False
    closed_hours: int | None = Field(None, ge=0, le=240)  # 0 opens it now


@router.post("/building")
async def change_building(body: BuildingChange) -> dict:
    maps, village = get_map_manager(), get_village_manager()
    place = maps.place(body.place)
    if place is None:
        raise HTTPException(404, f"no place called {body.place}")
    if place.kind == "home" and (body.always_open or body.open_from is not None
                                 or body.closed_hours is not None):  # fmt: skip
        raise HTTPException(422, "a house has no opening hours")
    if body.condition is not None:
        village.set_condition(place.key, body.condition)
    if body.always_open:
        maps.set_hours(place.key, None)
    elif body.open_from is not None and body.open_until is not None:
        if body.open_from >= body.open_until:
            raise HTTPException(422, "opening must be before closing")
        maps.set_hours(place.key, (body.open_from, body.open_until))
    if body.closed_hours is not None:
        village.close_for(place.key, village.current_round() + body.closed_hours)
    return {"place": place.key, "condition": village.condition(place.key),
            "hours": maps.hours_of(place.key)}  # fmt: skip


@router.delete("/item/{kind}")
async def delete_item(kind: str) -> dict:
    village = get_village_manager()
    if not get_item_manager().delete_custom(kind):
        raise HTTPException(404, f"{kind} is not an item you created (built-in items stay)")
    for read, write in ((village.market_stock, village.set_market_stock),
                        (village.boat_manifest, village.set_boat_manifest)):  # fmt: skip
        write({k: v for k, v in read().items() if k != kind})
    return {"deleted": kind}


class VoteRules(BaseModel):
    open_hours: int | None = Field(None, ge=1, le=168)
    pass_share: float | None = Field(None, ge=0, le=0.99)  # more than this share of votes cast
    reminders: bool | None = None
    term_days: int | None = Field(None, ge=1, le=60)
    decrees_allowed: bool | None = None
    petition_share: float | None = Field(None, ge=0.1, le=0.95)
    mandatory: bool | None = None
    absence_fine: int | None = Field(None, ge=0, le=50)


@router.post("/vote_rules")
async def change_vote_rules(body: VoteRules) -> dict:
    return get_governance_manager().set_vote_rules(**body.model_dump(exclude_none=True))


class SleepRules(BaseModel):
    bed_from: int | None = Field(None, ge=0, le=23)  # bedtime starts at this hour
    bed_to: int | None = Field(None, ge=0, le=23)  # and ends at this hour
    faint_wake: int | None = Field(None, ge=1, le=100)  # a fainted villager wakes at this energy


@router.post("/sleep_rules")
async def change_sleep_rules(body: SleepRules) -> dict:
    return get_needs_manager().set_sleep_rules(**body.model_dump(exclude_none=True))


class EconRules(BaseModel):
    wage: int | None = Field(None, ge=0, le=100)
    meal: int | None = Field(None, ge=0, le=100)
    upkeep: int | None = Field(None, ge=0, le=100)
    salary: int | None = Field(None, ge=0, le=500)
    public_jobs: list[str] | None = None
    mayor_salary: int | None = Field(None, ge=0, le=500)
    councillor_salary: int | None = Field(None, ge=0, le=500)
    bank_capital: int | None = Field(None, ge=0, le=100000)
    loan_interest: int | None = Field(None, ge=0, le=100)
    max_loan: int | None = Field(None, ge=1, le=100000)
    lend_share: float | None = Field(None, ge=0, le=1)
    savings_rate: int | None = Field(None, ge=0, le=20)
    import_duty: int | None = Field(None, ge=0, le=100)
    export_duty: int | None = Field(None, ge=0, le=100)
    stall_fee: int | None = Field(None, ge=0, le=20)
    boat_buys: int | None = Field(None, ge=0, le=100)


@router.post("/rules")
async def change_econ_rules(body: EconRules) -> dict:
    return get_economy_manager().set_rules(**body.model_dump(exclude_none=True))


class PlaceChange(BaseModel):
    stock: dict[str, int] | None = None  # item: how many the building holds
    prices: dict[str, int] | None = None  # item (or "meal", "drink"): the price there


@router.post("/place/{key}")
async def change_place(key: str, body: PlaceChange) -> dict:
    items = get_item_manager()
    if get_map_manager().place(key) is None:
        raise HTTPException(404, f"no place called {key}")
    try:
        if body.stock is not None:
            items.set_place_stock(key, body.stock)
    except ValueError as err:
        raise HTTPException(422, str(err)) from err
    if body.prices:
        items.set_place_prices(key, body.prices)
    return {"stock": items.place_stock(key)}
