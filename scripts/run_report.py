"""How a run went, from its save, without changing it (plan 39): refused actions by reason, where
people talk, which tools nobody used, real time per village hour, and what fills the save.

    uv run python -m scripts.run_report app/data/simulations/<id> [--from-hour N]

``--from-hour``: leave out earlier hours, to compare a run before and after an update.
"""

from __future__ import annotations

import argparse
import re
import sqlite3
import statistics
from collections import Counter
from collections.abc import Iterator
from contextlib import closing
from pathlib import Path

__all__ = ["REASONS", "main", "reason_of", "report"]

REASONS = (  # (name, what the refusal says)
    ("the hour is too short", r"minutes and only"),
    ("the person is not here", r"is not here"),
    ("called after the turn ended", r"already ended your turn"),
    ("no actions left", r"no actions left"),
    ("already there", r"already here"),
    ("left the place", r"left the place where it works"),
    ("the place is closed", r"closed now"),
    ("enough to one person", r"done enough to"),
    ("hands are full", r"hands are full"),
    ("not enough of it", r"There is not enough"),
)
_TALK = ("said", "asked", "whispered", "told")


def reason_of(text: str) -> str:
    return next((name for name, words in REASONS if re.search(words, text)), "other")


def _rows(path: Path, sql: str, *args: object) -> list[tuple]:
    with closing(sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)) as conn:
        return conn.execute(sql, args).fetchall()


def _calls(save: Path, start: int) -> Iterator[tuple[str, int, str]]:
    for path in sorted(save.glob("agents/*/agent.db")):
        sql = "SELECT name, refused, result FROM tool_calls WHERE round >= ?"
        yield from _rows(path, sql, start)


def _share(part: float, whole: float) -> str:
    return f"{100 * part / whole:.0f}%" if whole else "-"


def report(save: Path, start: int = 0) -> dict:
    """The figures of one save, from hour ``start`` on."""
    used, reasons, texts = Counter(), Counter(), Counter()
    refused = 0
    for name, no, result in _calls(save, start):
        used[name] += 1
        if no:
            refused += 1
            reason = reason_of(result or "")
            reasons[reason] += 1
            if reason == "other":
                texts[(name, re.sub(r"\d+", "#", result or "")[:90])] += 1
    world = save / "world.db"
    hours = _rows(world, "SELECT round, MIN(at_ms) FROM events WHERE round >= ? GROUP BY round "
                         "ORDER BY round", start)  # fmt: skip
    gaps = [(b[1] - a[1]) / 60000 for a, b in zip(hours, hours[1:], strict=False)]
    marks = ", ".join("?" for _ in _TALK)
    sql = (f"SELECT COALESCE(place, '?'), COUNT(*) FROM events WHERE round >= ? AND kind IN "
           f"({marks}) GROUP BY 1")  # fmt: skip
    talk = Counter(dict(_rows(world, sql, start, *_TALK)))
    return {
        "hours": len(hours), "calls": sum(used.values()), "refused": refused,
        "reasons": reasons, "other": texts, "used": used, "talk": talk,
        "minutes_per_hour": statistics.median(gaps) if gaps else None,
        "megabytes": sum(f.stat().st_size for f in save.rglob("*") if f.is_file()) / 1e6,
    }  # fmt: skip


def show(found: dict) -> str:
    calls, refused = found["calls"], found["refused"]
    speed = found["minutes_per_hour"]
    lines = [
        f"{found['hours']} village hours, {calls} actions, {found['megabytes']:.0f} MB",
        f"Real time per village hour (median): {speed:.1f} min" if speed else "No timing yet",
        f"Refused: {refused} ({_share(refused, calls)})",
        *(f"  {n:5d}  {_share(n, refused):>4}  {name}"
          for name, n in found["reasons"].most_common()),
        "Other refusals, the most common:",
        *(f"  {n:5d}  {tool}: {text}" for (tool, text), n in found["other"].most_common(12)),
        "Talk by place:",
        *(f"  {n:5d}  {_share(n, found['talk'].total()):>4}  {place}"
          for place, n in found["talk"].most_common(6)),
        f"Different tools used: {len(found['used'])}",
        "  " + ", ".join(f"{name} {n}" for name, n in found["used"].most_common(12)),
    ]  # fmt: skip
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("save", type=Path)
    parser.add_argument("--from-hour", type=int, default=0)
    args = parser.parse_args()
    if not (args.save / "world.db").is_file():
        parser.error(f"{args.save} holds no world.db")
    print(show(report(args.save, args.from_hour)))


if __name__ == "__main__":
    main()
