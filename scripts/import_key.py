"""Copy the NVIDIA key from HyenaBot's registry into the Matrix registry (decision D2).

Usage: uv run python -m scripts.import_key [path to HyenaBot/app/data/registry.db]
The key is never printed.
"""

from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

from app.config import get_settings
from app.fleet.registry_service import get_registry_manager

DEFAULT = Path(__file__).resolve().parents[2] / "HyenaBot" / "app" / "data" / "registry.db"


def main() -> int:
    source = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
    with sqlite3.connect(f"file:{source}?mode=ro", uri=True) as conn:
        row = conn.execute("SELECT value FROM secrets WHERE key = 'nvidia_api_key'").fetchone()
    if not row or not row[0]:
        print(f"No key found in {source}.")
        return 1
    key = row[0].strip().strip('"').strip("'").strip()  # the source may hold it quoted
    registry = get_registry_manager()
    registry.open(get_settings().REGISTRY_PATH)
    registry.set_setting("nvidia_api_key", key)
    print("Key copied into the Matrix registry.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
