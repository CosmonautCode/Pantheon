"""Agents for the Desk: the list, one agent in full, one turn in full."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.insight.inspect_service import get_inspect_manager

__all__ = ["router"]

router = APIRouter(prefix="/api/agents")


@router.get("")
async def list_agents() -> list[dict]:
    return get_inspect_manager().agents()


@router.get("/{slug}")
async def agent(slug: str) -> dict:
    found = get_inspect_manager().agent(slug)
    if found is None:
        raise HTTPException(404, f"no agent {slug}")
    return found


@router.get("/{slug}/turns/{turn_id}")
async def turn(slug: str, turn_id: int) -> dict:
    found = get_inspect_manager().turn(slug, turn_id)
    if found is None:
        raise HTTPException(404, "no such turn")
    return found
