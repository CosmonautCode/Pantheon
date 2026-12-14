"""The local engine's files: the pinned llama.cpp release, in one pack per kind of hardware.

- ``vulkan``: any graphics card (AMD, Intel, NVIDIA) and the processor. Small. A build bundles it
  (``scripts/fetch_llama.py``).
- ``cuda13`` and ``cuda12``: NVIDIA cards. The engine plus NVIDIA's CUDA runtime, so large. On an
  NVIDIA card CUDA usually writes much faster than Vulkan (plan 29 has the measurements).

The AI page downloads a pack (each zip through ``download``, so it shows progress and checks the
SHA-256) and unpacks it into ``engine/<pack>/`` in the app's data folder. An ``engine/`` folder
with the files at its top (the first release of the AI page) counts as ``vulkan``.

Module-level state: the engine folder and the pack the hardware check prefers.
"""

from __future__ import annotations

import asyncio
import logging
import zipfile
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any

from app.agent.local_model_service.errors import DownloadFailed
from app.agent.local_model_service.functions import download

__all__ = ["ASSET", "DOWNLOAD_ID", "PACKS", "RELEASE", "SHA256", "SIZE", "URL", "best_for",
           "configure", "fetch", "fetching", "folder", "install", "installed", "pack_folder",
           "pack_of", "prefer", "preferred", "reset", "url", "zip_path"]  # fmt: skip

RELEASE = "b13146"
_BASE = f"https://github.com/ggml-org/llama.cpp/releases/download/{RELEASE}/"
DOWNLOAD_ID = "llama-engine"
PACKS: dict[str, dict[str, Any]] = {
    "vulkan": {"name": "Vulkan: any graphics card or the processor", "files": (
        (f"llama-{RELEASE}-bin-win-vulkan-x64.zip", 38788427,
         "58b409381586c749e74fca92e13223056a1723180e15600c27fc421a69b32257"),)},
    "cuda13": {"name": "CUDA 13: NVIDIA cards, driver 580 or newer", "cuda": 13.0, "files": (
        ("cudart-llama-bin-win-cuda-13.5-x64.zip", 426314199,
         "c2bf4cc202bfbaaa7a0b75f5082457c3811326947bb216059b72839d844e9cba"),
        (f"llama-{RELEASE}-bin-win-cuda-13.5-x64.zip", 235825454,
         "131525629ffb25a675002e8a106d2e7f5225c74eae80a2e696d8fde6991e8b3b"))},
    "cuda12": {"name": "CUDA 12: NVIDIA cards with an older driver", "cuda": 12.4, "files": (
        ("cudart-llama-bin-win-cuda-12.4-x64.zip", 391443627,
         "8c79a9b226de4b3cacfd1f83d24f962d0773be79f1e7b75c6af4ded7e32ae1d6"),
        (f"llama-{RELEASE}-bin-win-cuda-12.4-x64.zip", 377601578,
         "e37933603b409a1e0d92e13ae335a8e06986300c72e930d7571174141dff4ca0"))},
}  # fmt: skip
for _pack in PACKS.values():
    _pack["size"] = sum(size for _, size, _ in _pack["files"])

# The runtime zip comes first: llama-server.exe appears only when its DLLs are already there.
# The Vulkan pack, for the build script:
ASSET, SIZE, SHA256 = PACKS["vulkan"]["files"][0]
URL = _BASE + ASSET
_SERVER = "llama-server.exe"

logger = logging.getLogger(__name__)
_folder: list[Path | None] = [None]
_fetching: dict[str, Any] = {}
_preferred: list[str] = ["vulkan"]


def configure(engine_folder: Path) -> None:
    _folder[0] = engine_folder


def folder() -> Path | None:
    return _folder[0]


def pack_folder(pack: str) -> Path:
    if _folder[0] is None:
        raise RuntimeError("the engine folder is not configured")
    return _folder[0] / pack


def best_for(gpu: dict[str, Any] | None) -> str:
    """CUDA for an NVIDIA card whose driver runs it, else Vulkan."""
    cuda = (gpu or {}).get("cuda") or 0.0
    for pack in ("cuda13", "cuda12"):
        if cuda >= PACKS[pack]["cuda"]:
            return pack
    return "vulkan"


def prefer(pack: str) -> None:
    _preferred[0] = pack if pack in PACKS else "vulkan"


def preferred() -> str:
    return _preferred[0]


def reset() -> None:
    """Forget the folder, the preferred pack and a pack download (tests)."""
    _folder[0] = None
    _preferred[0] = "vulkan"
    _fetching.clear()


def installed() -> list[str]:
    """The packs on disk, the preferred one first."""
    if _folder[0] is None:
        return []
    found = [p for p in PACKS if (_folder[0] / p / _SERVER).is_file()]
    if "vulkan" not in found and (_folder[0] / _SERVER).is_file():
        found.append("vulkan")  # the first release unpacked into engine/ itself
    return sorted(found, key=lambda p: (p != _preferred[0], list(PACKS).index(p)))


def pack_of(binary: Path | None) -> str | None:
    """The pack a found engine comes from: ``vulkan`` for a bundled or other build."""
    if binary is None:
        return None
    return binary.parent.name if binary.parent.name in PACKS else "vulkan"


def zip_path(name: str) -> Path:
    if _folder[0] is None:
        raise RuntimeError("the engine folder is not configured")
    return _folder[0].parent / name


def url(name: str) -> str:
    return _BASE + name


def install(archive: Path, target: Path) -> None:
    """Unpack flat into ``target`` (no folders, so no path leaves it), then delete the zip."""
    target.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as zipped:
        for member in zipped.infolist():
            name = Path(member.filename).name
            if member.is_dir() or not name:
                continue
            (target / name).write_bytes(zipped.read(member))
    archive.unlink(missing_ok=True)


def fetching() -> dict[str, Any]:
    """The pack being downloaded, and which of its files: ``{}`` when none."""
    return dict(_fetching)


def fetch(pack: str, on_installed: Callable[[], Awaitable[None] | None]) -> dict[str, Any]:
    """Download the pack's files one after another, each unpacked when checked. When the last is
    in place, ``on_installed`` runs. Raises ``DownloadFailed`` (another download runs)."""
    if pack not in PACKS:
        raise DownloadFailed(f"no engine pack {pack}")
    files, target = PACKS[pack]["files"], pack_folder(pack)

    def step(index: int) -> dict[str, Any]:
        name, size, sha256 = files[index]
        _fetching.update(pack=pack, part=index + 1, parts=len(files), size=PACKS[pack]["size"])

        def done(path: Path) -> Awaitable[None] | None:
            install(path, target)
            if index + 1 < len(files):  # after this download's task has ended
                asyncio.get_running_loop().call_soon(_next, index + 1)
                return None
            _fetching.clear()
            return on_installed()

        return download.start(DOWNLOAD_ID, url(name), zip_path(name), size=size, sha256=sha256,
                              on_done=done)  # fmt: skip

    def _next(index: int) -> None:
        try:
            step(index)
        except DownloadFailed as err:
            _fetching.clear()
            logger.warning("The engine pack %s stopped: %s", pack, err)

    return step(0)
