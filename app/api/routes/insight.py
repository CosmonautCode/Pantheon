"""Read models for the Desk: metrics, the trust matrix, the Town, the economy, the export."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from app.insight.analytics_service import get_analytics_manager
from app.insight.inspect_service import get_inspect_manager
from app.sim.narrator_service import get_narrator_manager
from app.sim.rumour_service import get_rumour_manager
from app.world.neighbour_service import get_neighbour_manager
from app.world.village_service import get_village_manager

__all__ = ["router"]

router = APIRouter(prefix="/api")

# The read models do blocking SQLite work over long logs. Plain ``def`` routes run in the
# thread pool, so a Desk page never pauses the village clock on the event loop.


@router.get("/metrics")
def metrics() -> dict:
    return get_analytics_manager().metrics()


@router.get("/metrics/history")
def metrics_history(limit: int = 500) -> list[dict]:
    return get_analytics_manager().history(min(max(1, limit), 2000))


@router.get("/metrics/breakdowns")
def metrics_breakdowns() -> dict:
    return get_analytics_manager().breakdowns()


@router.get("/days")
def days() -> list[dict]:
    return get_inspect_manager().days()


@router.get("/chronicle")
def chronicle() -> dict:
    """Plan 39: the run as a book, every line with the number of its event."""
    return get_analytics_manager().chronicle(get_village_manager().current_round())


@router.get("/chronicle/away")
def away() -> dict:
    """The last days in a few cards, and how much each kind of event matters (cinema mode)."""
    analytics = get_analytics_manager()
    return {"cards": analytics.away(get_village_manager().current_round()),
            "weights": analytics.event_weights()}  # fmt: skip


@router.get("/timeline")
def timeline() -> dict:
    found = get_inspect_manager().timeline()
    return {**found, "director": get_narrator_manager().mood_of_the_story(found["round"])}


@router.get("/society")
def society() -> list[dict]:
    return get_analytics_manager().society()


@router.get("/system")
def system() -> dict:
    return get_analytics_manager().system()


@router.get("/relationships/matrix")
def matrix() -> dict:
    return get_inspect_manager().matrix()


@router.get("/rumours")
def rumours() -> dict:
    """Plan 39: every story with who told whom, the truth, and everyone's reputation."""
    return get_rumour_manager().page()


@router.get("/diplomacy")
def diplomacy() -> dict:
    """Plan 39: Malden and Altis, one card each, with the treaties and the history between us;
    ``null`` in a world without them."""
    village = get_village_manager()
    return {"nations": get_neighbour_manager().view(village.current_round())}


@router.get("/town")
def town() -> dict:
    return get_inspect_manager().town()


@router.get("/economy")
def economy() -> dict:
    return get_inspect_manager().economy()


@router.get("/events/export")
async def export() -> StreamingResponse:
    return StreamingResponse(
        get_inspect_manager().export(), media_type="application/x-ndjson",
        headers={"Content-Disposition": "attachment; filename=pantheon-events.jsonl"},
    )  # fmt: skip


@router.get("/places/{key}")
def place(key: str) -> dict:
    found = get_inspect_manager().place(key)
    if found is None:
        raise HTTPException(404, f"no place called {key}")
    return found
