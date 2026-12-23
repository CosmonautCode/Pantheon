"""What A2A adds to a turn's view: gate flags and to-do lines."""

from __future__ import annotations

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import TurnRun
from app.foundation.database_service.repositories import commitments, groups, offers, social_links
from app.sim.a2a_service.functions import goods, jobs, loans, promises, speech

__all__ = ["flags", "todo"]


def flags(run: TurnRun) -> set[str]:
    me = run.slug
    found = set()
    waiting = offers.open_for(me)
    if any(o["to_slug"] == me for o in waiting) or (waiting and run.place == "market"):
        found.add("offer_waiting")
    if any(c["partner"] == me for c in social_links.conversations_of(me, ("asked",))):
        found.add("conversation_asked")
    if social_links.conversations_of(me, ("active",)):
        found.add("in_conversation")
    if any(p["to_slug"] == me for p in commitments.involving("promises", me, ("open",))):
        found.add("promised_to")
    if groups.of(me):
        found.add("group_member")
    if speech.company(me, run.place):
        found.add("company")  # someone to see an emote
    if groups.of(me, "invited"):
        found.add("group_invited")
    for job in commitments.involving("jobs", me, ("open", "taken", "done")):
        if job["poster"] == me and job["status"] in ("taken", "done"):
            found.add("job_posted")
        if job["taker"] == me and job["status"] == "taken":
            found.add("job_taken")
    if loans.can_ask(me):
        found.add("short_of_money")
    for loan in commitments.involving("loans", me, ("offered", "open")):
        if loan["borrower"] == me:
            found.add("loan_offered" if loan["status"] == "offered" else "in_debt")
    return found


def todo(slug: str) -> list[str]:
    lines = promises.todo_lines(slug) + loans.todo_lines(slug)
    for o in offers.open_for(slug):
        if o["to_slug"] == slug:
            who = agents.name_of(o["from_slug"]).split()[0]
            lines.append(
                f"Offer #{o['id']} from {who}: gives {goods.describe(o['give'])}, wants "
                f"{goods.describe(o['want'])} (accept or decline)"
            )
    public = jobs.open_public()[:3]
    if public:
        listed = "; ".join(f"#{j['id']} {j['task']} (€{j['reward']})" for j in public)
        lines.append(f"Public jobs on the Square board, paid by the Treasury: {listed}.")
    for q in social_links.open_questions(slug)[-3:]:
        lines.append(f"{agents.name_of(q['from_slug']).split()[0]} asked you: {q['text']}")
    return lines
