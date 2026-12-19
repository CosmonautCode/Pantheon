"""``registry.db``: the agents and the world settings. Seeded with the ten villagers."""

from __future__ import annotations

import json
from pathlib import Path

from app.fleet.registry_service.functions.ambitions import AMBITIONS
from app.fleet.registry_service.functions.old_personas import OLD, OLD_ROLES
from app.fleet.registry_service.functions.villagers import (
    AGNES_PERSONA,
    MOBA,
    VILLAGERS,
    VINCE_PERSONA,
    WORKPLACES,
)
from app.foundation.common_service.agents import AgentProfile
from app.foundation.database_service.functions import sqlite

__all__ = [
    "add_agent", "agents", "configure", "get_setting", "is_open", "path", "reset", "set_setting",
    "update_agent",
]  # fmt: skip

_SCHEMA = (
    "CREATE TABLE IF NOT EXISTS agents (slug TEXT PRIMARY KEY, name TEXT NOT NULL, "
    "role TEXT NOT NULL, home INTEGER NOT NULL, colour TEXT NOT NULL, temperament TEXT NOT NULL, "
    "skills TEXT NOT NULL, persona TEXT NOT NULL, enabled INTEGER NOT NULL DEFAULT 1)",
    "CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)",
)
_EDITABLE = {"persona", "colour", "enabled", "temperament", "model", "home", "workplace"}
_path: Path | None = None


def _ambition(profile: AgentProfile) -> str:
    return json.dumps(profile.ambition) if profile.ambition else ""


def configure(db_path: Path) -> None:
    """Set the file, create the tables, and seed the roster once per roster version."""
    global _path
    db_path.parent.mkdir(parents=True, exist_ok=True)
    _path = db_path
    with sqlite.write(db_path) as conn:
        for statement in _SCHEMA:
            conn.execute(statement)
        have = {row["name"] for row in conn.execute("PRAGMA table_info(agents)")}
        if "model" not in have:
            conn.execute("ALTER TABLE agents ADD COLUMN model TEXT")
        if "workplace" not in have:  # plan 37: the built-in villagers get their workplaces
            conn.execute("ALTER TABLE agents ADD COLUMN workplace TEXT NOT NULL DEFAULT ''")
            for slug, place in WORKPLACES.items():
                conn.execute("UPDATE agents SET workplace = ? WHERE slug = ?", (place, slug))
        if "ambition" not in have:  # plan 39: what the built-in villagers want from life
            conn.execute("ALTER TABLE agents ADD COLUMN ambition TEXT NOT NULL DEFAULT ''")
            for slug, want in AMBITIONS.items():
                conn.execute("UPDATE agents SET ambition = ? WHERE slug = ?",
                             (json.dumps(want), slug))  # fmt: skip
        # Mira was near-white, unreadable on light pages; registries made before keep her black.
        conn.execute(
            "UPDATE agents SET colour = '#222222' WHERE slug = 'mira' AND colour = '#f2f2ee'"
        )
        # The roster is seeded once per version: version 2 brought five villagers. A registry
        # already at the current version is never touched again, so nobody comes back.
        conn.execute("CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT)")
        # A fixed built-in persona replaces the old built-in text; a persona you edited stays.
        current = {v.slug: v for v in VILLAGERS}
        for slug, old in OLD.items():
            conn.execute("UPDATE agents SET persona = ? WHERE slug = ? AND persona = ?",
                         (current[slug].persona, slug, old))  # fmt: skip
        for slug, old in OLD_ROLES.items():
            conn.execute("UPDATE agents SET role = ? WHERE slug = ? AND role = ?",
                         (current[slug].role, slug, old))  # fmt: skip
        row = conn.execute("SELECT value FROM meta WHERE key = 'roster'").fetchone()
        if row is None or int(row["value"]) < ROSTER_VERSION:
            for v in VILLAGERS:
                conn.execute(
                    "INSERT OR IGNORE INTO agents (slug, name, role, home, colour, temperament, "
                    "skills, persona, workplace, ambition) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (v.slug, v.name, v.role, v.home, v.colour, v.temperament,
                     json.dumps(v.skills), v.persona, v.workplace, _ambition(v)),
                )  # fmt: skip
            if row is not None and int(row["value"]) < 7:
                conn.execute("UPDATE agents SET persona = ? WHERE slug = 'agnes'", (AGNES_PERSONA,))
            if row is not None and int(row["value"]) < 6:
                conn.execute(
                    "UPDATE agents SET persona = ?, temperament = ? WHERE slug = 'moba'", MOBA
                )
            if row is None or int(row["value"]) < 3:
                conn.execute(
                    "UPDATE agents SET persona = ?, role = ?, temperament = ? WHERE slug = 'vince'",
                    (VINCE_PERSONA, "a criminal who runs the Black Market",
                     "ruthless, smooth, secretive, loyal only to himself"),
                )  # fmt: skip
            conn.execute("INSERT OR REPLACE INTO meta (key, value) VALUES ('roster', ?)",
                         (str(ROSTER_VERSION),))  # fmt: skip


ROSTER_VERSION = 7  # 2: five villagers; 3: Vince a criminal; 4: Moba; 5: Finch, Kodi,
# Waffles; 6: Moba's persona from what Yeena learned; 7: Agnes's criminal side


def reset() -> None:
    global _path
    sqlite.close_all()
    _path = None


def is_open() -> bool:
    """True once a simulation's registry is set. At the main menu no simulation is open."""
    return _path is not None


def path() -> Path:
    if _path is None:
        raise RuntimeError("the registry is not configured")
    return _path


def agents(enabled_only: bool = True) -> list[AgentProfile]:
    sql = "SELECT * FROM agents" + (" WHERE enabled = 1" if enabled_only else "")
    with sqlite.connect(path()) as conn:
        rows = conn.execute(sql + " ORDER BY home").fetchall()
    return [
        AgentProfile(
            slug=r["slug"],
            name=r["name"],
            role=r["role"],
            home=r["home"],
            colour=r["colour"],
            persona=r["persona"],
            temperament=r["temperament"],
            skills=json.loads(r["skills"]),
            model=r["model"] or None,
            workplace=r["workplace"] or "",
            ambition=json.loads(r["ambition"]) if r["ambition"] else None,
        )  # fmt: skip
        for r in rows
    ]


def add_agent(profile: AgentProfile, enabled: bool = True) -> None:
    """Add (or replace) one agent: an agent from the library joining a new simulation."""
    with sqlite.write(path()) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO agents (slug, name, role, home, colour, temperament, skills, "
            "persona, enabled, model, workplace, ambition) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (profile.slug, profile.name, profile.role, profile.home, profile.colour,
             profile.temperament, json.dumps(profile.skills), profile.persona, int(enabled),
             profile.model, profile.workplace, _ambition(profile)),
        )  # fmt: skip


def update_agent(slug: str, **fields: object) -> bool:
    unknown = set(fields) - _EDITABLE
    if unknown:
        raise ValueError(f"cannot change: {sorted(unknown)}")
    if not fields:
        return False
    sets = ", ".join(f"{name} = :{name}" for name in fields)
    with sqlite.write(path()) as conn:
        cursor = conn.execute(f"UPDATE agents SET {sets} WHERE slug = :slug", {**fields,
                              "slug": slug})  # fmt: skip
    return cursor.rowcount > 0


def get_setting(key: str, default: str | None = None) -> str | None:
    with sqlite.connect(path()) as conn:
        row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else default


def set_setting(key: str, value: object) -> None:
    with sqlite.write(path()) as conn:
        conn.execute(
            "INSERT INTO settings (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, str(value)),
        )
