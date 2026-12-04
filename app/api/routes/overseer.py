"""The Overseer's controls: pause, resume, step, speed, messages and world events."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.fleet.runtime_service import get_runtime_manager
from app.sim.narrator_service import get_narrator_manager

__all__ = ["router"]

router = APIRouter(prefix="/api/overseer")


class Speed(BaseModel):
    seconds_per_round: float = Field(ge=0, le=7200)


class Step(BaseModel):
    rounds: int = Field(1, ge=1, le=48)


class Message(BaseModel):
    text: str = Field(min_length=1, max_length=600)
    agent: str | None = None  # None: everyone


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
