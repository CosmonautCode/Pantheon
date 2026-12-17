"""The village: snapshot, the event log, and the live stream (SSE)."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator

from fastapi import APIRouter, Query
from fastapi.responses import StreamingResponse

from app.config import APP_VERSION
from app.foundation.events_service import get_event_hub
from app.insight.analytics_service import get_analytics_manager
from app.sim.turn_service import get_turn_manager
from app.world.village_service import get_village_manager

__all__ = ["router"]

router = APIRouter(prefix="/api")


@router.get("/health")
async def health() -> dict:
    return {"ok": True, "version": APP_VERSION}


@router.get("/world")
async def world(include_map: bool = True) -> dict:
    return get_village_manager().snapshot(include_map=include_map)


@router.get("/world/ending")
def world_ending() -> dict:
    """Doc 34: ``{"ended": false}``, or the reason, the day and the run's stats."""
    return get_analytics_manager().ending()


@router.post("/world/timelapse")
async def timelapse_start() -> dict:
    """Doc 35: watch the ended island go back to nature (no model calls)."""
    turns = get_turn_manager()
    return {"running": turns.timelapse_start() or turns.timelapse_running()}


@router.delete("/world/timelapse")
async def timelapse_stop() -> dict:
    await get_turn_manager().timelapse_stop()
    return {"running": False}


@router.get("/world/events")
async def world_events(after: int = Query(0, ge=0), limit: int = Query(200, ge=1, le=2000)):
    village = get_village_manager()
    return village.events_after(after, limit) if after else village.latest_events(limit)


@router.get("/world/replay")
async def replay(round: int = Query(0, ge=0)) -> dict:  # noqa: A002 - the query name
    return get_village_manager().replay(round)


async def _sse() -> AsyncIterator[str]:
    yield ": connected\n\n"
    async for message in get_event_hub().subscribe():
        yield f"data: {json.dumps(message, default=str)}\n\n"


@router.get("/stream")
async def stream() -> StreamingResponse:
    return StreamingResponse(_sse(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache"})  # fmt: skip
