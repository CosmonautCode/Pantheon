"""Open a world or an agent database: set the path and apply its migrations."""

from __future__ import annotations

from pathlib import Path

from app.foundation.database_service.functions import agent_db, migrations, world_db

__all__ = ["open_agent", "open_world"]


def open_world(path: Path) -> list[str]:
    world_db.configure(path)
    return migrations.apply(world_db.path(), migrations.WORLD_DIR)


def open_agent(path: Path) -> list[str]:
    """For the current agent (``agents.use``)."""
    agent_db.configure(path)
    return migrations.apply(agent_db.path(), migrations.AGENT_DIR)
