"""Your agents in the library (plan 18): read, write and delete their files, the built-in
agents in the same shape, and the house each agent gets on a map (shared when short)."""

from __future__ import annotations

from collections import Counter
from pathlib import Path

from pydantic import ValidationError

from app.fleet.library_service.functions import files
from app.fleet.library_service.models.agentdata import AgentData
from app.foundation.common_service.agents import AgentProfile

__all__ = [
    "HOUSE_ROOM", "as_data", "as_profile", "copy_slug", "delete", "folder", "houses", "read_all",
    "write",
]  # fmt: skip

HOUSE_ROOM = 4  # agents who can share one house


def folder(root: Path) -> Path:
    return root / "agents"


def as_data(profile: AgentProfile, builtin: bool) -> AgentData:
    return AgentData(
        slug=profile.slug, name=profile.name, role=profile.role, colour=profile.colour,
        temperament=profile.temperament, skills=dict(profile.skills), persona=profile.persona,
        model=profile.model, home=profile.home, workplace=profile.workplace, builtin=builtin,
        ambition=profile.ambition,
    )  # fmt: skip


def as_profile(data: AgentData) -> AgentProfile:
    return AgentProfile(
        slug=data.slug, name=data.name, role=data.role, home=data.home, colour=data.colour,
        persona=data.persona, temperament=data.temperament, skills=dict(data.skills),
        model=data.model or None, workplace=data.workplace,
        ambition=data.ambition.model_dump() if data.ambition else None,
    )  # fmt: skip


def read_all(root: Path) -> list[AgentData]:
    found = []
    for raw in files.read_all(folder(root)):
        try:
            found.append(AgentData.model_validate({**raw, "builtin": False}))
        except ValidationError as err:
            files.log.warning("skipping agent %s: %s", raw.get("slug"), err)
    return found


def write(root: Path, data: AgentData) -> None:
    files.write(folder(root), data.slug, data.model_dump(mode="json"))


def delete(root: Path, slug: str) -> bool:
    return files.remove(folder(root), slug)


def copy_slug(name: str, taken: set[str]) -> str:
    base = files.slug(name, "_")
    return files.unique(base if base[0].isalpha() else f"a_{base}", taken, "_")


def houses(wanted: dict[str, int], count: int) -> dict[str, int]:
    """Each agent's house on a map with ``count`` houses. An agent keeps their house if it
    exists; anyone else (house 0, or a number past the last) moves into the emptiest house,
    up to ``HOUSE_ROOM`` each, and after that the emptiest house at all."""
    found = {slug: home for slug, home in wanted.items() if 1 <= home <= count}
    taken = Counter(found.values())
    for slug, _ in sorted(wanted.items(), key=lambda kv: kv[1]):
        if slug in found:
            continue
        home = min(range(1, count + 1), key=lambda h: (taken[h] >= HOUSE_ROOM, taken[h], h))
        found[slug] = home
        taken[home] += 1
    return found
