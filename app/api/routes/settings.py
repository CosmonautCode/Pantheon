"""The Settings page (plan 16): app-wide settings in ``app.db``. The model, its keys and its
pace moved to the AI page (``routes/ai.py``, plan 28). Settings keeps Sharing (and Music, which
lives in the browser)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.foundation.app_settings_service import get_app_settings_manager

__all__ = ["router"]

router = APIRouter(prefix="/api/settings")


@router.get("")
async def read_settings() -> dict[str, Any]:
    return get_app_settings_manager().values()


class SettingsChange(BaseModel):
    read_only_enabled: bool | None = None
    read_only_port: int | None = Field(None, ge=1024, le=65535)
    ai_tour_done: bool | None = None


@router.post("")
async def change_settings(body: SettingsChange) -> dict[str, Any]:
    return get_app_settings_manager().set_values(body.model_dump(exclude_none=True))
