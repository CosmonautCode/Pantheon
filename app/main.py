"""Composition root: ``create_app()``.

Start it with ``uv run python -m app.main``. A single process serves two uvicorn servers:
the normal read-write UI on ``WEB_PORT`` (8090) and a read-only UI on port 8100.

The world is opened and its clock started exactly once in ``main()`` (read-write server
only), then shared by both servers. The read-only server never advances the clock and
rejects mutating ``/api/*`` calls with ``403``.
"""

from __future__ import annotations

import asyncio
import logging
import re
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.agent.local_model_service import get_local_model_manager
from app.api.routes import (
    agents,
    ai,
    economy,
    editor,
    insight,
    overseer,
    pages,
    player,
    simulation,
    world,
)
from app.api.routes import menu as menu_routes
from app.api.routes import settings as settings_routes
from app.config import Settings, get_settings
from app.fleet.library_service import get_library_manager
from app.fleet.runtime_service import get_runtime_manager
from app.foundation.app_settings_service import get_app_settings_manager
from app.foundation.common_service import ports
from app.foundation.database_service.errors import DatabaseNotConfigured

__all__ = ["READ_ONLY_PATHS", "build_servers", "create_app", "main", "read_only_allows", "serve"]


# The only reads the read-only server allows: the world, the public tabs and the live stream.
# Private or costly reads (the Overseer's inbox, saved simulations, the bulk export, each
# turn's prompt sections and reasoning) are refused, as is every write.
READ_ONLY_PATHS = tuple(re.compile(p) for p in (
    r"^/$", r"^/sim$", r"^/desk$", r"^/static/.+$", r"^/api/health$", r"^/api/world$",
    r"^/api/world/events$", r"^/api/world/replay$", r"^/api/stream$", r"^/api/agents$",
    r"^/api/agents/[a-z0-9_]+$", r"^/api/metrics$", r"^/api/metrics/history$",
    r"^/api/metrics/breakdowns$", r"^/api/days$",
    r"^/api/timeline$", r"^/api/town$", r"^/api/economy$", r"^/api/relationships/matrix$",
    r"^/api/overseer/where$", r"^/api/places/[a-z0-9_]+$", r"^/api/society$", r"^/api/system$",
))  # fmt: skip


def read_only_allows(method: str, path: str) -> bool:
    return method in {"GET", "HEAD"} and any(p.match(path) for p in READ_ONLY_PATHS)


class ReadOnlyMiddleware(BaseHTTPMiddleware):
    """On the read-only server, refuse every write and every read not on the allow list."""

    async def dispatch(self, request: Request, call_next):
        if not read_only_allows(request.method, request.url.path):
            return JSONResponse({"detail": "read-only"}, status_code=403)
        return await call_next(request)


def _logging(settings: Settings) -> None:
    logging.basicConfig(level=settings.LOG_LEVEL, format="%(asctime)s %(levelname)s %(message)s")


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
    """An app that owns the world opens it, runs its clock and closes it on shutdown. Under
    ``main()`` neither server owns it: ``main()`` opens it once and both share it."""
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


def create_app(
    settings: Settings | None = None, read_only: bool = False, owns_world: bool = True
) -> FastAPI:
    if settings is None:
        settings = get_settings()
    app = FastAPI(title="Pantheon", lifespan=_lifespan)
    app.state.settings = settings
    app.state.owns_world = owns_world
    if read_only or settings.READ_ONLY:
        app.add_middleware(ReadOnlyMiddleware)
    for module in (
        world, agents, insight, economy, overseer, simulation, settings_routes, menu_routes,
        editor, pages, player, ai,
    ):  # fmt: skip
        app.include_router(module.router)
    app.mount("/static", pages.FreshStatic(directory=pages.WEB_DIR), name="static")
    app.add_exception_handler(DatabaseNotConfigured, _no_simulation)
    return app


async def _no_simulation(request: Request, exc: Exception) -> JSONResponse:
    """A world route called while the main menu is up (no simulation open)."""
    return JSONResponse({"detail": "no simulation is open"}, status_code=409)


def build_servers(normal_settings: Settings) -> list[uvicorn.Server]:
    """The servers to run: the app, and the read-only (watch) server when it is switched on in
    Settings (plan 16, P5). A program that listens on one of their ports is stopped first."""
    app_settings = get_app_settings_manager()
    app_settings.open(normal_settings.APP_PATH)
    saved = app_settings.values()
    pairs = [(create_app(settings=normal_settings, owns_world=False), normal_settings)]
    if saved["read_only_enabled"]:
        readonly_settings = normal_settings.model_copy(
            update={"READ_ONLY": True, "WEB_PORT": int(saved["read_only_port"])}
        )
        pairs.append(
            (create_app(settings=readonly_settings, read_only=True, owns_world=False),
             readonly_settings)
        )  # fmt: skip
    for _app, cfg in pairs:  # a program left on a port (often an old copy) is stopped
        for stopped in ports.free(cfg.WEB_HOST, cfg.WEB_PORT):
            logging.getLogger(__name__).warning(
                "Port %s was in use: stopped %s", cfg.WEB_PORT, stopped
            )
    return [
        uvicorn.Server(uvicorn.Config(app, host=cfg.WEB_HOST, port=cfg.WEB_PORT, log_level="info"))
        for app, cfg in pairs
    ]


async def serve(normal_settings: Settings, servers: list[uvicorn.Server]) -> None:
    """Run the servers until they stop. Plan 16: the app opens on the main menu with no
    simulation open; the old single world (from before simulations were folders) is removed
    once (decision P6)."""
    runtime = get_runtime_manager()
    removed = runtime.wipe_legacy(normal_settings)
    if removed:
        logging.getLogger(__name__).warning("Removed the old world: %s", ", ".join(removed))
    runtime.reconfigure_model(normal_settings)
    try:
        await asyncio.gather(*(server.serve() for server in servers))
    finally:
        await runtime.close_simulation()
        await runtime.close()


def main() -> None:
    normal_settings = get_settings()
    _logging(normal_settings)
    servers = build_servers(normal_settings)
    try:
        asyncio.run(serve(normal_settings, servers))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
