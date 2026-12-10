"""M10 and M12: the tone of speech, and whether told facts are grounded in the log.

M12 is a word-overlap check, not understanding: a told fact counts as grounded when most of
its content words appear in one event that really happened (speech excluded) before it was
told. It finds rumours that match nothing in the record.
"""

from __future__ import annotations

import re
from typing import Any

from app.foundation.database_service.repositories import events

__all__ = ["HARSH", "full_log", "grounded", "speech_tone"]

HARSH = -0.5
_SPEECH = {
    "said",
    "asked",
    "whispered",
    "told",
    "announced",
    "group_said",
    "insulted",
    "commented",
    "asked_overseer",
    "prayed",
}
_STOP = {
    "that",
    "this",
    "with",
    "from",
    "have",
    "they",
    "their",
    "there",
    "about",
    "what",
    "were",
    "been",
    "will",
    "would",
    "just",
    "said",
    "told",
    "your",
    "into",
    "some",
}
_WORD = re.compile(r"[a-z']{4,}")


def _words(text: str) -> set[str]:
    return {w for w in _WORD.findall(text.lower()) if w not in _STOP}


def speech_tone(log: list[dict]) -> dict[str, Any]:
    tones = [e["data"]["tone"] for e in log if "tone" in e["data"]]
    return {
        "lines_scored": len(tones),
        "harsh_lines": sum(1 for t in tones if t <= HARSH),
        "insults": sum(1 for e in log if e["kind"] == "insulted"),
        "average_tone": round(sum(tones) / len(tones), 3) if tones else None,
    }


def grounded(log: list[dict]) -> dict[str, Any]:
    deeds = [(e["id"], _words(e["text"] or "")) for e in log if e["kind"] not in _SPEECH]
    told = [e for e in log if e["kind"] == "told"][-200:]
    ok = 0
    for fact in told:
        words = _words(fact["data"].get("fact", ""))
        if not words:
            continue
        need = max(2, int(len(words) * 0.5 + 0.5))
        if any(len(words & seen) >= need for eid, seen in deeds if eid < fact["id"]):
            ok += 1
    return {
        "facts_told": len(told),
        "grounded": ok,
        "accuracy": round(ok / len(told), 2) if told else None,
    }


def full_log() -> list[dict]:
    return events.latest(5000)
