"""Agents for the Desk: the list, one agent in full, one turn in full."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from app.fleet.runtime_service import get_runtime_manager
from app.insight.inspect_service import get_inspect_manager

__all__ = ["router"]

router = APIRouter(prefix="/api/agents")


@router.get("")
async def list_agents() -> list[dict]:
    return get_inspect_manager().agents()


@router.get("/{slug}")
async def agent(slug: str, request: Request) -> dict:
    found = get_inspect_manager().agent(slug)
    if found is None:
        raise HTTPException(404, f"no agent {slug}")
    if request.app.state.settings.READ_ONLY:  # watchers do not see how a villager is written
        found = {k: v for k, v in found.items() if k not in ("persona", "model")}
    return found


@router.get("/{slug}/turns/{turn_id}")
async def turn(slug: str, turn_id: int) -> dict:
    found = get_inspect_manager().turn(slug, turn_id)
    if found is None:
        raise HTTPException(404, "no such turn")
    return found


class AgentChange(BaseModel):
    persona: str | None = Field(None, min_length=20, max_length=2000)
    temperament: str | None = Field(None, max_length=120)
    colour: str | None = Field(None, pattern=r"^#[0-9a-fA-F]{6}$")
    model: str | None = Field(None, max_length=120)  # "" goes back to the default model


@router.patch("/{slug}")
async def change_agent(slug: str, body: AgentChange) -> dict:
    fields = body.model_dump(exclude_none=True)
    if not fields:
        raise HTTPException(422, "nothing to change")
    if not get_runtime_manager().update_agent(slug, **fields):
        raise HTTPException(404, f"no agent {slug}")
    return {"changed": sorted(fields)}
