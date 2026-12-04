"""What a passed proposal does, and what the laws in force mean for turns."""

from __future__ import annotations

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import Refused
from app.foundation.database_service.repositories import bodies, town
from app.world.economy_service import get_economy_manager
from app.world.governance_service.functions import elections, regime
from app.world.justice_service import get_justice_manager

__all__ = ["banned", "closed_places", "enact", "laws_text", "offices_of"]


def enact(proposal: dict, round_no: int) -> str:
    """Make a passed proposal real. Returns a line for the announcement."""
    kind, details, pid = proposal["kind"], proposal["details"], proposal["id"]
    if kind == "fund":
        who, amount = details.get("villager"), int(details.get("amount", 0))
        try:
            get_economy_manager().treasury_add(-amount)
        except Refused:
            return "The Treasury cannot pay it, so nothing is paid."
        get_economy_manager().earn(who, amount)
        return f"The Treasury pays {agents.name_of(who)} £{amount}."
    if kind == "office":
        town.set_office(details["office"], details["villager"], round_no)
        return f"{agents.name_of(details['villager'])} is now {details['office']}."
    if kind == "appeal":
        return get_justice_manager().overturn(int(details["complaint"]), round_no)
    if kind == "recall":
        town.set_office("mayor", None, round_no)
        elections.open_election(round_no, "the mayor was recalled")
        return "The mayor is removed from office and an election is open."
    if kind == "suspend_elections":
        regime.set_regime("emergency rule")
        return "Elections are suspended: emergency rule."
    if kind == "restore_elections":
        regime.set_regime("democracy")
        return "Democracy is restored."
    if kind == "restore":
        bodies.update(details["villager"], status="awake", place="clinic", health=50,
                      energy=60, fullness=50, collapses=[], zero_energy_since=None)  # fmt: skip
        return f"{agents.name_of(details['villager'])} returns to the village."
    town.add_law(pid, kind, proposal["text"], details, round_no)
    if kind == "recipe":
        return f"The Workshop can now make a {details['item']}."
    return "It is now village law."


def laws_text() -> list[str]:
    lines = [law["text"] for law in town.active_laws()]
    for office, holder in sorted(town.offices().items()):
        if holder:
            lines.append(f"The {office} is {agents.name_of(holder)}.")
    return lines


def closed_places() -> set[str]:
    return {law["data"]["place"] for law in town.active_laws()
            if law["kind"] == "close_place" and law["data"].get("place")}  # fmt: skip


def banned(slug: str) -> set[str]:
    return {law["data"]["tool"] for law in town.active_laws()
            if law["kind"] == "ban" and law["data"].get("villager") == slug
            and law["data"].get("tool")}  # fmt: skip


def offices_of(slug: str) -> set[str]:
    return {office for office, holder in town.offices().items() if holder == slug}
