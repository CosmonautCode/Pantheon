"""The Esc menu over a running simulation: fast presses never stack menus."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_fast_escape_presses_leave_one_menu_and_the_clock_in_step():
    driver = ROOT / "tests" / "js" / "escmenu.mjs"
    menu = ROOT / "app" / "web" / "viewer" / "escmenu.js"
    out = subprocess.run(
        ["node", str(driver), str(menu)], capture_output=True, text=True, timeout=60, check=False
    )
    assert out.returncode == 0, out.stderr
    found = json.loads(out.stdout.strip().splitlines()[-1])
    assert found["closedOk"] and found["openOk"], found
