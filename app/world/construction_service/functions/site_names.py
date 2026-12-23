"""What a building site is called and what it needs next (the user's report of 2026-12-23).
Every site was "the building site" and the contracts named it ``site_2``, so villagers could not
find the Fire Station's site. Once its materials were in, they kept bringing more, because no
line said that only work was left. Now each site is called after what will stand there, and
``step`` says the next thing to do there."""

from __future__ import annotations

from app.world.construction_service.functions import kinds
from app.world.map_service import get_map_manager

__all__ = ["apply", "label", "materials_in", "name", "step"]

_MATERIALS = ("construction_material", "parts")


def _what(kind: str) -> str:
    if kind == kinds.HOME:
        return "the new house"
    found = kinds.known().get(kind)
    return found["name"] if found else f"the {kind.replace('_', ' ')}"


def label(contract: dict) -> tuple[str, str]:
    """The site's name and blurb: what will stand there, and where."""
    what = _what(contract["kind"])
    where = (contract.get("chosen") or {}).get("name")
    blurb = f"pegs, string and a sign: {what} will stand here" + (f", {where}" if where else "")
    return f"{what} building site", blurb


def apply(active: list[dict]) -> None:
    """Name every building site on the map after its contract. A ruin being rebuilt keeps its
    own name."""
    get_map_manager().name_sites({
        c["site"]: label(c) for c in active
        if c["status"] == "building" and not c["rebuild"] and c.get("site")
    })  # fmt: skip


def name(contract: dict) -> str:
    """Where the work is, as villagers call it (and as ``go_to`` finds it)."""
    place = get_map_manager().place(contract["site"]) if contract.get("site") else None
    return place.name if place else label(contract)[0]


def materials_in(contract: dict) -> bool:
    return all(contract["have"][k] >= contract["need"][k] for k in _MATERIALS)


def step(contract: dict) -> str:
    """The next thing to do at the site."""
    hours = contract["need"]["hours"] - contract["have"]["hours"]
    if materials_in(contract):
        return (f"The materials are all in: only work is left ({hours:g} hours). Go to "
                f"{name(contract)} and use build_here.")  # fmt: skip
    material, parts = (contract["need"][k] - contract["have"][k] for k in _MATERIALS)
    done = contract["have"]["hours"] / max(1, contract["need"]["hours"])
    share = min(contract["have"][k] / max(1, contract["need"][k]) for k in _MATERIALS)
    wait = "work waits for them" if done >= share else "builders can work meanwhile"
    return (f"It still needs {material} construction material and {parts} parts ({wait}). "
            f"Bring them to {name(contract)} and use deliver_materials.")  # fmt: skip
