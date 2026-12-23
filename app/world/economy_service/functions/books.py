"""The books of a shop (plan 39, feature 9): what its keeper lives on during the day, and at 18:00
the keeper's wage, the profit and to whom it goes. A shop pays no rent (the user's decision of
2026-12-23): a shop of the Treasury gives all its profit to its keeper, a shop somebody bought gives
it to them. Three days in a row without its wages paid bring an auction.
"""

from __future__ import annotations

from app.foundation.common_service import village_time
from app.foundation.database_service.repositories import bodies, events
from app.foundation.database_service.repositories import jobs as register
from app.world.economy_service.functions import accounts, econ_rules, tills, workday

__all__ = ["CLOSES", "close", "pocket_money", "refund"]

CLOSES = 18  # the hour the day's books are closed, after the wages
FLOAT, POCKET = 20, 10  # kept in the till for stock; what a keeper takes when their pocket is empty
MISSES, AUCTION_HOURS = 3, 24
KEPT_DAYS = 14


def pocket_money() -> None:
    """A keeper with an empty pocket takes a little out of the till, to live on."""
    for place, shop in tills.load().items():
        keeper = register.keeper_of(place)
        body = bodies.get(keeper) if keeper else None
        if body and not body.is_dead and body.credits < POCKET and shop["till"]:
            accounts.pay(tills.account(place), keeper, min(shop["till"], POCKET - body.credits),
                         "Pocket money")


def refund(keeper: str, amount: int) -> int:
    """What a till pays a keeper for stock bought from their own pocket, when the profit is not
    theirs. Returns what was paid."""
    place = tills.kept_by(keeper)
    shop = tills.load()[place] if place else None
    if shop is None or shop["owner"] in (keeper, tills.PUBLIC):
        return 0
    paid = min(amount, shop["till"])
    accounts.pay(tills.account(place), keeper, paid, "Stock")
    return paid


def _wages_missed(place: str, round_no: int) -> bool:
    return any(e["place"] == place for e in events.since(round_no, frozenset({"wage_unpaid"})))


def close(place: str, name: str, round_no: int) -> None:
    """The books of one shop: the keeper's wage, the profit, and a bad day counted."""
    keeper, shop, till = register.keeper_of(place), tills.load()[place], tills.account(place)
    if keeper is None:
        return
    owner, missed = shop["owner"], _wages_missed(place, round_no)
    if owner not in (keeper, tills.PUBLIC):  # an owner who does not work there pays the keeper
        wage = round(int(econ_rules.get()["wage"]) * workday.day_share(keeper, round_no, place))
        missed |= not _due(till, keeper, wage, shop["till"])
    books = tills.load()[place]  # before the profit leaves
    profit = max(0, books["till"] - FLOAT)
    accounts.pay(till, keeper if owner == tills.PUBLIC else owner, profit, "The profit")
    found = tills.load()
    shop = found[place]
    day = {"day": village_time.day_of(round_no), "in": books["in"], "out": books["out"],
           "profit": profit}  # fmt: skip
    shop["days"] = [*shop["days"], day][-KEPT_DAYS:]
    shop.update({"in": 0, "out": 0, "missed": shop["missed"] + 1 if missed else 0})
    if shop["missed"] >= MISSES and not shop["auction"]:
        shop.update(auction={"until": round_no + AUCTION_HOURS, "bids": {}}, price=None)
        events.append(round_no, "business_failed", actor="clerk", place=place,
                      text=f"{name} has not paid its wages for {MISSES} days. The Bank sells it: "
                      f"bids until {village_time.label(round_no + AUCTION_HOURS)}.",
                      data={"reach": "village", "public_record": True})  # fmt: skip
    tills.save(found)


def _due(till: str, to: str, amount: int, has: int) -> bool:
    if has < amount:
        return False
    accounts.pay(till, to, amount, "The keeper's wage")
    return True
