"""The Overseer's controls: pause, resume, speed, messages and world events (plan 16: no step)."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.fleet.runtime_service import get_runtime_manager
from app.sim.narrator_service import get_narrator_manager
from app.sim.scenario_service import get_scenario_manager
from app.world.construction_service import get_construction_manager

__all__ = ["router"]

router = APIRouter(prefix="/api/overseer")


class Speed(BaseModel):
    seconds_per_round: float = Field(ge=0, le=7200)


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
    x: int | None = Field(None, ge=0, le=500)  # doc 35: a tile on the map (build_now)
    y: int | None = Field(None, ge=0, le=500)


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
    "start_fire": ("place", "amount", "message"),  # doc 35: amount is the fire level
    "put_out_fire": ("place", "message"),
    "send_aid": ("key", "message"),  # key: medics, firefighters, food or soldiers
    "recall_aid": ("message",),
    "build_now": ("place", "x", "y", "message"),  # the kind, and its top-left tile (optional)
    "destroy": ("place", "message"),
    "outbreak": ("agent", "message"),  # agent: patient zero, or empty for anyone
    "cure_outbreak": ("message",),
    "remove_villager": ("agent", "message"),  # agent: empty for all the dead
    "set_job": ("agent", "place", "message"),  # plan 37: place "none" ends their job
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


class Appear(BaseModel):
    place: str = Field(min_length=2, max_length=40)
    text: str = Field("", max_length=400)


class WorldEvent(BaseModel):
    kind: str = Field(pattern=r"^[a-z_]{2,20}$")
    text: str = Field("", max_length=400)  # empty: the default text of a known kind


def _allow(power: str) -> None:
    """Plan 39: a scenario in play may hold a power back. Pause and speed are always yours."""
    if not get_scenario_manager().allowed(power):
        raise HTTPException(403, "This scenario does not give you that power")


@router.post("/pause")
async def pause() -> dict:
    get_runtime_manager().pause()
    return {"paused": True}


@router.post("/resume")
async def resume() -> dict:
    get_runtime_manager().resume()
    return {"paused": False}


@router.post("/speed")
async def speed(body: Speed) -> dict:
    get_runtime_manager().set_speed(body.seconds_per_round)
    return {"seconds_per_round": body.seconds_per_round}


@router.post("/message")
async def message(body: Message) -> dict:
    _allow("message")
    try:
        event_id = get_narrator_manager().overseer_message(body.agent, body.text)
    except KeyError as err:
        raise HTTPException(404, f"no agent {body.agent}") from err
    return {"event_id": event_id}


@router.post("/world_event")
async def world_event(body: WorldEvent) -> dict:
    _allow("world_event")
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
    _allow("appear")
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
    _allow(body.action)
    names = _PARAMS.get(body.action)
    if names is None:
        raise HTTPException(422, f"action must be one of {', '.join(_PARAMS)}")
    params = {name: getattr(body, name) for name in names}
    if any(v is None for k, v in params.items() if k not in ("agent", "x", "y")):
        raise HTTPException(422, f"{body.action} needs: {', '.join(names)}")
    if "agent" in params:
        params["agent"] = params["agent"] or None
    try:
        result = get_narrator_manager().god(body.action, **params)
    except ValueError as err:
        raise HTTPException(422, str(err)) from err
    return {"result": result}


@router.get("/buildable")
async def buildable() -> list[dict]:
    """Doc 35: what the Overseer can raise now."""
    return get_construction_manager().buildable()


@router.get("/world_event_kinds")
async def world_event_kinds() -> list[str]:
    return list(get_narrator_manager().world_event_kinds())


@router.get("/items")
async def custom_items() -> list[dict]:
    return get_narrator_manager().custom_items()


@router.post("/avatar")
async def avatar(body: AvatarAct) -> dict:
    _allow("appear")
    params = {name: getattr(body, name) for name in _AVATAR[body.action]}
    try:
        return {"event_id": get_narrator_manager().avatar(body.action, **params)}
    except (ValueError, TypeError) as err:
        raise HTTPException(422, str(err)) from err
