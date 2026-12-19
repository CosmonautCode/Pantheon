"""The Lab (plan 39, feature 19): make an experiment, play it, stop it, read what it found."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request

from app.api.routes.menu import need_ai
from app.fleet.lab_service import LabSpec, get_lab_manager

__all__ = ["router"]

router = APIRouter(prefix="/api/lab")


@router.get("")
def experiments(request: Request) -> dict[str, Any]:
    return get_lab_manager().experiments(request.app.state.settings)


async def _play(lab_id: str, request: Request) -> dict[str, Any]:
    try:
        await get_lab_manager().start(request.app.state.settings, lab_id)
    except KeyError as err:
        raise HTTPException(404, str(err)) from err
    except ValueError as err:
        raise HTTPException(409, str(err)) from err
    return {"running": lab_id}


@router.post("")
async def add(body: LabSpec, request: Request) -> dict[str, Any]:
    """Keep an experiment and start to play it."""
    need_ai()
    try:
        lab_id = get_lab_manager().add(request.app.state.settings, body)
    except ValueError as err:
        raise HTTPException(422, str(err)) from err
    return await _play(lab_id, request)


@router.post("/benchmark")
async def benchmark(request: Request) -> dict[str, Any]:
    need_ai()
    lab = get_lab_manager()
    return await _play(lab.add(request.app.state.settings, lab.benchmark()), request)


@router.post("/stop")
async def stop() -> dict[str, Any]:
    await get_lab_manager().stop()
    return {"running": None}


@router.post("/{lab_id}/start")
async def go_on(lab_id: str, request: Request) -> dict[str, Any]:
    """Play what is left of a stopped experiment."""
    need_ai()
    return await _play(lab_id, request)


@router.delete("/{lab_id}")
async def delete(lab_id: str, request: Request) -> dict[str, Any]:
    try:
        await get_lab_manager().delete(request.app.state.settings, lab_id)
    except KeyError as err:
        raise HTTPException(404, str(err)) from err
    return {"deleted": lab_id}
