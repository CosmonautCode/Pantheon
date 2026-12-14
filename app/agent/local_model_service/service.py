"""Facade of the local model domain (plan 28): hardware, recommendations, installed models,
downloads, the engine and the speed test."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from app.agent.local_model_service.errors import (
    DownloadFailed,
    EngineFailed,
    EngineNotFound,
    LocalModelError,
    ModelNotInstalled,
)
from app.agent.local_model_service.functions import bench as local_bench
from app.agent.local_model_service.functions import catalog as local_catalog
from app.agent.local_model_service.functions import download as local_download
from app.agent.local_model_service.functions import engine as local_engine
from app.agent.local_model_service.functions import engine_fetch as local_engine_fetch
from app.agent.local_model_service.functions import entries as local_entries
from app.agent.local_model_service.functions import fit as local_fit
from app.agent.local_model_service.functions import hardware as local_hardware
from app.agent.local_model_service.functions import library as local_library
from app.agent.local_model_service.functions import pick as local_pick

__all__ = ["DownloadFailed", "EngineFailed", "EngineNotFound", "LocalModelError",
           "LocalModelManager", "ModelNotInstalled"]  # fmt: skip


class LocalModelManager:
    """Local models and the engine; stateless."""

    def configure(self, app_folder: Path) -> None:
        local_library.configure(app_folder / "models")
        local_engine_fetch.configure(app_folder / "engine")

    def fetch_engine(self, pack: str | None = None,
                     on_installed: Callable[[], Awaitable[None] | None] | None = None,
                     ) -> dict[str, Any]:  # fmt: skip
        """Download and unpack an engine pack (default: the best one for this computer).
        ``on_installed`` runs when the files are in place (the caller starts its model)."""

        def done() -> Awaitable[None] | None:
            local_hardware.reset()  # the engine now lists the graphics cards it can use
            local_engine.clear_failure()
            return on_installed() if on_installed is not None else None

        return local_engine_fetch.fetch(pack or local_engine_fetch.preferred(), done)

    def hardware(self, refresh: bool = False) -> dict[str, Any]:
        found = local_hardware.detect(
            local_library.folder(), local_engine.find_binary(), refresh=refresh
        )
        local_engine_fetch.prefer(local_engine_fetch.best_for(found["gpu"]))
        return found

    def recommendations(self) -> list[dict[str, Any]]:
        """The catalog with fit and speed for this computer: Recommended, then Fastest, then
        fits first, too big last. Among
        models that fit as well, one that always thinks or makes a turn slow comes later. One
        model carries ``recommended`` (``pick.best``), and at most one other ``fastest``."""
        hw, have = self.hardware(), {m["id"] for m in local_library.installed()}
        found = [{**m, "installed": m["id"] in have, **local_fit.assess(m, hw)}
                 for m in local_catalog.entries()]  # fmt: skip
        chosen, quick = local_pick.best(found), local_pick.fastest(found)
        found = [{**m, "recommended": m["id"] == chosen,
                  "fastest": m["id"] == quick and quick != chosen} for m in found]  # fmt: skip
        order = {"fits": 0, "tight": 1, "too_big": 2}
        slow = local_fit.SLOW_TURN_MINUTES
        return sorted(found, key=lambda m: (not m["recommended"], not m["fastest"],
                                            order[m["fit"]], bool(m.get("thinking")),
                                            m["turn_minutes"] > slow, m["rank"]))  # fmt: skip

    def installed(self) -> list[dict[str, Any]]:
        hw = self.hardware()
        return [{**m, **local_fit.assess(m, hw)} for m in local_library.installed()]

    def model(self, model_id: str) -> dict[str, Any]:
        """One installed model with its fit (placement flags included)."""
        entry = local_library.get(model_id)
        return {**entry, **local_fit.assess(entry, self.hardware()), "path":
                str(local_library.path_of(entry))}  # fmt: skip

    def downloads(self) -> dict[str, dict[str, Any]]:
        return local_download.states()

    def download(self, model_id: str) -> dict[str, Any]:
        entry = local_catalog.entry(model_id)
        if entry is None:
            raise ModelNotInstalled(f"no recommended model {model_id}")
        target = local_library.folder() / entry["file"]

        def done(path: Path) -> None:
            local_library.add(local_entries.from_catalog(model_id, path))

        return local_download.start(model_id, entry["url"], target, size=entry["size"],
                                    sha256=entry["sha256"], on_done=done)  # fmt: skip

    def download_link(self, url: str) -> dict[str, Any]:
        """Any ``.gguf`` link (a Hugging Face ``blob`` page link works too)."""
        parsed = urlparse(url.strip().replace("/blob/", "/resolve/"))
        name = Path(parsed.path).name
        if parsed.scheme != "https" or not name.lower().endswith(".gguf"):
            raise ValueError("give an https link that ends in .gguf")
        target = local_library.folder() / name

        def done(path: Path) -> None:
            local_library.add(local_entries.from_file(path, parsed.geturl(), keep_path=False))

        return local_download.start(local_library.slug(name), parsed.geturl(), target,
                                    size=None, sha256=None, on_done=done)  # fmt: skip

    def pause(self, model_id: str) -> None:
        local_download.pause(model_id)

    async def cancel(self, model_id: str) -> None:
        entry = local_catalog.entry(model_id)
        name = entry["file"] if entry else f"{model_id}.gguf"
        await local_download.cancel(model_id, local_library.folder() / name)

    def add_file(self, path: str) -> dict[str, Any]:
        file = Path(path.strip().strip('"'))
        if not file.is_file():
            raise ValueError(f"no file at {file}")
        return local_library.add(local_entries.from_file(file, None, keep_path=True))

    def remove(self, model_id: str) -> None:
        local_library.remove(model_id)

    def engine(self) -> dict[str, Any]:
        """The engine's state, the pack it runs and the packs this computer can download."""
        self.hardware()  # the preferred pack follows the graphics card
        binary, have = local_engine.find_binary(), local_engine_fetch.installed()
        packs = {key: {"name": p["name"], "size": p["size"], "installed": key in have}
                 for key, p in local_engine_fetch.PACKS.items()}  # fmt: skip
        return {
            **local_engine.state(), "binary": str(binary) if binary else None,
            "pack": local_engine_fetch.pack_of(binary), "best": local_engine_fetch.preferred(),
            "packs": packs, "fetching": local_engine_fetch.fetching(),
            "release": local_engine_fetch.RELEASE, "thinking_budget": local_fit.THINKING_BUDGET,
        }  # fmt: skip

    def engine_lines(self) -> list[str]:
        return local_engine.lines()

    def on_engine_change(self, listener: Callable[[dict[str, Any], str | None], None]) -> None:
        local_engine.on_change(listener)

    def ensure_engine(self, model_id: str, *, thinking: bool = False, slots: int = 1) -> None:
        found = self.model(model_id)
        flags = self._flags(found, thinking, self._fit(found, slots))
        local_engine.ensure(model_id, Path(found["path"]), context=found["context"], flags=flags)

    async def start_engine(self, model_id: str, *, thinking: bool = False,
                           slots: int = 1) -> dict[str, Any]:  # fmt: skip
        found = self.model(model_id)
        flags = self._flags(found, thinking, self._fit(found, slots))
        return await local_engine.start(model_id, Path(found["path"]), context=found["context"],
                                        flags=flags)  # fmt: skip

    def dynamic_slots(self, model_id: str | None) -> int:
        """Engine slots for dynamic mode that this model fits on this computer (plan 31)."""
        entry = next((m for m in local_library.installed() if m["id"] == model_id), None)
        return local_fit.slots(entry, self.hardware(), local_fit.DYNAMIC_SLOTS) if entry else 1

    def engine_slots(self) -> int:
        """The slots of the running engine: requests it answers at the same time."""
        running = local_engine.state()
        if running["state"] != "running" or running["rung"]:  # the processor rungs use one
            return 1
        return int(running["flags"].get("slots", 1))

    async def stop_engine(self) -> None:
        await local_engine.stop()

    async def bench(self) -> dict[str, Any]:
        running = local_engine.state()
        if running["state"] != "running":
            raise EngineFailed("start the engine first")
        result = await local_bench.run(running["url"], running["model"])
        local_library.set_bench(running["model"], result)
        return result

    def _fit(self, found: dict[str, Any], slots: int) -> int:
        return local_fit.slots(found, self.hardware(), slots) if slots > 1 else 1

    @staticmethod
    def _flags(found: dict[str, Any], thinking: bool, slots: int = 1) -> dict[str, Any]:
        keys = ("gpu_layers", "cpu_moe_layers", "cache_ram_mb", "speculate", "threads",
                "threads_batch")  # fmt: skip
        flags = {k: found[k] for k in keys if k in found}
        return {**flags, "thinking_budget": local_fit.THINKING_BUDGET if thinking else 0,
                "slots": slots}  # fmt: skip
