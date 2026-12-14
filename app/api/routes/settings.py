"""The Settings page (plan 16): app-wide settings in ``app.db``. The model, its keys and its
pace moved to the AI page (``routes/ai.py``, plan 28). The Settings page keeps Music, which lives
in the window's own storage. The AI page keeps its tour flag here."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel

from app.foundation.app_settings_service import get_app_settings_manager

__all__ = ["router"]

router = APIRouter(prefix="/api/settings")


@router.get("")
async def read_settings() -> dict[str, Any]:
    return get_app_settings_manager().values()


class SettingsChange(BaseModel):
    ai_tour_done: bool | None = None


@router.post("")
async def change_settings(body: SettingsChange) -> dict[str, Any]:
    return get_app_settings_manager().set_values(body.model_dump(exclude_none=True))
