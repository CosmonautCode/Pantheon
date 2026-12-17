"""The Overseer brings villagers back or brings new ones (doc 34 section 3), at any time."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from app.fleet.runtime_service import get_runtime_manager
from app.sim.narrator_service import get_narrator_manager

__all__ = ["router"]

router = APIRouter(prefix="/api/overseer")


class Villager(BaseModel):
    slug: str = Field(pattern=r"^[a-z0-9_-]{1,40}$")


@router.get("/dead")
def dead() -> list[dict]:
    return get_narrator_manager().dead()


@router.post("/revive")
async def revive(body: Villager) -> dict:
    try:
        return get_narrator_manager().revive(body.slug)
    except ValueError as err:
        raise HTTPException(404, str(err)) from err


@router.get("/newcomers")
def newcomers(request: Request) -> list[dict]:
    return get_runtime_manager().newcomers(request.app.state.settings)


@router.post("/newcomer")
async def newcomer(body: Villager, request: Request) -> dict:
    try:
        return get_runtime_manager().bring_newcomer(request.app.state.settings, body.slug)
    except ValueError as err:
        raise HTTPException(409, str(err)) from err
