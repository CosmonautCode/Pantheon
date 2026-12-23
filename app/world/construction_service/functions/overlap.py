"""Building sites never overlap (the user's report of 2026-12-18). Two contracts opened in the
same hour were offered the same land, and both foremen chose it. Now a site is checked again when
it is chosen (``contracts.choose_site``), the sites a contract offers are renewed when another
site has taken them (``renew``), and where two sites already overlap the later one moves to free
land while nothing is built on it yet (``separate``)."""

from __future__ import annotations

from app.foundation.database_service.repositories import events
from app.world.construction_service.functions import contracts, place_add, site_names, sites

__all__ = ["renew", "separate"]


def renew() -> None:
    """Offer free sites again to each contract whose offered land another site has taken."""
    for c in contracts.active():
        if c["status"] == "site" and c["sites"] and not all(sites.free(s) for s in c["sites"]):
            c["sites"] = sites.find(c["sites"][0]["w"], c["sites"][0]["h"])
            contracts.put(c)


def separate(round_no: int) -> None:
    """A building site that overlaps an earlier one, with no hour worked, moves to free land.
    The Clerk says where. A site with work on it stays (its builders chose it), and so does the
    earlier of two: only the later moves."""
    active = contracts.active()
    for c in active:
        key, chosen = c.get("site"), c.get("chosen")
        if c["status"] != "building" or not chosen or c["rebuild"] or c["have"]["hours"]:
            continue
        later = {f"site_{o['id']}" for o in active if o["id"] > c["id"]}
        if not sites.overlaps(chosen, ignore=frozenset({key, *later})):
            continue
        place_add.remove_place(key)
        found = sites.find(chosen["w"], chosen["h"], limit=1)
        if not found:  # no free land: it stays where it is
            place_add.add_place(key, chosen["x"], chosen["y"], chosen["w"], chosen["h"])
            continue
        new = found[0]
        place_add.add_place(key, new["x"], new["y"], new["w"], new["h"])
        c["chosen"] = new
        contracts.put(c)
        site_names.apply(contracts.active())
        what = c["kind"].replace("_", " ")
        events.append(round_no, "site_moved", actor="clerk", place=key,
                      text=f"The Clerk notes: the building site of the {what} overlapped "
                      f"another site, so it moves {new['name']}.",
                      data={"reach": "village", "contract": c["id"]})  # fmt: skip
