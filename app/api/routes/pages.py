"""The pages in browser mode. The pages are files under ``app/web`` and are served at the same
paths (``/menu/menu.html``, ``/viewer/index.html``, plan 33, D6), so they find their scripts by
relative paths, as they do when the desktop opens them as files. These routes keep the short
addresses: ``/`` opens the menu, ``/sim`` the island and ``/desk`` the Overview tab."""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import RedirectResponse, Response
from fastapi.staticfiles import StaticFiles

__all__ = ["DESK", "MENU", "VIEWER", "WEB_DIR", "FreshStatic", "router"]

WEB_DIR = Path(__file__).resolve().parents[2] / "web"
MENU = "/menu/menu.html"
VIEWER = "/viewer/index.html"
DESK = f"{VIEWER}#desk"  # the island page, opened on the Desk's Overview tab
router = APIRouter()
# The browser must ask again each time (a 304 when nothing changed), so an update to the scripts
# is never half-applied: new HTML with old cached scripts left pages such as Insights blank.
NO_CACHE = {"Cache-Control": "no-cache"}


class FreshStatic(StaticFiles):
    """The pages, scripts and styles, sent so the browser revalidates them on every load."""

    def file_response(self, *args, **kwargs) -> Response:
        response = super().file_response(*args, **kwargs)
        response.headers.update(NO_CACHE)
        return response


@router.get("/", include_in_schema=False)
async def menu() -> RedirectResponse:
    """The main menu (plan 16)."""
    return RedirectResponse(MENU)


@router.get("/sim", include_in_schema=False)
async def viewer() -> RedirectResponse:
    """The open simulation: the island and the Desk tabs."""
    return RedirectResponse(VIEWER)


@router.get("/desk", include_in_schema=False)
async def desk() -> RedirectResponse:
    """The same page, opened on the Desk's Overview tab."""
    return RedirectResponse(DESK)
