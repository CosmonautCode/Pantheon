"""Facade of the share domain: make and open shared files."""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any

from app.config import Settings
from app.fleet.share_service.errors import ShareError
from app.fleet.share_service.functions import envelope as share_envelope
from app.fleet.share_service.functions import saves as share_saves

__all__ = ["ShareError", "ShareManager"]


class ShareManager:
    """One file for a villager, a map, a scenario or a whole simulation; stateless."""

    def __init__(self, library) -> None:
        self._library = library

    def share(self, settings: Settings, kind: str, key: str) -> str:
        """The file's text. Raises ``KeyError`` for something unknown."""
        root = settings.LIBRARY_DIR
        found = {"agent": self._library.agent, "map": self._library.map,
                 "scenario": self._library.scenario}[kind](root, key)  # fmt: skip
        return share_envelope.write(kind, found)

    def look(self, text: str) -> dict[str, Any]:
        """What a shared file holds, before it is added. Raises ``ShareError``."""
        kind, data = share_envelope.read(text)
        about = {"agent": lambda d: [d.role, d.persona[:300]],
                 "map": lambda d: [f"{d.width} by {d.height}, {len(d.places)} places"],
                 "scenario": lambda d: [d.tagline, f"{d.days} days"]}[kind](data)  # fmt: skip
        name = getattr(data, "name", None) or getattr(data, "label", "")
        return {"kind": kind, "name": name, "about": [a for a in about if a]}

    def add(self, settings: Settings, text: str) -> dict[str, Any]:
        """Put a shared file into the library under a free name. Raises ``ShareError``."""
        kind, data = share_envelope.read(text)
        root, lib = settings.LIBRARY_DIR, self._library
        try:
            if kind == "agent":
                taken = {a.slug for a in lib.agents(root)}
                slug = data.slug if data.slug not in taken else f"{data.slug[:28]}_{len(taken)}"
                saved = lib.save_agent(root, data.model_copy(update={"slug": slug}))
                return {"kind": kind, "key": saved.slug}
            if kind == "map":
                taken = {m["key"] for m in lib.maps(root)}
                key = data.key if data.key not in taken else f"{data.key[:24]}-{len(taken)}"
                saved = lib.save_map(root, data.model_copy(update={"key": key}))
                return {"kind": kind, "key": saved.key}
            return {"kind": kind, "key": lib.save_scenario(root, data).key}
        except (KeyError, ValueError) as err:
            raise ShareError(str(err)) from err

    def export_simulation(self, folder: Path, meta: dict[str, Any], target: Path) -> Path:
        return share_saves.export(folder, meta, target)

    def look_simulation(self, source: Path) -> dict[str, Any]:
        return share_saves.inspect(source)

    def add_simulation(self, settings: Settings, source: Path, name: str) -> dict[str, Any]:
        return share_saves.install(settings, source, name)

    def holding_place(self) -> Path:
        """Where an uploaded save waits until it is added or dropped."""
        found = Path(tempfile.gettempdir()) / "pantheon-shared"
        found.mkdir(exist_ok=True)
        return found
