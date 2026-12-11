"""Fetch the pinned llama.cpp release (``llama-server`` and its DLLs) into ``vendor/llama/``
for the build (plan 28). The SHA-256 is checked before the zip is unpacked.

Usage: uv run python -m scripts.fetch_llama
The spec files bundle ``vendor/llama/`` as ``llama/``, where the engine looks for it.
"""

from __future__ import annotations

import hashlib
import io
import sys
import zipfile
from pathlib import Path

import httpx

RELEASE = "b13146"
ASSET = f"llama-{RELEASE}-bin-win-vulkan-x64.zip"
URL = f"https://github.com/ggml-org/llama.cpp/releases/download/{RELEASE}/{ASSET}"
SHA256 = "58b409381586c749e74fca92e13223056a1723180e15600c27fc421a69b32257"
TARGET = Path(__file__).resolve().parents[1] / "vendor" / "llama"


def main() -> int:
    if (TARGET / "llama-server.exe").is_file():
        print(f"Already there: {TARGET}")
        return 0
    print(f"Downloading {ASSET} ...")
    reply = httpx.get(URL, follow_redirects=True, timeout=httpx.Timeout(30.0, read=300.0))
    reply.raise_for_status()
    found = hashlib.sha256(reply.content).hexdigest()
    if found != SHA256:
        print(f"The SHA-256 does not match ({found}). Nothing was unpacked.", file=sys.stderr)
        return 1
    TARGET.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(reply.content)) as archive:
        for member in archive.infolist():
            name = Path(member.filename).name  # flat: no folders, no paths out of TARGET
            if member.is_dir() or not name:
                continue
            (TARGET / name).write_bytes(archive.read(member))
    print(f"Unpacked to {TARGET}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
