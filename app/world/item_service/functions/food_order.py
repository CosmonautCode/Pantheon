"""Food stays at least net neutral (the day-4 review). Once a day, after the trader's restock
while the boat is in, the village's food balance so far is checked: made here, brought by the
boat and bought in, minus eaten (``metric_flows.balance``). Below zero, the boat brings that
much more food for the Market stall, up to ``MAX_ORDER`` a day: staples in turn, at the
wholesale price, paid by the trader down to his float and then by the Treasury. So the balance
cannot keep falling, whatever the villagers make or eat."""

from __future__ import annotations

from app.foundation.common_service import agents, village_time
from app.foundation.common_service.models.tools import Refused
from app.foundation.database_service.repositories import bodies, events, metric_flows, world_state
from app.world.economy_service import get_economy_manager
from app.world.item_service.functions import boat_trade, restock
from app.world.village_service import get_village_manager

__all__ = ["KINDS", "MAX_ORDER", "TREASURY", "order"]

KINDS = ("bread", "vegetables", "fish", "apple")  # staples, ordered in turn
MAX_ORDER = 40  # most food the boat brings this way in a day
TREASURY = "treasury"


def _payer(trader: str | None, price: int) -> str:
    body = bodies.get(trader) if trader else None
    economy = get_economy_manager()
    if body and not body.is_dead and (
        economy.means(economy.payer(body.slug)) - round(price * 1.1) >= restock.FLOAT
    ):
        return body.slug
    return TREASURY


def order(round_no: int) -> dict[str, int]:
    """Bring the food the village is short of. Returns the food brought, by kind."""
    village, economy = get_village_manager(), get_economy_manager()
    day = village_time.day_of(round_no)
    if not village.boat_docked() or world_state.get_int("food_order_day", -1) == day:
        return {}
    world_state.set_value("food_order_day", day)
    short = min(MAX_ORDER, -metric_flows.balance())
    trader, brought, paid = economy.shop_owner("market"), {}, {}
    for i in range(max(0, short)):
        kind = KINDS[i % len(KINDS)]
        price = boat_trade.wholesale_price(kind)
        payer = _payer(trader, price)
        try:
            who = payer if payer == TREASURY else economy.payer(payer)
            cost = economy.import_purchase(who, price, round_no, f"Food order: {kind}")
        except Refused:
            break  # neither the trader nor the Treasury can pay
        village.add_to_market(kind)
        brought[kind] = brought.get(kind, 0) + 1
        paid[payer] = paid.get(payer, 0) + cost
    if not brought:
        return {}
    metric_flows.add(round_no, food_brought=sum(brought.values()))
    listed = ", ".join(f"{n} {k}" for k, n in brought.items())
    who = " and ".join(f"{'the Treasury' if p == TREASURY else agents.name_of(p)} €{n}"
                       for p, n in paid.items())  # fmt: skip
    events.append(round_no, "food_order", actor="boat", place="market",
                  text=f"The village ate more food than it made and brought in, so the boat "
                  f"brought more for the Market: {listed}. Paid by {who}.",
                  data={"reach": "village", "bought": brought, "paid": paid})  # fmt: skip
    return brought
