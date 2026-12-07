"""One page for the world and the Desk: ``/`` opens the island, ``/desk`` the Overview tab."""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import Response

__all__ = ["WEB_DIR", "router"]

WEB_DIR = Path(__file__).resolve().parents[2] / "web"
router = APIRouter()


def _page(request: Request, path: Path) -> Response:
    settings = request.app.state.settings
    html = path.read_text(encoding="utf-8")
    if settings.READ_ONLY:
        html = html.replace('<html lang="en">', '<html lang="en" data-read-only="1">', 1)
        html = html.replace("<title>Pantheon | Halden</title>",
                            "<title>Pantheon | Halden (read-only)</title>", 1)
    return Response(html, media_type="text/html")


@router.get("/", include_in_schema=False)
async def viewer(request: Request) -> Response:
    return _page(request, WEB_DIR / "viewer" / "index.html")


@router.get("/desk", include_in_schema=False)
async def desk(request: Request) -> Response:
    """The same page, opened on the Desk's Overview tab."""
    return _page(request, WEB_DIR / "viewer" / "index.html")
