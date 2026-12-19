"""The editors (plan 18): your maps and agents beside the built-in ones. List, read, copy,
save, delete, and check a map. The built-in maps and agents are read-only: copy one to edit it.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from app.fleet.library_service import AgentData, MapData, get_library_manager
from app.sim.ambition_service import get_ambition_manager
from app.world.map_service.models.mapdata import MAX_SIZE, MIN_SIZE

__all__ = ["router"]

router = APIRouter(prefix="/api/editor")


class Copy(BaseModel):
    name: str = Field(min_length=1, max_length=60)


def _root(request: Request):
    return request.app.state.settings.LIBRARY_DIR


def _call(work, *args):
    """One library call, its failures turned into HTTP: unknown 404, refused 422."""
    try:
        return work(*args)
    except KeyError as err:
        raise HTTPException(404, str(err).strip("'\"")) from err
    except ValueError as err:
        raise HTTPException(422, str(err)) from err


class NewMap(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    width: int = Field(96, ge=MIN_SIZE, le=MAX_SIZE)
    height: int = Field(72, ge=MIN_SIZE, le=MAX_SIZE)


@router.get("/maps")
async def maps(request: Request) -> list[dict[str, Any]]:
    return get_library_manager().maps(_root(request))


@router.post("/maps")
async def new_map(body: NewMap, request: Request) -> MapData:
    return _call(get_library_manager().new_map, _root(request), body.name, body.width, body.height)


@router.get("/places")
async def place_kinds() -> list[dict[str, Any]]:
    """Every kind of building a map needs, with its name, purpose and usual size."""
    return get_library_manager().place_kinds()


@router.get("/maps/{key}")
async def map_data(key: str, request: Request) -> MapData:
    return _call(get_library_manager().map, _root(request), key)


@router.post("/maps/{key}/copy")
async def copy_map(key: str, body: Copy, request: Request) -> MapData:
    return _call(get_library_manager().copy_map, _root(request), key, body.name)


@router.put("/maps/{key}")
async def save_map(key: str, body: MapData, request: Request) -> MapData:
    if body.key != key:
        raise HTTPException(422, "the key in the address and the map differ")
    return _call(get_library_manager().save_map, _root(request), body)


@router.delete("/maps/{key}")
async def delete_map(key: str, request: Request) -> dict[str, bool]:
    return {"deleted": _call(get_library_manager().delete_map, _root(request), key)}


@router.post("/maps/check")
async def check_map(body: MapData) -> list[dict[str, Any]]:
    return get_library_manager().check_map(body)


@router.get("/skills")
async def skills() -> list[str]:
    return list(get_library_manager().skills())


@router.get("/workplaces")
async def workplaces() -> list[str]:
    """Plan 37: the places an agent can start work at."""
    return list(get_library_manager().workplaces())


@router.get("/ambitions")
async def ambitions() -> list[dict[str, Any]]:
    """Plan 39: the kinds of ambition an agent can have, and what each is about."""
    return get_ambition_manager().kinds()


@router.get("/agents")
async def agents(request: Request) -> list[AgentData]:
    return get_library_manager().agents(_root(request))


@router.get("/agents/{slug}")
async def agent(slug: str, request: Request) -> AgentData:
    return _call(get_library_manager().agent, _root(request), slug)


@router.post("/agents/{slug}/copy")
async def copy_agent(slug: str, body: Copy, request: Request) -> AgentData:
    return _call(get_library_manager().copy_agent, _root(request), slug, body.name)


@router.put("/agents/{slug}")
async def save_agent(slug: str, body: AgentData, request: Request) -> AgentData:
    if body.slug != slug:
        raise HTTPException(422, "the slug in the address and the agent differ")
    return _call(get_library_manager().save_agent, _root(request), body)


@router.delete("/agents/{slug}")
async def delete_agent(slug: str, request: Request) -> dict[str, bool]:
    return {"deleted": _call(get_library_manager().delete_agent, _root(request), slug)}
