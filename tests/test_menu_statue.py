"""The main menu backdrop draws the marble figure in ASCII, the view turns as time passes, the
camera's shots include a close-up of her head, and it never goes round behind her."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
MENU = ROOT / "app" / "web" / "menu"
DRIVER = """
globalThis.window = globalThis;
const fs = require("fs");
eval(fs.readFileSync(process.argv[1] + "/statue_model.js", "utf8"));
eval(fs.readFileSync(process.argv[1] + "/statue.js", "utf8"));
const frame = (t) => window.Statue.render(120, 50, t, 8, 16, 0.5);
const cells = (g) => g.flatMap((r) => Array.from(r)); // rows are typed arrays
const count = (g, level) => cells(g).filter((k) => k >= level).length;
const a = frame(2), b = frame(12);
const head = window.StatueModel.HEAD, loop = window.Statue.LOOP;
const cams = Array.from({ length: 400 }, (_, k) => window.Statue.camera((k * loop) / 400).cam);
const gap = (c) => Math.hypot(c[0] - head[0], c[1] - head[1], c[2] - head[2]);
console.log(JSON.stringify({
  brightA: count(a, 5), brightB: count(b, 5),
  middleLit: count(a.slice(10, 40).map((r) => r.slice(40, 80)), 3),
  same: a.every((r, j) => r.every((k, i) => k === b[j][i])),
  nearestHead: Math.min(...cams.map(gap)),
  backmost: Math.min(...cams.map((c) => c[2])),
}));
"""

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")


def _run() -> dict:
    out = subprocess.run(
        ["node", "-e", DRIVER, str(MENU)], capture_output=True, text=True, timeout=60,
        check=False,
    )  # fmt: skip
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout.strip().splitlines()[-1])


def test_the_backdrop_draws_a_lit_figure_in_the_middle_of_the_frame():
    found = _run()
    assert found["middleLit"] > 100
    assert found["brightA"] > 20 and found["brightB"] > 20


def test_the_camera_moves_so_frames_differ_over_time():
    assert _run()["same"] is False


def test_one_shot_is_a_close_up_of_her_head():
    assert _run()["nearestHead"] < 1.0


def test_the_camera_never_goes_round_behind_her():
    assert _run()["backmost"] > 0
