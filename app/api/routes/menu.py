"""The main menu and the New simulation screen (plan 16): list, create, open, continue, close
and delete simulations; the setup catalogue, roster and map previews."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from app.fleet.lab_service import get_lab_manager
from app.fleet.library_service import get_library_manager
from app.fleet.runtime_service import get_runtime_manager
from app.foundation.app_settings_service import get_app_settings_manager
from app.foundation.sim_settings_service import get_sim_settings_manager
from app.world.governance_service import get_governance_manager
from app.world.map_service import get_map_manager

__all__ = ["need_ai", "router", "started"]

router = APIRouter(prefix="/api/sims")


@router.get("")
async def simulations(request: Request) -> dict[str, Any]:
    settings = request.app.state.settings
    runtime = get_runtime_manager()
    mine = [s for s in runtime.simulations(settings) if not s.get("lab")]  # those are on its page
    return {"simulations": mine, "open": runtime.current()[0],
            "last": get_app_settings_manager().values()["last_simulation"],
            "job": runtime.job()}  # fmt: skip


@router.get("/setup")
async def setup(request: Request) -> dict[str, Any]:
    roster = get_library_manager().agents(request.app.state.settings.LIBRARY_DIR)
    return {
        "settings": get_sim_settings_manager().catalogue(factory_only=True),
        "maps": get_map_manager().maps(),
        "roster": [a.model_dump(include={"slug", "name", "role", "colour", "home", "builtin"})
                   for a in roster],
        "government": get_governance_manager().presets(),  # doc 34: presets and law kinds
    }  # fmt: skip


@router.get("/maps/{key}")
async def map_preview(key: str) -> dict[str, Any]:
    try:
        return get_map_manager().preview(key)
    except KeyError as err:
        raise HTTPException(404, str(err)) from err


class NewSimulation(BaseModel):
    name: str = Field(min_length=1, max_length=40)
    map: str = "lemnos"
    seed: int = Field(7, ge=0, le=2**31)
    values: dict[str, Any] = {}
    villagers: list[str] | None = None


def need_ai() -> None:
    """A simulation needs a provider that can answer (plan 28): a key or a local model, and one
    that the Lab is not using."""
    if get_lab_manager().running():
        raise HTTPException(409, "The Lab is playing an experiment. Stop it first.")
    found = get_runtime_manager().ai_ready()
    if not found["ready"]:
        raise HTTPException(
            409,
            {
                "code": "ai_not_ready",
                "message": "Please set up AI providers first.",
                "why": found["why"],
            },
        )


@router.post("")
async def create(body: NewSimulation, request: Request) -> dict[str, Any]:
    need_ai()
    if body.map not in {m["key"] for m in get_map_manager().maps()}:
        raise HTTPException(422, f"no map called {body.map}")
    library = get_library_manager()
    problems = library.check_map(library.map(request.app.state.settings.LIBRARY_DIR, body.map))
    if problems:  # a map from the editor that cannot be played yet
        found = "; ".join(f"{p['place'] or 'map'}: {p['text']}" for p in problems[:5])
        raise HTTPException(422, f"This map cannot be played yet. {found}")
    try:  # check the settings now, so a bad form is refused at once
        get_sim_settings_manager().validate(body.values)
    except ValueError as err:
        raise HTTPException(422, str(err)) from err
    settings, runtime = request.app.state.settings, get_runtime_manager()

    def work():
        return runtime.create_simulation(
            settings, body.name, body.map, body.seed, body.values, body.villagers
        )

    return started(runtime.start_job("create", work))


@router.post("/continue")
async def continue_last(request: Request) -> dict[str, Any]:
    last = get_app_settings_manager().values()["last_simulation"]
    if not last:
        raise HTTPException(404, "no simulation to continue")
    return await open_simulation(last, request)


@router.post("/close")
async def close() -> dict[str, Any]:
    await get_runtime_manager().close_simulation()
    return {"open": None}


@router.post("/{sim_id}/open")
async def open_simulation(sim_id: str, request: Request) -> dict[str, Any]:
    need_ai()
    settings = request.app.state.settings
    if sim_id not in {s["id"] for s in get_runtime_manager().simulations(settings)}:
        raise HTTPException(404, f"no simulation {sim_id}")
    return started(get_runtime_manager().start_job(
        "open", lambda: get_runtime_manager().open_simulation(settings, sim_id)))  # fmt: skip


def started(started: bool) -> dict[str, Any]:
    """Opening and creating run in the background: poll ``GET /api/sims`` for ``job``."""
    if not started:
        raise HTTPException(409, "a simulation is already being opened")
    return {"job": get_runtime_manager().job()}


class Pin(BaseModel):
    pinned: bool


class Branch(BaseModel):
    name: str = Field(min_length=1, max_length=40)


@router.get("/{sim_id}/days")
def days(sim_id: str, request: Request) -> dict[str, Any]:
    """The nights kept of a simulation (plan 39)."""
    try:
        return {"days": get_runtime_manager().days(request.app.state.settings, sim_id)}
    except KeyError as err:
        raise HTTPException(404, str(err)) from err


@router.post("/{sim_id}/days/{round_no}/pin")
def pin_day(sim_id: str, round_no: int, body: Pin, request: Request) -> dict[str, Any]:
    settings = request.app.state.settings
    try:
        return get_runtime_manager().pin_day(settings, sim_id, round_no, body.pinned)
    except KeyError as err:
        raise HTTPException(404, str(err)) from err


@router.post("/{sim_id}/days/{round_no}/branch")
def branch(sim_id: str, round_no: int, body: Branch, request: Request) -> dict[str, Any]:
    settings = request.app.state.settings
    try:
        return get_runtime_manager().branch(settings, sim_id, round_no, body.name)
    except KeyError as err:
        raise HTTPException(404, str(err)) from err
    except ValueError as err:
        raise HTTPException(422, str(err)) from err


@router.get("/{sim_id}/compare/{other}")
def compare(sim_id: str, other: str, request: Request) -> dict[str, Any]:
    try:
        return get_runtime_manager().compare(request.app.state.settings, sim_id, other)
    except KeyError as err:
        raise HTTPException(404, str(err)) from err


@router.delete("/{sim_id}")
async def delete(sim_id: str, request: Request) -> dict[str, Any]:
    await get_runtime_manager().delete_simulation(request.app.state.settings, sim_id)
    return {"deleted": sim_id}
