"""Facade of the economy domain: cash, the Treasury, buying food and care."""

from __future__ import annotations

from app.foundation.common_service.models.tools import ToolDef, TurnRun
from app.foundation.database_service.models import Body
from app.world.economy_service.functions import accounts as economy_accounts
from app.world.economy_service.functions import bank as economy_bank
from app.world.economy_service.functions import bank_requests as economy_bank_requests
from app.world.economy_service.functions import bank_tools as economy_bank_tools
from app.world.economy_service.functions import books as economy_books
from app.world.economy_service.functions import business_tools as economy_business_tools
from app.world.economy_service.functions import businesses as economy_businesses
from app.world.economy_service.functions import econ_rules as economy_rules
from app.world.economy_service.functions import ledger as economy_ledger
from app.world.economy_service.functions import payroll as economy_payroll
from app.world.economy_service.functions import public_works as economy_public_works
from app.world.economy_service.functions import relief as economy_relief
from app.world.economy_service.functions import shop_prices as economy_shop_prices
from app.world.economy_service.functions import tills as economy_tills
from app.world.economy_service.functions import tools as economy_tools
from app.world.economy_service.functions import workday as economy_workday
from app.world.economy_service.functions import works_fund as economy_works_fund

__all__ = ["EconomyManager"]


class EconomyManager:
    """Moves cash; stateless."""

    def spend(self, slug: str, amount: int, what: str) -> int:
        return economy_ledger.spend(slug, amount, what)

    def earn(self, slug: str, amount: int) -> int:
        return economy_ledger.earn(slug, amount)

    def transfer(self, payer: str, payee: str, amount: int, what: str) -> int:
        return economy_ledger.transfer(payer, payee, amount, what)

    def treasury(self) -> int:
        return economy_ledger.treasury()

    def treasury_add(self, amount: int) -> int:
        return economy_ledger.treasury_add(amount)

    def pay(self, payer: str, payee: str, amount: int, why: str) -> None:
        economy_accounts.pay(payer, payee, amount, why)

    def sale(self, buyer: str, seller: str, amount: int, why: str) -> int:
        return economy_accounts.sale(buyer, seller, amount, why)

    def import_purchase(self, buyer: str, price: int, round_no: int, why: str) -> int:
        return economy_accounts.import_purchase(buyer, price, round_no, why)

    def export_sale(self, seller: str, price: int, round_no: int, why: str) -> int:
        return economy_accounts.export_sale(seller, price, round_no, why)

    def works_fund(self) -> int:
        """The public works account: what is set aside for building contracts."""
        return economy_works_fund.balance()

    def money_supply(self) -> dict:
        return economy_accounts.money_supply()

    def trade_flows(self, round_no: int) -> dict:
        return economy_accounts.flows(round_no)

    def rules(self) -> dict:
        return economy_rules.get()

    def set_rules(self, **changes: object) -> dict:
        return economy_rules.set_rules(**changes)

    def garnish(self, slug: str, pay: int, round_no: int) -> int:
        return economy_bank.garnish(slug, pay, round_no)

    def bank_loans(self, slug: str, statuses: tuple[str, ...] = ("open",)) -> list[dict]:
        return economy_bank.loans_of(slug, statuses)

    def repay_bank(self, loan: dict, pay: int) -> bool:
        return economy_bank.receive(loan, pay)

    def bank_view(self) -> dict:
        return {"reserve": economy_bank.reserve(), "outstanding": economy_bank.outstanding(),
                "lendable": economy_bank.lendable(), "savings": economy_bank.savings(),
                "requests": economy_bank_requests.requests()}  # fmt: skip

    def add_debt(self, slug: str, amount: int) -> None:
        economy_payroll.add_debt(slug, amount)

    def shifts_today(self, slug: str, round_no: int, place: str | None = None) -> int:
        return economy_workday.shifts_today(slug, round_no, place)

    def day_share(self, slug: str, round_no: int, place: str | None = None) -> float:
        return economy_workday.day_share(slug, round_no, place)

    def upkeep_debts(self) -> dict:
        return economy_payroll.debts()

    def shop_price(self, place: str, item: str, base: int) -> int:
        return economy_shop_prices.get(place, item, base)

    def set_shop_price(self, place: str, item: str, price: int, base: int) -> tuple[int, int]:
        return economy_shop_prices.set_price(place, item, price, base)

    def override_price(self, place: str, item: str, price: int) -> None:
        economy_shop_prices.override(place, item, price)

    def meal_price(self, place: str) -> int:
        """What a hot meal costs a guest at the Kettle (``cafe``) or the Anchor (``tavern``)."""
        return economy_tools.meal_price(place)

    def serve_meal(self, buyer: str, place: str) -> tuple[str, int, Body]:
        """A hot meal bought and eaten at the Kettle or the Anchor: (dish, cash left, body)."""
        return economy_tools.serve_meal(buyer, place)

    def meal_kinds(self) -> tuple[str, ...]:
        """The goods on a kitchen's shelf that serve as a meal."""
        return economy_tools.FOOD

    def savings_of(self, slug: str) -> int:
        """What a villager has at the Bank."""
        return economy_bank.savings().get(slug, 0)

    def shop_owner(self, place: str) -> str | None:
        return economy_shop_prices.owner_of(place)

    def on_round(
        self,
        round_no: int,
        workplaces: dict[str, str],
        on_leave: set[str] | None = None,
        event: tuple | None = None,
    ) -> None:
        economy_payroll.on_round(round_no, workplaces, on_leave, event)
        economy_relief.on_round(round_no)
        economy_businesses.on_round(round_no)  # plan 39: after the wages

    def todo(self, slug: str, round_no: int, banker: str | None) -> list[str]:
        return (economy_payroll.todo(slug, round_no, banker) + economy_public_works.todo(slug)
                + economy_business_tools.todo(slug))  # fmt: skip

    # --- Public works (doc 34, O5) ---------------------------------------------------------

    def public_works_post(self, slug: str) -> str | None:
        return economy_public_works.post(slug)

    def public_works_harvest(self, goods: str, count: int) -> None:
        economy_public_works.harvest(goods, count)

    def flags(self, run: TurnRun, banker: str | None) -> set[str]:
        found = {"banker"} if banker and run.slug == banker else set()
        return found | economy_business_tools.flags(run)

    # --- Businesses (plan 39) --------------------------------------------------------------

    def payer(self, slug: str) -> str:
        """Who pays for a shopkeeper's stock and staff: the shop's till, or the villager."""
        return economy_tills.payer(slug)

    def hold(self, account: str, amount: int, why: str) -> None:
        """Take money out of an account, to be paid out or released later."""
        economy_accounts.hold(account, amount, why)

    def release(self, account: str, amount: int) -> None:
        economy_accounts.release(account, amount)

    def means(self, account: str) -> int:
        """What an account (a till or a villager) can pay now."""
        return economy_tills.means(account)

    def refund(self, slug: str, amount: int) -> int:
        """A keeper brought stock to a shop somebody else owns: the till pays for it."""
        return economy_books.refund(slug, amount)

    def businesses(self) -> list[dict]:
        return economy_businesses.view()

    def tools(self) -> tuple[ToolDef, ...]:
        return economy_tools.TOOLS + economy_bank_tools.TOOLS + economy_business_tools.TOOLS
