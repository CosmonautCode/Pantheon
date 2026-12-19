"""The user message that opens each kind of turn."""

from __future__ import annotations

from app.foundation.common_service import village_time

__all__ = ["opening"]


def opening(kind: str, round_no: int, trigger: list[dict], danger: str | None = None) -> str:
    """``danger``: a zombie is at their place (doc 35). Nothing else is asked of them then."""
    when = village_time.label(round_no)
    if danger:
        return (
            f"{when}. {danger}\nAct on it NOW, with your first action. If you run home, board it "
            "up in the same turn. Then call end_turn."
        )
    if kind == "reaction" and trigger:
        what = " ".join(e["text"] for e in trigger if e.get("text"))
        return (
            f"{when}. Just now: {what}\nYou may respond with at most two actions (for example "
            "say_to back), or do nothing. Then call end_turn."
        )
    if kind in ("event_leader", "event_attendee"):
        frame = " ".join(e["text"] for e in trigger if e.get("text"))
        if trigger and trigger[0].get("role"):  # an occasion says what it asks of each (plan 39)
            role = trigger[0]["role"]
        elif kind == "event_leader":
            role = "You lead it: open it, speak to everyone, keep it going"
        else:
            role = "You are a guest: join in with a line or two"
        return f"{when}. {frame} {role}. Then call end_turn."
    if kind == "conversation":
        frame = " ".join(e["text"] for e in trigger if e.get("text"))
        return (
            f"{when}. {frame} Say your next line with say_to (one line), or end_conversation "
            "if you are done. Then call end_turn."
        )
    return (
        f"{when}. It is your turn for this hour. Look at your situation, decide what you want, "
        "and act with tools. Talk to people with say_to; walking, eating and working take "
        "time. Finish with end_turn."
    )
