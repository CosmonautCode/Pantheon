"""The Settings page (plan 16): app-wide settings in ``app.db``. Keys are never returned in
full; changes to the model apply at once."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from app.fleet.runtime_service import get_runtime_manager
from app.foundation.app_settings_service import get_app_settings_manager

__all__ = ["router"]

router = APIRouter(prefix="/api/settings")


@router.get("")
async def read_settings() -> dict[str, Any]:
    return get_app_settings_manager().values()


class SettingsChange(BaseModel):
    llm_base_url: str | None = None
    llm_model: str | None = None
    llm_rpm: int | None = Field(None, ge=1, le=1000)
    llm_concurrency: int | None = Field(None, ge=1, le=32)
    llm_backoff_seconds: float | None = Field(None, ge=0, le=600)
    llm_max_backoff_seconds: float | None = Field(None, ge=1, le=3600)
    llm_timeout_seconds: float | None = Field(None, ge=5, le=1800)
    read_only_enabled: bool | None = None
    read_only_port: int | None = Field(None, ge=1024, le=65535)


@router.post("")
async def change_settings(body: SettingsChange, request: Request) -> dict[str, Any]:
    found = get_app_settings_manager().set_values(body.model_dump(exclude_none=True))
    get_runtime_manager().reconfigure_model(request.app.state.settings)
    return found


class NewKey(BaseModel):
    key: str = Field(min_length=8, max_length=400)


@router.post("/keys")
async def add_key(body: NewKey, request: Request) -> dict[str, Any]:
    get_app_settings_manager().add_key(body.key)
    get_runtime_manager().reconfigure_model(request.app.state.settings)
    return get_app_settings_manager().values()


@router.delete("/keys/{index}")
async def remove_key(index: int, request: Request) -> dict[str, Any]:
    try:
        get_app_settings_manager().remove_key(index)
    except IndexError as err:
        raise HTTPException(404, "no such key") from err
    get_runtime_manager().reconfigure_model(request.app.state.settings)
    return get_app_settings_manager().values()


@router.post("/keys/test")
async def test_keys() -> dict[str, Any]:
    """One cheap request with the configured keys: is the model reachable?"""
    state = await get_runtime_manager().check()
    return state.model_dump()
