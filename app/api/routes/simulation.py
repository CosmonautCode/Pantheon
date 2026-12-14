"""Overseer controls for whole simulations and scripted events: save, load, new, scripts,
round mode."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from app.fleet.runtime_service import get_runtime_manager
from app.sim.narrator_service import get_narrator_manager
from app.world.map_service import get_map_manager
from app.world.village_service import get_village_manager

__all__ = ["router"]

router = APIRouter(prefix="/api/overseer")


class SaveName(BaseModel):
    name: str = Field(min_length=1, max_length=40)


class RoundMode(BaseModel):
    mode: Literal["turns", "dynamic"]
    lanes: int | None = Field(None, ge=1, le=8)  # villagers who may act at the same time


class NewSim(BaseModel):
    map: str = Field(pattern=r"^[a-z_]{2,20}$")
    seed: int = Field(7, ge=0, le=10**9)


class ScriptStep(BaseModel):
    action: str
    params: dict = {}


class ScriptIn(BaseModel):
    title: str = Field("", max_length=120)
    at_round: int = Field(ge=0)
    action: str
    params: dict = {}
    repeat_hours: int | None = Field(None, ge=1, le=240)
    condition: dict | None = None  # {metric, kind?, contains?, op, value}
    check_hours: int | None = Field(None, ge=1, le=720)
    on_success: ScriptStep | None = None
    on_failure: ScriptStep | None = None


@router.get("/sims")
async def sims(request: Request) -> dict:
    settings = get_runtime_manager().settings_for(request.app.state.settings)
    from_world = get_map_manager()
    return {
        "saves": get_runtime_manager().saves(settings),
        "maps": from_world.maps(),
        "current_map": from_world.current_map(),
    }


@router.post("/sims/save")
async def save_sim(body: SaveName, request: Request) -> dict:
    try:
        return get_runtime_manager().save(
            get_runtime_manager().settings_for(request.app.state.settings), body.name
        )
    except ValueError as err:
        raise HTTPException(422, str(err)) from err


@router.post("/sims/load")
async def load_sim(body: SaveName, request: Request) -> dict:
    try:
        return await get_runtime_manager().load(
            get_runtime_manager().settings_for(request.app.state.settings), body.name
        )
    except ValueError as err:
        raise HTTPException(404, str(err)) from err


@router.post("/sims/new")
async def new_sim(body: NewSim, request: Request) -> dict:
    if body.map not in {m["key"] for m in get_map_manager().maps()}:
        raise HTTPException(422, f"no map called {body.map}")
    return await get_runtime_manager().new(
        get_runtime_manager().settings_for(request.app.state.settings), body.map, body.seed
    )


@router.post("/scripts")
async def create_script(body: ScriptIn) -> dict:
    spec = body.model_dump()
    for key in ("on_success", "on_failure"):
        spec[key] = spec[key] or None
    try:
        round_no = get_village_manager().current_round()
        return {"id": get_narrator_manager().create_script(round_no, **spec)}
    except (ValueError, KeyError) as err:
        raise HTTPException(422, str(err)) from err


@router.post("/scripts/{script_id}/cancel")
async def cancel_script(script_id: int) -> dict:
    get_narrator_manager().cancel_script(script_id)
    return {"cancelled": script_id}


@router.get("/scripts/options")
async def script_options() -> dict:
    return get_narrator_manager().script_metrics()


# A plain ``def``: the slot count reads the hardware (it may run nvidia-smi once).
@router.get("/round_mode")
def round_mode() -> dict:
    return get_runtime_manager().round_mode()


@router.post("/round_mode")
async def set_round_mode(body: RoundMode) -> dict:
    """Turns or dynamic (plan 31). Applies at once: running turns finish first."""
    runtime = get_runtime_manager()
    if runtime.current()[0] is None:
        raise HTTPException(409, "no simulation is open")
    return await runtime.set_round_mode(body.mode, body.lanes)
