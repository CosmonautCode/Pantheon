"""Scenarios and achievements (plan 39, feature 18): the list, play one, make your own, and how the
one in play stands."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request

from app.api.routes.menu import need_ai, started
from app.fleet.library_service import get_library_manager
from app.fleet.runtime_service import get_runtime_manager
from app.sim.scenario_service import ScenarioData, get_scenario_manager
from app.world.village_service import get_village_manager

__all__ = ["router"]

router = APIRouter(prefix="/api/scenarios")


def _find(request: Request, key: str) -> ScenarioData:
    try:
        return get_library_manager().scenario(request.app.state.settings.LIBRARY_DIR, key)
    except KeyError as err:
        raise HTTPException(404, str(err)) from err


@router.get("")
def scenarios(request: Request) -> dict[str, Any]:
    manager = get_scenario_manager()
    found = get_library_manager().scenarios(request.app.state.settings.LIBRARY_DIR)
    return {"scenarios": [manager.card(s) for s in found], "measures": manager.measures(),
            "achievements": manager.achievements()}  # fmt: skip


@router.get("/now")
def now() -> dict[str, Any]:
    """The scenario of the open simulation: its goals as they stand, or ``null``."""
    found = get_scenario_manager().view(get_village_manager().current_round())
    return {"scenario": found}


@router.post("")
def save(body: ScenarioData, request: Request) -> dict[str, Any]:
    try:
        saved = get_library_manager().save_scenario(request.app.state.settings.LIBRARY_DIR, body)
    except ValueError as err:
        raise HTTPException(422, str(err)) from err
    return {"key": saved.key}


@router.delete("/{key}")
def delete(key: str, request: Request) -> dict[str, Any]:
    root = request.app.state.settings.LIBRARY_DIR
    return {"deleted": get_library_manager().delete_scenario(root, key)}


@router.post("/{key}/play")
async def play(key: str, request: Request) -> dict[str, Any]:
    need_ai()
    data, settings = _find(request, key), request.app.state.settings
    runtime = get_runtime_manager()
    return started(runtime.start_job("create", lambda: runtime.play_scenario(settings, data)))
