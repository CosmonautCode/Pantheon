"""The one-file exe removes old unpacked copies of itself from %TEMP% at start: only its own,
only old ones, only ones no running copy uses. Other programs' folders are never touched."""

from __future__ import annotations

import os
import sys
import time

import pytest

from app.foundation.common_service import unpacked

HOUR = 3600


def _folder(temp, name, *, ours=True, age_s=HOUR):
    folder = temp / name
    marker = folder / unpacked.MARKER
    marker.parent.mkdir(parents=True)
    if ours:
        marker.write_bytes(b"png")
    else:
        (folder / "other.dll").write_bytes(b"x")
    old = time.time() - age_s
    os.utime(folder, (old, old))
    return folder


def test_old_pantheon_copies_are_removed_but_never_this_one_or_another_programs(tmp_path):
    own = _folder(tmp_path, "_MEI100", age_s=2 * HOUR)
    left = _folder(tmp_path, "_MEI200")
    other = _folder(tmp_path, "_MEI300", ours=False)
    fresh = _folder(tmp_path, "_MEI400", age_s=60)  # another copy may be unpacking now
    assert unpacked.clear_orphans(own) == ["_MEI200"]
    assert own.exists() and other.exists() and fresh.exists()
    assert not left.exists() and not (tmp_path / "_MEI200-old").exists()


def test_a_folder_left_half_removed_last_time_is_removed_now(tmp_path):
    own = _folder(tmp_path, "_MEI100")
    half = _folder(tmp_path, "_MEI200-old")
    assert unpacked.clear_orphans(own) == ["_MEI200-old"] and not half.exists()


@pytest.mark.skipif(sys.platform != "win32", reason="Windows refuses to rename a folder in use")
def test_a_copy_still_running_keeps_its_folder(tmp_path):
    own = _folder(tmp_path, "_MEI100")
    running = _folder(tmp_path, "_MEI200")
    with open(running / unpacked.MARKER, "rb"):
        assert unpacked.clear_orphans(own) == []
    assert running.exists()


def test_only_the_one_file_exe_clears_anything():
    assert unpacked.own_folder(None) is None
    assert unpacked.own_folder(r"C:\Pantheon\_internal") is None  # the folder build
    assert unpacked.clear_orphans(None) == []
    assert unpacked.own_folder(r"C:\Temp\_MEI12345").name == "_MEI12345"
