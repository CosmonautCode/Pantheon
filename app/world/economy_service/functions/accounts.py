"""The closed economy (plan 15): every euro moves between accounts. Only money that crosses
the island's edge (imports, exports, the Overseer's gifts and fines) is recorded as a money
flow; transfers inside the island are not. Accounts are villagers
(their cash), the Treasury, the public works account (``works_fund.py``), the Bank's reserve
and Altis, the one account outside the
island, reached only through the boat (and the Overseer's gifts, logged as from it). Each shop has
a till, an account of its own (``tills.py``).

``pay`` is the one way money moves. ``sale`` is a payment for goods or work, taxed at the
nation's tax rate. Trade with Altis is taxed by customs and counted each day.
"""

from __future__ import annotations

import json

from app.foundation.common_service import village_time
from app.foundation.common_service.models.tools import Refused
from app.foundation.database_service.repositories import bodies, metric_flows, town, world_state
from app.world.economy_service.functions import (
    bank,
    econ_rules,
    ledger,
    shop_prices,
    tills,
    works_fund,
)

__all__ = [
    "BANK", "MAINLAND", "TREASURY", "export_sale", "flows", "hold", "import_purchase",
    "money_supply", "pay", "release", "sale",
]  # fmt: skip

TREASURY, BANK, MAINLAND = "treasury", "bank", "mainland"


def _out(account: str, amount: int, why: str) -> None:
    if account == MAINLAND:
        return
    if account == TREASURY:
        ledger.treasury_add(-amount)
    elif account == works_fund.WORKS:
        works_fund.add(-amount)
    elif account == BANK:
        if bank.reserve() < amount:
            raise Refused(f"The Bank holds only €{bank.reserve()}.")
        bank.add_reserve(-amount)
    elif tills.is_till(account):
        tills.take(account, amount, why)
    else:
        ledger.spend(account, amount, why)


def _in(account: str, amount: int) -> None:
    if account == MAINLAND:
        return
    if account == TREASURY:
        ledger.treasury_add(amount)
    elif account == works_fund.WORKS:
        works_fund.add(amount)
    elif account == BANK:
        bank.add_reserve(amount)
    elif tills.is_till(account):
        tills.add(account, amount)
    else:
        ledger.earn(account, amount)


def pay(payer: str, payee: str, amount: int, why: str) -> None:
    """Move ``amount`` from ``payer`` to ``payee``. Refuses when the payer cannot pay."""
    if amount <= 0:
        return
    _out(payer, amount, why)
    _in(payee, amount)
    if MAINLAND in (payer, payee):  # money crossing the island's edge outside trade
        round_no = int(world_state.get_int("round", 0))
        if payer == MAINLAND:
            _count(round_no, gifts=amount)
            metric_flows.add(round_no, money_earned=amount)
        else:
            metric_flows.add(round_no, money_spent=amount)


def hold(account: str, amount: int, why: str) -> None:
    """Money set aside (a buy order): it is in no account until it is paid or released."""
    _out(account, amount, why)


def release(account: str, amount: int) -> None:
    _in(account, amount)


def _owed_tax(seller: str, amount: int) -> int:
    """T1 (doc 34): the tax is counted on the seller's takings over time, so small sales are
    taxed too (rounded on each sale, a €3 meal at 10% paid nothing). The part of a euro not
    yet due is kept until it adds up."""
    carry = json.loads(world_state.get("tax_carry") or "{}")
    owed = round(carry.get(seller, 0.0) + amount * _tax_rate() / 100, 6)
    whole = int(owed)
    carry[seller] = round(owed - whole, 4)
    world_state.set_value("tax_carry", json.dumps(carry))
    return whole


def sale(buyer: str, seller: str, amount: int, why: str) -> int:
    """The buyer pays the seller; the nation's tax on the seller's takings goes to the
    Treasury. Returns what the seller keeps. Under state jobs (doc 34) a shop's takings go to
    the Treasury."""
    if town.laws_of("state_jobs") and seller in shop_prices.owners():
        pay(buyer, TREASURY, amount, why)
        return 0
    into = tills.payer(seller)  # a shop's takings go into its till
    pay(buyer, into, amount, why)
    tax = _owed_tax(seller, amount) if seller not in (TREASURY, BANK, MAINLAND) else 0
    if tax:
        pay(into, TREASURY, min(tax, tills.means(into)), "Tax")
    return amount - tax


def _tax_rate() -> int:
    nations = json.loads(world_state.get("nations") or "{}")
    return int(nations.get("halden", {}).get("tax_rate", 0))


def _day_key(round_no: int) -> str:
    return f"trade_{village_time.day_of(round_no)}"


def flows(round_no: int) -> dict[str, int]:
    """Trade with Altis on ``round_no``'s day: imports, exports, customs, gifts."""
    return {"imports": 0, "exports": 0, "customs": 0, "gifts": 0,
            **json.loads(world_state.get(_day_key(round_no)) or "{}")}  # fmt: skip


def _count(round_no: int, **add: int) -> None:
    found = flows(round_no)
    for key, value in add.items():
        found[key] = found.get(key, 0) + value
    world_state.set_value(_day_key(round_no), json.dumps(found))


def import_purchase(buyer: str, price: int, round_no: int, why: str) -> int:
    """Buy from Altis: the price leaves the island, customs duty goes to the Treasury.
    Returns the total paid."""
    duty = round(price * float(econ_rules.get()["import_duty"]) / 100)
    pay(buyer, MAINLAND, price, why)
    if duty:
        pay(buyer, TREASURY, duty, "Customs duty")
    _count(round_no, imports=price, customs=duty)  # pay() above recorded the money leaving
    return price + duty


def export_sale(seller: str, price: int, round_no: int, why: str) -> int:
    """Sell to Altis: the price enters the island, export duty goes to the Treasury.
    Returns what the seller keeps."""
    duty = round(price * float(econ_rules.get()["export_duty"]) / 100)
    _in(seller, price)
    metric_flows.add(round_no, money_earned=price)
    if duty:
        pay(seller, TREASURY, duty, "Export duty")
    _count(round_no, exports=price, customs=duty)
    return price - duty


def money_supply() -> dict[str, int]:
    """All money on the island, by kind of account. Savings are the Bank's debt to savers, so
    they are part of the Bank's reserve, not counted again."""
    cash = sum(b.credits for b in bodies.all_bodies())
    treasury = ledger.treasury()
    reserve = bank.reserve()
    shops, works = tills.total(), works_fund.balance()
    return {"villagers": cash, "treasury": treasury, "bank": reserve, "shops": shops,
            "works": works, "total": cash + treasury + reserve + shops + works}  # fmt: skip
