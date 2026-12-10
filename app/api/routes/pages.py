"""One page for the world and the Desk: ``/`` opens the island, ``/desk`` the Overview tab."""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles

__all__ = ["WEB_DIR", "FreshStatic", "router"]

WEB_DIR = Path(__file__).resolve().parents[2] / "web"
router = APIRouter()
# The browser must ask again each time (a 304 when nothing changed), so an update to the scripts
# is never half-applied: new HTML with old cached scripts left pages such as Insights blank.
NO_CACHE = {"Cache-Control": "no-cache"}


class FreshStatic(StaticFiles):
    """The scripts and styles, sent so the browser revalidates them on every load."""

    def file_response(self, *args, **kwargs) -> Response:
        response = super().file_response(*args, **kwargs)
        response.headers.update(NO_CACHE)
        return response


def _page(request: Request, path: Path) -> Response:
    settings = request.app.state.settings
    html = path.read_text(encoding="utf-8")
    if settings.READ_ONLY:
        html = html.replace('<html lang="en">', '<html lang="en" data-read-only="1">', 1)
        html = html.replace(
            "<title>Pantheon | Halden</title>", "<title>Pantheon | Halden (read-only)</title>", 1
        )
    return Response(html, media_type="text/html", headers=NO_CACHE)


@router.get("/", include_in_schema=False)
async def menu(request: Request) -> Response:
    """The main menu (plan 16). Watchers on the read-only server go straight to the island."""
    if request.app.state.settings.READ_ONLY:
        return _page(request, WEB_DIR / "viewer" / "index.html")
    return _page(request, WEB_DIR / "menu" / "menu.html")


@router.get("/sim", include_in_schema=False)
async def viewer(request: Request) -> Response:
    """The open simulation: the island and the Desk tabs."""
    return _page(request, WEB_DIR / "viewer" / "index.html")


@router.get("/desk", include_in_schema=False)
async def desk(request: Request) -> Response:
    """The same page, opened on the Desk's Overview tab."""
    return _page(request, WEB_DIR / "viewer" / "index.html")
