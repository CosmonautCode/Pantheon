"""The Viewer at ``/`` and the Desk at ``/desk``."""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import FileResponse

__all__ = ["WEB_DIR", "router"]

WEB_DIR = Path(__file__).resolve().parents[2] / "web"
router = APIRouter()


@router.get("/", include_in_schema=False)
async def viewer() -> FileResponse:
    return FileResponse(WEB_DIR / "viewer" / "index.html")


@router.get("/desk", include_in_schema=False)
async def desk() -> FileResponse:
    return FileResponse(WEB_DIR / "desk" / "index.html")
