"""The local engine's files: the pinned llama.cpp release (``llama-server`` and its DLLs).

A build bundles them (``scripts/fetch_llama.py``). A copy without them gets them from the AI
page: Download the engine fetches the zip once (through ``download``, so it shows progress and
checks the SHA-256) and unpacks it into ``engine/`` in the app's data folder.

Module-level state: the engine folder.
"""

from __future__ import annotations

import zipfile
from pathlib import Path

__all__ = ["ASSET", "DOWNLOAD_ID", "RELEASE", "SHA256", "SIZE", "URL", "configure", "folder",
           "install", "zip_path"]  # fmt: skip

RELEASE = "b13146"
ASSET = f"llama-{RELEASE}-bin-win-vulkan-x64.zip"
URL = f"https://github.com/ggml-org/llama.cpp/releases/download/{RELEASE}/{ASSET}"
SHA256 = "58b409381586c749e74fca92e13223056a1723180e15600c27fc421a69b32257"
SIZE = 38788427
DOWNLOAD_ID = "llama-engine"

_folder: list[Path | None] = [None]


def configure(engine_folder: Path) -> None:
    _folder[0] = engine_folder


def folder() -> Path | None:
    return _folder[0]


def zip_path() -> Path:
    if _folder[0] is None:
        raise RuntimeError("the engine folder is not configured")
    return _folder[0].parent / ASSET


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
