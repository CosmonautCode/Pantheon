"""Steps 2 to 4: what the agent perceives this turn, as gates and as prompt text."""

from __future__ import annotations

from collections import Counter

from app.agent.tool_service import get_tool_manager
from app.foundation.common_service import agents, village_time
from app.foundation.common_service.models.tools import FREE_REFUSALS, TurnRun, TurnView
from app.foundation.database_service.models import Body
from app.foundation.database_service.repositories import bodies, items, observations, turns
from app.mind.relationship_service import get_relationship_manager
from app.sim.turn_service.functions import extras, facts, recall
from app.sim.turn_service.functions.perceive import TO_ME
from app.sim.turn_service.models.turn import Prepared
from app.world.disaster_service import get_disaster_manager
from app.world.map_service import get_map_manager
from app.world.needs_service import get_needs_manager
from app.world.village_service import get_village_manager
from app.world.work_service import get_work_manager

__all__ = ["gates", "prepare", "recently", "where_text"]


def _flags(body: Body, run: TurnRun) -> set[str]:
    flags = {f"skill:{name}" for name, level in body.skills.items() if level >= 1}
    if body.place == body.home_place:
        flags.add("at_own_home")
    return flags | extras.flags(run)


def _people_here(me: Body) -> tuple[list[str], set[str]]:
    lines, slugs = [], set()
    relations = get_relationship_manager()
    standing = relations.all_standing()
    for body in bodies.at_place(me.place):
        if body.slug == me.slug:
            continue
        slugs.add(body.slug)
        if body.status == "zombie":
            lines.append(f"- {body.name}: A ZOMBIE now. Talking to it is useless.")
            continue
        state = "" if body.status == "awake" else f" ({body.status})"
        doing = f", {body.intention}" if body.intention and body.status == "awake" else ""
        known = relations.repute_words(me.slug, body.slug)  # plan 39: what they are known for
        rep = f" [standing {standing.get(body.slug, 50)}{', ' + known if known else ''}]"
        lines.append(f"- {body.name}, {body.role}{rep}{state}{doing}")
    for dead in bodies.dead_at(me.place):  # doc 24: the dead lie here until they are buried
        lines.append(f"- The body of {dead.name} lies here. Nobody has buried it yet.")
    return lines, slugs


def _elsewhere(me: Body) -> str:
    maps = get_map_manager()
    others = [b for b in bodies.all_bodies() if b.slug != me.slug and b.status == "awake"]
    counts = Counter(b.place for b in others if b.place != me.place)
    parts = []
    for place, n in counts.most_common(6):
        p = maps.place(place)
        parts.append(f"{n} at {p.name if p else place}")
    return "Elsewhere right now: " + (", ".join(parts) or "nobody awake") + "."


def _where(me: Body, run: TurnRun, weather: str, closed: str | None) -> str:
    maps = get_map_manager()
    place = maps.place(me.place)
    night = "night" if village_time.is_night(run.round) else "day"
    danger = get_disaster_manager().danger(me.slug)  # a zombie is here: before all else
    lines = [danger] if danger else []
    season = f"{found}. " if (found := maps.describe_season(run.round)) else ""
    lines += [
        f"{village_time.label(run.round)} ({night}). {season}Weather: "
        f"{maps.describe_weather(weather)}.",
        f"You are at {place.name if place else me.place}: {place.blurb if place else ''}.",
    ]
    days = maps.forecast(get_village_manager().seed(), run.round, 2)
    lines.append("Forecast: " + ", ".join(
        f"{'tomorrow' if d == 1 else 'the day after'} {maps.describe_weather(k).split(' (')[0]}"
        for d, k in days) + ".")  # fmt: skip
    lines.append(facts.facts(me))
    for extra in (recall.today(run.round), recall.already_said(me.slug, run.round)):
        if extra:
            lines.append(extra)
    if closed:
        lines.append(closed)
    if place and place.kind != "home":
        lines.append(get_village_manager().describe_condition(place.key, place.name))
    lines += get_disaster_manager().seen(me.place, me.slug)  # doc 35: responders, zombies
    if me.place_since is not None and run.round - me.place_since >= 2:
        lines.append(f"You have been here {run.round - me.place_since} hours.")
    lines.append(_elsewhere(me))
    people, _ = _people_here(me)
    lines += ["Here with you:", *people] if people else ["Nobody else is here."]
    lines.append(get_needs_manager().describe(me))
    carried = Counter(item["kind"] for item in items.held(me.slug))
    held = ", ".join(f"{n} {k}" if n > 1 else k for k, n in carried.items())
    lines.append(f"You carry: {held or 'nothing'}.")
    if run.kind == "regular":
        lines.append(get_work_manager().describe_skills(me))  # doc 36
    return "\n".join(lines)


WHISPERS, WHISPER_CHARS = 3, 300  # the Overseer's thoughts kept in one turn, and their length


def _few_whispers(unseen: list[dict]) -> tuple[list[dict], int]:
    """Only the newest few of the Overseer's thoughts, so many of them cannot fill the model's
    context (the user's report of 2026-12-23). Returns the rest, and how many were left out."""
    thoughts = [o for o in unseen if o["kind"] == "overseer_thought"]
    dropped = {o["id"] for o in thoughts[:-WHISPERS]}
    return [o for o in unseen if o["id"] not in dropped], len(dropped)


def recently(unseen: list[dict]) -> list[str]:
    maps = get_map_manager()
    unseen, dropped = _few_whispers(unseen)
    lines = [f"({dropped} older thoughts came to you and have faded.)"] if dropped else []
    for obs in unseen:
        place = maps.place(obs["place"]) if obs["place"] else None
        at = f" at {place.name}" if place else ""
        text = obs["text"]
        if obs["kind"] == "overseer_thought" and len(text) > WHISPER_CHARS:
            text = text[:WHISPER_CHARS].rsplit(" ", 1)[0] + "..."
        lines.append(f"{village_time.label(obs['round'])}{at}: {text}")
    return lines


def _tools_text(defs: list, run: TurnRun) -> str:
    place_tools = sorted(d.name for d in defs if d.tier == "place")
    situational = sorted(d.name for d in defs if d.tier == "situational")
    lines = [
        f"Actions left this turn: {run.calls_left}. Village minutes left: {run.minutes_left}. "
        f"An action the world refuses costs nothing, {FREE_REFUSALS} times a turn."
    ]
    if place_tools:
        lines.append("Here you can also: " + ", ".join(place_tools) + ".")
    if situational:
        lines.append("Right now you can also: " + ", ".join(situational) + ".")
    return "\n".join(lines)


def _stuck(me: Body) -> str | None:
    """The same intention three turns running: say so, so the agent acts or changes plan."""
    last = [t["intention"] for t in turns.recent(4) if t["kind"] == "regular" and t["intention"]]
    if len(last) >= 3 and len(set(last[:3])) == 1:
        return (f'You have meant to "{last[0]}" for three hours now. Do it this turn, or '
                "choose something else.")  # fmt: skip
    return None


def _closed(me: Body, run: TurnRun) -> tuple[str, str | None]:
    weather = get_map_manager().weather(get_village_manager().seed(), run.round)
    run.shut = extras.closed_places()  # a move during the turn checks its new place by these
    closed = get_map_manager().closed_reason(me.place, run.round, weather, run.shut)
    run.place_open = closed is None
    return weather, closed


def _gates(me: Body, run: TurnRun, closed: str | None) -> TurnView:
    return TurnView(
        slug=run.slug, round=run.round, kind=run.kind, place=me.place,
        place_open=closed is None, status=me.status, flags=frozenset(_flags(me, run)),
        banned=frozenset(extras.banned(run.slug)),
    )  # fmt: skip


def _me(slug: str) -> Body:
    me = bodies.get(slug)
    if me is None:
        raise KeyError(slug)
    return me


def gates(run: TurnRun) -> TurnView:
    """What the tool gates need now. Run as ``run.slug`` (``agents.use``)."""
    me = _me(run.slug)
    return _gates(me, run, _closed(me, run)[1])


def where_text(run: TurnRun) -> str:
    """The "where you are" lines the model reads: time, place, people, needs, backpack."""
    me = _me(run.slug)
    return _where(me, run, *_closed(me, run))


def prepare(run: TurnRun, trigger: list[dict]) -> Prepared:
    me = _me(run.slug)
    weather, closed = _closed(me, run)
    view = _gates(me, run, closed)
    unseen = observations.unseen()
    who_slugs = {o["source"] for o in unseen if o["kind"] == TO_ME and o["source"]}
    who_slugs |= {e["actor"] for e in trigger if e.get("actor")}
    who_slugs &= set(agents.slugs()) - {run.slug}  # nobody is described to themselves
    rel = get_relationship_manager()
    who = "\n".join(rel.describe(s, full=True) for s in sorted(who_slugs)) or None
    defs = get_tool_manager().defs_for(view)
    seen_lines = recently(unseen)
    nudge = _stuck(me)
    if nudge:
        seen_lines.append(nudge)
    query = " ".join([*(o["text"] for o in unseen[-5:]), me.intention or "", me.place])
    return Prepared(
        view=view, where=_where(me, run, weather, closed), who=who, who_slugs=who_slugs,
        recently=seen_lines, last_observation_id=unseen[-1]["id"] if unseen else None,
        tools_text=_tools_text(defs, run), todo=extras.todo(run.slug), laws=extras.laws(),
        query=query,
    )  # fmt: skip
