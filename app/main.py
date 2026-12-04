"""Composition root: ``create_app()``. The lifespan opens the world and starts its clock."""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api.routes import agents, insight, overseer, pages, world
from app.config import get_settings
from app.fleet.runtime_service import get_runtime_manager

__all__ = ["create_app"]


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    logging.basicConfig(level=settings.LOG_LEVEL, format="%(asctime)s %(levelname)s %(message)s")
    runtime = get_runtime_manager()
    runtime.open(settings)
    runtime.start(settings)
    try:
        yield
    finally:
        await runtime.close()


def create_app() -> FastAPI:
    app = FastAPI(title="The Matrix", lifespan=_lifespan)
    for module in (world, agents, insight, overseer, pages):
        app.include_router(module.router)
    app.mount("/static", StaticFiles(directory=pages.WEB_DIR), name="static")
    return app
