"""Who owns a shop (plan 39, feature 9): buying one, selling it, leaving it to an heir, and the
Bank's auction of one that failed. Whoever owns a shop takes its profit; the Treasury lets its
keeper keep it. An owner who does not work there pays the keeper a wage.
"""

from __future__ import annotations

import json
from typing import Any

from app.foundation.common_service import agents, village_time
from app.foundation.common_service.models.tools import Refused
from app.foundation.database_service.repositories import bodies, events, relationships, world_state
from app.foundation.database_service.repositories import jobs as register
from app.world.economy_service.functions import accounts, bank, books, tills
from app.world.map_service import get_map_manager

__all__ = ["LEAST_BID", "bid", "buy", "name_of", "offer", "on_round", "price_of", "value", "view"]

LEAST_BID = 20
CHEAPEST, DEAREST, NEW_PRICE, DAYS_OF_PROFIT = 40, 300, 60, 6
LOAN_SHARE, LOAN_DAYS = 0.6, 7


def name_of(place: str) -> str:
    found = get_map_manager().place(place)
    return found.name if found else place


def _who(slug: str) -> str:
    return "the Treasury" if slug == tills.PUBLIC else agents.name_of(slug)


def _say(round_no: int, kind: str, place: str, text: str, actor: str | None = None) -> None:
    events.append(round_no, kind, actor=actor or "clerk", place=place, text=text,
                  data={"reach": "village", "public_record": True})  # fmt: skip


def value(shop: dict[str, Any]) -> int:
    """What the shop is worth: some days of its usual profit."""
    last = [d["profit"] for d in shop["days"][-5:]]
    if not last:
        return NEW_PRICE
    return max(CHEAPEST, min(DEAREST, round(DAYS_OF_PROFIT * sum(last) / len(last))))


def price_of(shop: dict[str, Any]) -> int | None:
    """What it costs to buy it now; ``None`` when it is not for sale."""
    if shop["auction"]:
        return None
    return value(shop) if shop["owner"] == tills.PUBLIC else shop["price"]


# --- Buying and selling --------------------------------------------------------------------


def buy(slug: str, place: str, round_no: int) -> str:
    """Pay for it, with a Bank loan for up to 60% when the cash is short. Raises ``Refused``."""
    shop, name = tills.load()[place], name_of(place)
    price = price_of(shop)
    if price is None or shop["owner"] == slug:
        raise Refused(f"{name} is not for sale.")
    cash, note = bodies.get(slug).credits, ""
    if cash < price:
        short = max(10, price - cash)
        if short > LOAN_SHARE * price:
            raise Refused(f"{name} costs €{price}. The Bank lends at most 60% of it, and you have "
                          f"€{cash}.")  # fmt: skip
        if bank.loans_of(slug):
            raise Refused(f"{name} costs €{price}, and you still owe the Bank.")
        bank.make_loan(slug, short, LOAN_DAYS, round_no)
        note = f" The Bank lent you €{short} of it, for {LOAN_DAYS} days."
    seller = shop["owner"]
    accounts.pay(slug, seller, price, name)
    _hand_to(place, slug)
    text = f"{agents.name_of(slug)} bought {name} from {_who(seller)} for €{price}."
    _say(round_no, "business_sold", place, text, slug)
    return f"{name} is yours, for €{price}.{note} Its profit is paid to you at 18:00 each day."


def _hand_to(place: str, owner: str) -> None:
    found = tills.load()
    found[place].update(owner=owner, price=None, missed=0, auction=None)
    tills.save(found)


def offer(slug: str, place: str, price: int, round_no: int) -> str:
    """The owner puts it up for sale, or with a price of 0 takes it back."""
    found = tills.load()
    shop, name = found[place], name_of(place)
    if shop["owner"] != slug:
        raise Refused(f"{name} is not yours to sell.")
    top = 3 * value(shop)
    if not 0 <= price <= top:
        raise Refused(f"Ask from €1 to €{top}, or 0 to keep it.")
    shop["price"] = price or None
    tills.save(found)
    if not price:
        return f"You keep {name}."
    _say(round_no, "business_offered", place,
         f"{agents.name_of(slug)} sells {name} for €{price}.", slug)  # fmt: skip
    return f"{name} is for sale at €{price}."


def bid(slug: str, place: str, amount: int) -> str:
    found = tills.load()
    sale = found[place]["auction"]
    if not sale:
        raise Refused(f"There is no auction of {name_of(place)}.")
    best = max(sale["bids"].values(), default=LEAST_BID - 1)
    if amount <= best or bodies.get(slug).credits < amount:
        raise Refused(f"Bid more than €{best}, and no more than you carry.")
    sale["bids"][slug] = amount
    tills.save(found)
    return f"You bid €{amount} for {name_of(place)}. It closes {village_time.label(sale['until'])}."


# --- Each hour ------------------------------------------------------------------------------


def _heir(slug: str) -> str:
    """Husband or wife, else whoever the dead felt closest to, else the Treasury."""
    living = {b.slug for b in bodies.living() if b.status not in ("away", "zombie")}
    for pair in json.loads(world_state.get("marriages") or "[]"):
        if slug in (pair["a"], pair["b"]):
            other = pair["b"] if pair["a"] == slug else pair["a"]
            if other in living:
                return other
    with agents.use(slug):
        near = [(r["feeling"], r["other"]) for r in relationships.all_rows()
                if r["other"] in living and r["feeling"] >= 50]  # fmt: skip
    return max(near)[1] if near else tills.PUBLIC


def _inherit(round_no: int) -> None:
    for place, shop in tills.load().items():
        owner = shop["owner"]
        body = bodies.get(owner) if owner != tills.PUBLIC else None
        if owner == tills.PUBLIC or (body and not body.is_dead and body.status != "away"):
            continue
        heir = _heir(owner) if body else tills.PUBLIC
        _hand_to(place, heir)
        _say(round_no, "business_inherited", place,
             f"{name_of(place)} passes from {agents.name_of(owner)} to {_who(heir)}.")  # fmt: skip


def _settle_auctions(round_no: int) -> None:
    for place, shop in tills.load().items():
        sale = shop["auction"]
        if not sale or round_no < sale["until"]:
            continue
        name, winner = name_of(place), tills.PUBLIC
        for slug, amount in sorted(sale["bids"].items(), key=lambda b: -b[1]):
            body = bodies.get(slug)
            if body and not body.is_dead and body.credits >= amount:
                accounts.pay(slug, shop["owner"], amount, name)
                winner = slug
                text = f"{agents.name_of(slug)} wins {name} at the auction for €{amount}."
                break
        else:
            text = f"Nobody bought {name} at the auction. It goes back to the Treasury."
        _hand_to(place, winner)
        _say(round_no, "business_sold", place, text)


def on_round(round_no: int) -> None:
    if not tills.active():
        return
    _inherit(round_no)
    _settle_auctions(round_no)
    books.pocket_money()
    if village_time.hour_of(round_no) == books.CLOSES:
        for place in tills.KINDS:
            books.close(place, name_of(place), round_no)


def view() -> list[dict[str, Any]]:
    """For the Desk. Empty in a world without businesses."""
    if not tills.active():
        return []
    return [{"place": place, "name": name_of(place), "keeper": register.keeper_of(place),
             "value": value(shop), "asks": price_of(shop), **shop}
            for place, shop in tills.load().items() if get_map_manager().exists(place)]  # fmt: skip
