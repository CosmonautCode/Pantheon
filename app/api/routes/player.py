"""The user's own villager (plan 27): join, leave, see, act and end the turn."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from app.fleet.runtime_service import get_runtime_manager
from app.sim.turn_service import get_turn_manager
from app.sim.turn_service.service import NotYourTurn

__all__ = ["router"]

router = APIRouter(prefix="/api/player")


class Join(BaseModel):
    name: str = Field(min_length=1, max_length=40)
    colour: str = Field("#c9824a", pattern=r"^#[0-9a-fA-F]{6}$")


class Act(BaseModel):
    tool: str = Field(pattern=r"^[a-z_]{2,40}$")
    args: dict[str, Any] = {}


class End(BaseModel):
    mood: str | None = Field(None, max_length=40)
    intention: str | None = Field(None, max_length=120)


@router.get("")
async def view() -> dict:
    return get_turn_manager().player_view()


@router.post("/join")
async def join(body: Join, request: Request) -> dict:
    runtime = get_runtime_manager()
    try:
        return runtime.join_player(
            runtime.settings_for(request.app.state.settings), body.name, body.colour
        )
    except ValueError as err:
        raise HTTPException(400, str(err)) from err


@router.post("/leave")
async def leave() -> dict:
    try:
        get_runtime_manager().leave_player()
    except ValueError as err:
        raise HTTPException(400, str(err)) from err
    return {"ok": True}


@router.post("/act")
async def act(body: Act) -> dict:
    try:
        result = await get_turn_manager().player_act(body.tool, body.args)
    except NotYourTurn as err:
        raise HTTPException(409, str(err)) from err
    except ValueError as err:
        raise HTTPException(400, str(err)) from err
    return {"result": result, "turn": get_turn_manager().player_turn()}


@router.post("/end")
async def end(body: End) -> dict:
    try:
        get_turn_manager().player_end(body.mood, body.intention)
    except NotYourTurn as err:
        raise HTTPException(409, str(err)) from err
    return {"ok": True}
