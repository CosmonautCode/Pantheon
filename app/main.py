"""Composition root: ``create_app()``.

Start it with ``uv run python -m app.main``: the app in a browser, served by uvicorn on
``WEB_PORT`` (8090). This is the development mode. The desktop app (``app.desktop``) runs the
same app with no server: its window calls the app through the bridge (``app.api.bridge``,
plan 33).

``world_open()`` opens and closes the world around both: the server here, the bridge there.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.agent.local_model_service import get_local_model_manager
from app.api import bridge
from app.api.routes import (
    agents,
    ai,
    arrivals,
    economy,
    editor,
    insight,
    lab,
    overseer,
    pages,
    player,
    scenarios,
    share,
    simulation,
    world,
)
from app.api.routes import menu as menu_routes
from app.api.routes import settings as settings_routes
from app.config import Settings, get_settings
from app.fleet.lab_service import get_lab_manager
from app.fleet.library_service import get_library_manager
from app.fleet.runtime_service import get_runtime_manager
from app.foundation.app_settings_service import get_app_settings_manager
from app.foundation.common_service import ports
from app.foundation.database_service.errors import DatabaseNotConfigured

__all__ = ["build_host", "build_servers", "create_app", "main", "serve", "world_open"]


def _logging(settings: Settings) -> None:
    logging.basicConfig(level=settings.LOG_LEVEL, format="%(asctime)s %(levelname)s %(message)s")


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
    """An app that owns the world opens it, runs its clock and closes it on shutdown. The server
    and the desktop bridge do not own it: ``world_open()`` prepares it around them."""
    get_app_settings_manager().open(app.state.settings.APP_PATH)  # app settings: always there
    get_local_model_manager().configure(get_app_settings_manager().folder())  # models (plan 28)
    get_library_manager().load_maps(app.state.settings.LIBRARY_DIR)  # maps from the editor
    if not app.state.owns_world:
        yield
        return
    settings = app.state.settings
    _logging(settings)
    runtime = get_runtime_manager()
    runtime.open(settings)
    runtime.start(settings)
    try:
        yield
    finally:
        await runtime.close()


def create_app(settings: Settings | None = None, owns_world: bool = True) -> FastAPI:
    if settings is None:
        settings = get_settings()
    app = FastAPI(title="Pantheon", lifespan=_lifespan)
    app.state.settings = settings
    app.state.owns_world = owns_world
    for module in (
        world, agents, insight, economy, overseer, simulation, settings_routes, menu_routes,
        editor, scenarios, lab, share, pages, player, ai, arrivals,
    ):  # fmt: skip
        app.include_router(module.router)
    app.mount("/static", pages.FreshStatic(directory=pages.WEB_DIR), name="static")  # old links
    # The pages and their files at the paths of the files under app/web (plan 33, D6), so a page
    # finds its scripts by the same relative paths here and when the desktop opens it as a file.
    app.mount("/", pages.FreshStatic(directory=pages.WEB_DIR), name="web")
    app.add_exception_handler(DatabaseNotConfigured, _no_simulation)
    return app


async def _no_simulation(request: Request, exc: Exception) -> JSONResponse:
    """A world route called while the main menu is up (no simulation open)."""
    return JSONResponse({"detail": "no simulation is open"}, status_code=409)


def build_servers(settings: Settings) -> list[uvicorn.Server]:
    """The server to run. A program that listens on its port (often an old copy) is stopped
    first."""
    get_app_settings_manager().open(settings.APP_PATH)
    for stopped in ports.free(settings.WEB_HOST, settings.WEB_PORT):
        logging.getLogger(__name__).warning(
            "Port %s was in use: stopped %s", settings.WEB_PORT, stopped
        )
    app = create_app(settings=settings, owns_world=False)
    config = uvicorn.Config(app, host=settings.WEB_HOST, port=settings.WEB_PORT, log_level="info")
    return [uvicorn.Server(config)]


def build_host(
    settings: Settings,
    *,
    push: Callable[[str], object],
    ask_path: Callable[[str], str | None],
    ask_open: Callable[[str], str | None] = lambda kinds: None,
) -> bridge.Host:
    """The app for the desktop window: no server, no port (plan 33). ``push`` sends events to
    the window, ``ask_path`` asks where to save a file and ``ask_open`` which file to open."""
    get_app_settings_manager().open(settings.APP_PATH)
    app = create_app(settings=settings, owns_world=False)
    return bridge.Host(app, lambda: world_open(settings), push=push, ask_path=ask_path,
                       ask_open=ask_open)  # fmt: skip


@asynccontextmanager
async def world_open(settings: Settings) -> AsyncIterator[None]:
    """Prepare the world before the app serves, and close it after. Plan 16: the app opens on
    the main menu with no simulation open. The old single world (from before simulations were
    folders) is removed once (decision P6)."""
    runtime = get_runtime_manager()
    removed = runtime.wipe_legacy(settings)
    if removed:
        logging.getLogger(__name__).warning("Removed the old world: %s", ", ".join(removed))
    runtime.reconfigure_model(settings)
    try:
        yield
    finally:
        await get_lab_manager().stop()
        await runtime.close_simulation()
        await runtime.close()


async def serve(settings: Settings, servers: list[uvicorn.Server]) -> None:
    """Run the servers until they stop."""
    async with world_open(settings):
        await asyncio.gather(*(server.serve() for server in servers))


def main() -> None:
    settings = get_settings()
    _logging(settings)
    servers = build_servers(settings)
    try:
        asyncio.run(serve(settings, servers))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
