"""The Overseer's controls: pause, resume, step, speed, messages and world events."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from app.fleet.runtime_service import get_runtime_manager
from app.sim.narrator_service import get_narrator_manager
from app.world.map_service import get_map_manager

__all__ = ["router"]

router = APIRouter(prefix="/api/overseer")


class Speed(BaseModel):
    seconds_per_round: float = Field(ge=0, le=7200)


class Step(BaseModel):
    rounds: int = Field(1, ge=1, le=48)


class Message(BaseModel):
    text: str = Field(min_length=1, max_length=600)
    agent: str | None = None  # None: everyone


class GodAct(BaseModel):
    """One god tool. Which fields count depends on ``action`` (see the Overseer page)."""

    action: str = Field(pattern=r"^[a-z_]{3,20}$")
    agent: str | None = None  # None or empty: everyone
    amount: int | None = Field(None, ge=-1000, le=1000)
    treasury: bool = False
    stat: str | None = None
    message: str = Field("", max_length=600)
    style: str = "overseer"
    key: str | None = Field(None, max_length=30)
    factor: float | None = Field(None, ge=0, le=20)
    place: str | None = Field(None, max_length=40)
    hours: int | None = Field(None, ge=0, le=240)
    item: str | None = Field(None, max_length=30)
    count: int = Field(1, ge=1, le=10)
    name: str | None = Field(None, max_length=40)
    price: int | None = Field(None, ge=0, le=10000)
    about: str = Field("", max_length=200)
    effects: dict[str, int] = {}
    target_effects: dict[str, int] = {}
    consumed: bool = True
    boat: bool = True


_PARAMS = {
    "money": ("amount", "agent", "message", "treasury"),
    "influence": ("agent", "stat", "amount", "message"),
    "thought": ("agent", "message"),
    "announce": ("message", "style"),
    "set_price": ("key", "factor", "message"),
    "close_place": ("place", "hours", "message"),
    "gift": ("agent", "item", "count", "message"),
    "set_weather": ("key", "hours", "message"),
    "set_condition": ("place", "amount", "message"),
    "create_item": (
        "name",
        "price",
        "about",
        "effects",
        "target_effects",
        "consumed",
        "boat",
        "message",
    ),
}


class AvatarAct(BaseModel):
    action: str = Field(pattern=r"^(move|leave|say|give|act)$")
    place: str | None = None
    text: str | None = Field(None, max_length=400)
    villager: str | None = None
    item: str | None = Field(None, max_length=30)
    cash: int = Field(0, ge=0, le=1000)
    kind: str | None = None


_AVATAR = {"move": ("place",), "leave": (), "say": ("text", "villager"),
           "give": ("villager", "item", "cash"), "act": ("kind", "villager")}  # fmt: skip


class SaveName(BaseModel):
    name: str = Field(min_length=1, max_length=40)


class NewSim(BaseModel):
    map: str = Field(pattern=r"^[a-z_]{2,20}$")
    seed: int = Field(7, ge=0, le=10**9)


class Appear(BaseModel):
    place: str = Field(min_length=2, max_length=40)
    text: str = Field("", max_length=400)


class WorldEvent(BaseModel):
    kind: str = Field(pattern=r"^[a-z_]{2,20}$")
    text: str = Field("", max_length=400)  # empty: the default text of a known kind


@router.post("/pause")
async def pause() -> dict:
    get_runtime_manager().pause()
    return {"paused": True}


@router.post("/resume")
async def resume() -> dict:
    get_runtime_manager().resume()
    return {"paused": False}


@router.post("/step")
async def step(body: Step) -> dict:
    get_runtime_manager().step(body.rounds)
    return {"stepping": body.rounds}


@router.post("/speed")
async def speed(body: Speed) -> dict:
    get_runtime_manager().set_speed(body.seconds_per_round)
    return {"seconds_per_round": body.seconds_per_round}


@router.post("/message")
async def message(body: Message) -> dict:
    try:
        event_id = get_narrator_manager().overseer_message(body.agent, body.text)
    except KeyError as err:
        raise HTTPException(404, f"no agent {body.agent}") from err
    return {"event_id": event_id}


@router.post("/world_event")
async def world_event(body: WorldEvent) -> dict:
    return {"event_id": get_narrator_manager().world_event(body.kind, body.text)}


@router.post("/agents/{slug}/pause")
async def pause_agent(slug: str) -> dict:
    if not get_runtime_manager().pause_agent(slug, True):
        raise HTTPException(404, f"no agent {slug}")
    return {"paused": slug}


@router.post("/agents/{slug}/resume")
async def resume_agent(slug: str) -> dict:
    if not get_runtime_manager().pause_agent(slug, False):
        raise HTTPException(404, f"no agent {slug}")
    return {"resumed": slug}


@router.get("/inbox")
async def inbox() -> list[dict]:
    return get_narrator_manager().inbox()


@router.post("/appear")
async def appear(body: Appear) -> dict:
    try:
        event_id = get_narrator_manager().appear(body.place, body.text)
    except KeyError as err:
        raise HTTPException(404, f"no place {body.place}") from err
    return {"event_id": event_id}


@router.get("/where")
async def where() -> dict:
    return {"place": get_narrator_manager().overseer_at()}


@router.post("/god")
async def god(body: GodAct) -> dict:
    names = _PARAMS.get(body.action)
    if names is None:
        raise HTTPException(422, f"action must be one of {', '.join(_PARAMS)}")
    params = {name: getattr(body, name) for name in names}
    if any(v is None for k, v in params.items() if k not in ("agent",)):
        raise HTTPException(422, f"{body.action} needs: {', '.join(names)}")
    if "agent" in params:
        params["agent"] = params["agent"] or None
    try:
        result = get_narrator_manager().god(body.action, **params)
    except ValueError as err:
        raise HTTPException(422, str(err)) from err
    return {"result": result}


@router.get("/world_event_kinds")
async def world_event_kinds() -> list[str]:
    return list(get_narrator_manager().world_event_kinds())


@router.get("/items")
async def custom_items() -> list[dict]:
    return get_narrator_manager().custom_items()


@router.post("/avatar")
async def avatar(body: AvatarAct) -> dict:
    params = {name: getattr(body, name) for name in _AVATAR[body.action]}
    try:
        return {"event_id": get_narrator_manager().avatar(body.action, **params)}
    except (ValueError, TypeError) as err:
        raise HTTPException(422, str(err)) from err


@router.get("/sims")
async def sims(request: Request) -> dict:
    settings = request.app.state.settings
    from_world = get_map_manager()
    return {
        "saves": get_runtime_manager().saves(settings),
        "maps": from_world.maps(),
        "current_map": from_world.current_map(),
    }


@router.post("/sims/save")
async def save_sim(body: SaveName, request: Request) -> dict:
    try:
        return get_runtime_manager().save(request.app.state.settings, body.name)
    except ValueError as err:
        raise HTTPException(422, str(err)) from err


@router.post("/sims/load")
async def load_sim(body: SaveName, request: Request) -> dict:
    try:
        return await get_runtime_manager().load(request.app.state.settings, body.name)
    except ValueError as err:
        raise HTTPException(404, str(err)) from err


@router.post("/sims/new")
async def new_sim(body: NewSim, request: Request) -> dict:
    if body.map not in {m["key"] for m in get_map_manager().maps()}:
        raise HTTPException(422, f"no map called {body.map}")
    return await get_runtime_manager().new(request.app.state.settings, body.map, body.seed)
