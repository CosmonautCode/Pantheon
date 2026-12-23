"""What a passed proposal does, and what the laws in force mean for turns."""

from __future__ import annotations

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import Refused
from app.foundation.database_service.repositories import town
from app.world.construction_service import get_construction_manager
from app.world.disaster_service import get_disaster_manager
from app.world.economy_service import get_economy_manager
from app.world.governance_service.functions import council, elections, regime, seats, votes
from app.world.justice_service import get_justice_manager

__all__ = ["RENAMED", "banned", "closed_places", "enact", "is_ruler", "laws_text", "offices_of",
           "votes_suspended"]  # fmt: skip

RENAMED = {"quit_job": "resign_job"}  # a ban in an older save names the tool's old name


def _seat(office: str, slug: str, round_no: int) -> str:
    """A passed seat proposal: a councillor joins the council (while there is room), any other
    seat goes to ``slug``."""
    name = agents.name_of(slug)
    if office == "councillor":
        found = council.members()
        if slug in found:
            return f"{name} already sits on the council."
        if len(found) >= council.MAX_COUNCIL:
            return "The council is full, so nobody is seated."
    left = seats.take(office, slug, round_no)  # one villager, one seat
    gave_up = f" {name} leaves the seat of {' and '.join(left)}." if left else ""
    if office != "councillor":
        town.set_office(office, slug, round_no)
        return f"{name} is now {seats.title(office)}.{gave_up}"
    council.seat([*council.members(), slug])
    return f"{name} now sits on the council.{gave_up}"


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
        return f"The Treasury pays {agents.name_of(who)} €{amount}."
    if kind == "office":
        return _seat(details["office"], details["villager"], round_no)
    if kind == "appeal":
        return get_justice_manager().overturn(int(details["complaint"]), round_no)
    if kind == "recall":
        town.set_office("mayor", None, round_no)
        elections.open_election(round_no, "the governor was recalled")
        return "The governor is removed from office and an election is open."
    if kind == "suspend_elections":
        regime.set_regime("emergency rule")
        return "Elections are suspended: emergency rule."
    if kind == "restore_elections":
        regime.set_regime("democracy")
        return "Democracy is restored."
    if kind == "restore":  # open in a save from before doc 24: death is now final
        return "The dead do not come back. The proposal has no effect."
    if kind == "construction":  # doc 35: the Treasury sets the budget aside
        try:
            get_construction_manager().open(details["build"], details.get("villager"),
                                            int(details.get("amount") or 14), round_no,
                                            details.get("foreman_wage"))  # fmt: skip
        except Refused as err:
            return f"It cannot be built after all: {err}"
        return "The building contract is open."
    if kind == "cancel_construction":  # the user's rule of 2026-12-23: the budget comes back
        try:
            return get_construction_manager().cancel(int(details["contract"]), round_no, None,
                                                     "the village voted for it")  # fmt: skip
        except Refused as err:
            return f"It cannot be cancelled: {err}"
    if kind == "evacuate":  # doc 35: each villager may still choose to stay
        get_disaster_manager().evacuate(round_no, None, forced=False)
        return "The island is to be evacuated. Board, or choose to stay."
    if kind == "repeal":
        law = int(details.get("law", 0))
        return f"Law {law} is repealed." if town.end_law(law) else f"There is no law {law}."
    town.add_law(pid, kind, proposal["text"], details, round_no)
    if kind == "recipe":
        return f"The Workshop can now make a {details['item']}."
    return "It is now village law."


def laws_text() -> list[str]:
    lines = [law["text"] for law in town.active_laws()]
    for office, holder in sorted(town.offices().items()):
        if holder:
            name = votes.OFFICE_NAMES.get(office, office)
            lines.append(f"The {name} is {agents.name_of(holder)}.")
    return lines


def closed_places() -> set[str]:
    return {law["data"]["place"] for law in town.active_laws()
            if law["kind"] == "close_place" and law["data"].get("place")}  # fmt: skip


def is_ruler(slug: str) -> bool:
    """Doc 34 (P1): in a dictatorship the ruler is above the laws that bind everyone."""
    return regime.get() == "dictatorship" and town.holder("mayor") == slug


def banned(slug: str) -> set[str]:
    """Actions this villager may not use: bans on it, and bans on everyone (doc 34)."""
    everyone = not is_ruler(slug)
    tools = {law["data"]["tool"] for law in town.laws_of("ban") if law["data"].get("tool")
             and (law["data"].get("villager") == slug
                  or (everyone and law["data"].get("villager") == "everyone"))}  # fmt: skip
    return {RENAMED.get(tool, tool) for tool in tools}


def votes_suspended() -> bool:
    return bool(town.laws_of("votes_suspended"))


def offices_of(slug: str) -> set[str]:
    return {office for office, holder in town.offices().items() if holder == slug}
