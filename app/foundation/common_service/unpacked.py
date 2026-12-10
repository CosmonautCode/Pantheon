"""Old unpacked copies of the one-file exe: PyInstaller's ``_MEI...`` folders in %TEMP%.

The one-file Pantheon.exe unpacks itself to ``%TEMP%\\_MEI...`` on each start (about 500 MB)
and removes that folder when it closes. A crash or a forced stop leaves the folder behind. At
start the exe removes the ones it left. A folder is removed only when all of these are true:

- it holds Pantheon's own files (``MARKER``): other programs' ``_MEI`` folders are never touched;
- it is older than ``MIN_AGE_S``: another copy may be unpacking into a new one now;
- it can be renamed: Windows refuses that while a running copy has files open in it.
"""

from __future__ import annotations

import shutil
import time
from pathlib import Path

__all__ = ["MARKER", "MIN_AGE_S", "clear_orphans", "own_folder"]

MARKER = Path("app") / "web" / "splash.png"
MIN_AGE_S = 600
_PREFIX = "_MEI"
_GONE = "-old"  # a folder renamed for removal; removed at the next start if it stayed


def own_folder(meipass: str | None) -> Path | None:
    """This run's unpack folder, or None when this is not the one-file exe."""
    if not meipass:
        return None
    folder = Path(meipass)
    return folder if folder.name.startswith(_PREFIX) else None


def _ours_and_idle(folder: Path, own: Path, now: float) -> bool:
    if folder == own or not folder.is_dir() or not (folder / MARKER).is_file():
        return False
    return now - folder.stat().st_mtime >= MIN_AGE_S


def clear_orphans(own: Path | None, now: float | None = None) -> list[str]:
    """Remove old Pantheon unpack folders beside ``own``. Returns the names removed."""
    if own is None:
        return []
    now = time.time() if now is None else now
    removed = []
    for folder in sorted(own.parent.glob(f"{_PREFIX}*")):
        if not _ours_and_idle(folder, own, now):
            continue
        doomed = folder if folder.name.endswith(_GONE) else folder.with_name(folder.name + _GONE)
        try:
            if doomed != folder:
                folder.rename(doomed)  # fails while a running copy has files open in it
        except OSError:
            continue
        shutil.rmtree(doomed, ignore_errors=True)
        removed.append(folder.name)
    return removed
