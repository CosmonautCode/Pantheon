"""Facade of the local model domain (plan 28): hardware, recommendations, installed models,
downloads, the engine and the speed test."""

from __future__ import annotations

from collections.abc import Callable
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

__all__ = ["DownloadFailed", "EngineFailed", "EngineNotFound", "LocalModelError",
           "LocalModelManager", "ModelNotInstalled"]  # fmt: skip


class LocalModelManager:
    """Local models and the engine; stateless."""

    def configure(self, app_folder: Path) -> None:
        local_library.configure(app_folder / "models")
        local_engine_fetch.configure(app_folder / "engine")

    def fetch_engine(self, on_installed: Callable[[], None] | None = None) -> dict[str, Any]:
        """Download and unpack llama-server (about 39 MB) when this copy has none.
        ``on_installed`` runs when the files are in place (the caller starts its model)."""

        def done(path: Path) -> None:
            local_engine_fetch.install(path, local_engine_fetch.folder())
            local_hardware.reset()  # the engine now lists the graphics cards it can use
            local_engine.clear_failure()
            if on_installed is not None:
                on_installed()

        return local_download.start(
            local_engine_fetch.DOWNLOAD_ID, local_engine_fetch.URL, local_engine_fetch.zip_path(),
            size=local_engine_fetch.SIZE, sha256=local_engine_fetch.SHA256, on_done=done,
        )  # fmt: skip

    def hardware(self, refresh: bool = False) -> dict[str, Any]:
        return local_hardware.detect(
            local_library.folder(), local_engine.find_binary(), refresh=refresh
        )

    def recommendations(self) -> list[dict[str, Any]]:
        """The catalog with fit and speed for this computer: fits first, too big last."""
        hw, have = self.hardware(), {m["id"] for m in local_library.installed()}
        found = [{**m, "installed": m["id"] in have, **local_fit.assess(m, hw)}
                 for m in local_catalog.entries()]  # fmt: skip
        order = {"fits": 0, "tight": 1, "too_big": 2}
        return sorted(found, key=lambda m: (order[m["fit"]], m["rank"]))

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
        binary = local_engine.find_binary()
        fetched = {"release": local_engine_fetch.RELEASE, "download_size": local_engine_fetch.SIZE}
        return {**local_engine.state(), "binary": str(binary) if binary else None, **fetched}

    def engine_lines(self) -> list[str]:
        return local_engine.lines()

    def on_engine_change(self, listener: Callable[[dict[str, Any], str | None], None]) -> None:
        local_engine.on_change(listener)

    def ensure_engine(self, model_id: str) -> None:
        found = self.model(model_id)
        local_engine.ensure(model_id, Path(found["path"]), context=found["context"],
                            flags=self._flags(found))  # fmt: skip

    async def start_engine(self, model_id: str) -> dict[str, Any]:
        found = self.model(model_id)
        return await local_engine.start(model_id, Path(found["path"]), context=found["context"],
                                        flags=self._flags(found))  # fmt: skip

    async def stop_engine(self) -> None:
        await local_engine.stop()

    async def bench(self) -> dict[str, Any]:
        running = local_engine.state()
        if running["state"] != "running":
            raise EngineFailed("start the engine first")
        result = await local_bench.run(running["url"], running["model"])
        local_library.set_bench(running["model"], result)
        return result

    @staticmethod
    def _flags(found: dict[str, Any]) -> dict[str, Any]:
        return {k: found[k] for k in ("gpu_layers", "cpu_moe_layers") if k in found}
