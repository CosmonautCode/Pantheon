"""Facade of the construction domain: contracts, sites, and the map changes they make."""

from __future__ import annotations

from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.world.construction_service.functions import cancel_tools as build_cancel_tools
from app.world.construction_service.functions import contracts as build_contracts
from app.world.construction_service.functions import kinds as build_kinds
from app.world.construction_service.functions import ledger as build_ledger
from app.world.construction_service.functions import overlap as build_overlap
from app.world.construction_service.functions import payments as build_payments
from app.world.construction_service.functions import place_add as build_place_add
from app.world.construction_service.functions import site_names as build_site_names
from app.world.construction_service.functions import sites as build_sites
from app.world.construction_service.functions import tools as build_tools
from app.world.map_service import MapData

__all__ = ["ConstructionManager"]


class ConstructionManager:
    """Building contracts; stateless."""

    def check(self, kind: str, wage: int = 14, foreman_wage: int | None = None) -> int:
        """The budget building ``kind`` needs at these daily wages. Raises ``Refused`` when it
        cannot be built."""
        return build_contracts.check(kind, wage, foreman_wage)[2]

    def open(self, kind: str, foreman: str | None, wage: int, round_no: int,
             foreman_wage: int | None = None) -> dict:  # fmt: skip
        return build_contracts.open_(kind, foreman, wage, round_no, foreman_wage=foreman_wage)

    def cancel(self, contract_id: int, round_no: int, by: str | None, why: str = "") -> str:
        """End a project: its unspent budget goes back to the Treasury. Raises ``Refused``."""
        return build_payments.cancel(contract_id, round_no, by, why)

    def build_now(self, kind: str, round_no: int, at: tuple[int, int] | None = None) -> str:
        """The Overseer: the place stands at once. ``at`` is the top-left tile the Overseer
        chose on the map; without it, the best free site. A ruin is rebuilt where it stands.
        Raises ``Refused`` when it cannot be built (there)."""
        cost, rebuild, _budget = build_contracts.check(kind)
        spot = None
        if at is not None and not rebuild:
            try:
                spot = build_sites.at(at[0], at[1], cost.w, cost.h)
            except ValueError as err:
                raise Refused(str(err)) from err
        contract = build_contracts.open_(kind, None, 14, round_no, site=spot)
        if contract["status"] == "site":
            build_contracts.choose_site(contract["id"], 1, None, round_no)
            contract = build_contracts.get(contract["id"])
        where = f" It stands {contract['chosen']['name']}." if contract.get("chosen") else ""
        return build_payments.finish(contract, round_no) + where

    def buildable(self) -> list[dict]:
        """For the Overseer page: every kind the island lacks (or has in ruins), and houses."""
        return build_kinds.buildable()

    def lacking(self) -> set[str]:
        """The kinds of place the island has never had, so someone may dream of them."""
        return {k["key"] for k in build_kinds.buildable() if not k["rebuild"]} - {build_kinds.HOME}

    def room(self) -> int:
        """What the Treasury can set aside for building without dipping into its reserve."""
        return build_kinds.room()

    def room_text(self) -> str:
        """What the Treasury can set aside for building, above its reserve."""
        return build_kinds.room_text()

    def contracts(self) -> list[dict]:
        return build_contracts.all_()

    def overlay(self, data: MapData) -> MapData:
        return build_place_add.overlay(data)

    def name_sites(self) -> None:
        """Call each building site after what will stand there (after the map is laid out)."""
        build_site_names.apply(build_contracts.active())

    async def on_round(self, round_no: int) -> None:
        build_ledger.adopt()  # an older save's budgets go into the public works account
        build_overlap.separate(round_no)  # an older save's overlapping sites move apart
        build_site_names.apply(build_contracts.active())

    def flags(self, run: TurnRun) -> set[str]:
        return build_tools.flags(run)

    def todo(self, slug: str) -> list[str]:
        return build_tools.todo(slug)

    def tools(self) -> tuple[ToolDef, ...]:
        return build_tools.TOOLS + build_cancel_tools.TOOLS
