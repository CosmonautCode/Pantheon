"""What a proposal asks for (doc 05, doc 34): its details from the tool's arguments, checked by
``law_forms`` for every law kind."""

from __future__ import annotations

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import Refused
from app.world.construction_service import get_construction_manager
from app.world.governance_service.functions import council, law_forms, votes
from app.world.item_service import get_item_manager
from app.world.map_service import get_map_manager

__all__ = ["details", "seat_in"]


def seat_in(text: str | None) -> str:
    """The seat an office proposal's text names; the governor when it names none."""
    words = (text or "").lower()
    return next((seat for seat in votes.SEATS if seat in words), "governor")


def _recipe(text: str | None) -> dict:
    """ "bench: 3 parts, 1 flowers" -> {"item": "bench", "parts": {"parts": 3, "flowers": 1}}"""
    name, _, needs = (text or "").partition(":")
    item = "_".join(name.strip().lower().split())
    parts: dict[str, int] = {}
    for chunk in needs.split(","):
        words = chunk.strip().split()
        if not words:
            continue
        count = int(words[0]) if words[0].isdigit() else 1
        kind = get_item_manager().known(" ".join(words[1:] if words[0].isdigit() else words))
        if kind is None:
            raise Refused(f"Unknown part in '{chunk.strip()}'. Write e.g. 'bench: 3 parts'.")
        parts[kind] = parts.get(kind, 0) + count
    if not item or not parts or len(item) > 30:
        raise Refused("Write the recipe as 'name: 3 parts, 1 flowers'.")
    return {"item": item, "parts": parts}


def _basic(kind: str, villager: str | None, amount: int | None, place: str | None,
           tool: str | None, office: str | None) -> dict:  # fmt: skip
    if kind == "recipe":
        return _recipe(tool)
    everyone = kind == "ban" and (villager or "").strip().lower() in ("everyone", "all", "anyone")
    slug = law_forms.EVERYONE if everyone else agents.slug_for(villager) if villager else None
    if kind in ("fund", "office", "ban") and slug is None:
        raise Refused(f"A {kind} proposal must name a villager.")
    if kind == "fund" and not amount:
        raise Refused("Say how much (in euros).")
    office = votes.SEATS.get((office or "").strip().lower(), office)
    if kind == "office" and office not in votes.OFFICES:
        raise Refused(f"Seats are: {', '.join(votes.SEATS)}.")
    full = len(council.members()) >= council.MAX_COUNCIL
    if kind == "office" and office == "councillor" and full:
        raise Refused("The council is full: the governor must dismiss a councillor first.")
    if kind == "close_place" and not place:
        raise Refused("Name the place to close.")
    if kind == "ban" and not tool:
        raise Refused("Name the action to ban.")
    return {k: v for k, v in {"villager": slug, "amount": amount, "place": place,
            "tool": tool, "office": office}.items() if v}  # fmt: skip


def _pairs(text: str | None) -> dict[str, str]:
    """ "from=21, to=6" -> {"from": "21", "to": "6"}"""
    found = {}
    for chunk in (text or "").split(","):
        key, _, value = chunk.partition("=")
        if key.strip() and value.strip():
            found[key.strip().lower()] = value.strip()
    return found


def _construction(place: str | None, villager: str | None, amount: int | None,
                  foreman_wage: int | None = None) -> dict:  # fmt: skip
    """Doc 35: build ``place`` (a kind: library, radio station, house ...) with ``villager`` as
    foreman, ``amount`` as the builders' daily wage and ``foreman_wage`` as the foreman's.
    Refuses what cannot be built now."""
    wanted = "_".join((place or "").strip().lower().removeprefix("the ").split())
    kind = "home" if wanted in ("house", "home", "a_house", "new_house") else wanted
    kind = get_map_manager().resolve(kind) or kind
    wage = max(14, int(amount or 14))
    budget = get_construction_manager().check(kind, wage, foreman_wage)
    found = {"build": kind, "budget": budget, "amount": wage}
    if foreman_wage:
        found["foreman_wage"] = max(14, int(foreman_wage))
    slug = agents.slug_for(villager) if villager else None
    if villager and slug is None:
        raise Refused(f"There is no villager called {villager} to be foreman.")
    return found | ({"villager": slug} if slug else {})


_AMOUNT = {"basic_income": "amount", "price_cap": "amount", "wealth_tax": "percent",
           "repeal": "law"}  # fmt: skip


def details(kind: str, villager: str | None, amount: int | None, place: str | None,
            tool: str | None, office: str | None, extra: str | None,
            foreman_wage: int | None = None) -> dict:  # fmt: skip
    """Raises ``Refused`` when the proposal is incomplete."""
    if kind == "construction":
        return _construction(place, villager, amount, foreman_wage)
    if kind == "cancel_construction":
        if not amount:
            raise Refused("Name the building project to cancel: amount is its number "
                          "(check_contracts).")  # fmt: skip
        return {"contract": int(amount)}
    found = _basic(kind, villager, amount, place, tool, office)
    if kind not in law_forms.KINDS or kind in ("law", "recipe", "close_place"):
        return found
    if kind in _AMOUNT and amount is not None:
        found[_AMOUNT[kind]] = amount
    if kind == "price_cap" and tool:
        found["item"] = tool
    try:
        return law_forms.check(kind, {**found, **_pairs(extra)})
    except ValueError as err:
        raise Refused(f"This {kind.replace('_', ' ')} proposal is incomplete: {err}.") from err
