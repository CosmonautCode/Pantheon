"""Open the world: registry, world.db, bodies, each agent's stores, the model."""

from __future__ import annotations

from app.agent.llm_service import get_llm_manager
from app.agent.llm_service.service import Sampling
from app.config import Settings
from app.fleet.registry_service import get_registry_manager
from app.fleet.runtime_service.functions import wiring
from app.foundation.common_service import agents
from app.foundation.database_service import get_database_manager
from app.foundation.database_service.repositories import journal, relationships
from app.mind.memory_service import get_memory_manager
from app.mind.relationship_service import get_relationship_manager
from app.sim.narrator_service import get_narrator_manager
from app.sim.turn_service import get_turn_manager
from app.world.map_service import get_map_manager
from app.world.village_service import get_village_manager

__all__ = ["configure_model", "open_world"]


def configure_model(settings: Settings) -> None:
    """Prefer the configured key list; support the older individual key settings too."""
    api_keys = [key.get_secret_value() for key in settings.NVIDIA_API_KEYS]
    if not api_keys:
        registry = get_registry_manager()
        key_a = settings.NVIDIA_API_KEY.get_secret_value() if settings.NVIDIA_API_KEY else None
        key_a = key_a or registry.get_setting("nvidia_api_key")
        key_b = settings.NVIDIA_API_KEY_2.get_secret_value() if settings.NVIDIA_API_KEY_2 else None
        key_b = key_b or registry.get_setting("nvidia_api_key_2")
        api_keys = [key for key in (key_a, key_b) if key]
    get_llm_manager().configure(
        api_keys=api_keys, base_url=settings.LLM_BASE_URL, model=settings.LLM_MODEL,
        timeout=settings.LLM_TIMEOUT_SECONDS, max_retries=settings.LLM_MAX_RETRIES,
        max_concurrency=settings.LLM_MAX_CONCURRENCY, rpm=settings.LLM_RATE_LIMIT_RPM,
        first_pause=settings.LLM_BACKOFF_SECONDS,
        max_backoff=settings.LLM_MAX_BACKOFF_SECONDS,
    )  # fmt: skip
    get_memory_manager().configure(settings.EMBEDDING_MODEL, enabled=settings.USE_LOCAL_MODELS)
    get_relationship_manager().configure(
        settings.SENTIMENT_MODEL, enabled=settings.USE_LOCAL_MODELS
    )
    get_turn_manager().configure(
        sampling=Sampling(temperature=settings.TEMPERATURE, top_p=settings.TOP_P,
                          max_tokens=settings.MAX_OUTPUT_TOKENS),
        history_turns=settings.HISTORY_TURNS, regular_calls=settings.REGULAR_CALLS,
        reaction_calls=settings.REACTION_CALLS,
    )  # fmt: skip


def _open_agent(settings: Settings, profile: agents.AgentProfile, others: list[str]) -> None:
    folder = settings.agent_dir(profile.slug)
    with agents.use(profile.slug):
        get_database_manager().open_agent(folder / "agent.db")
        get_memory_manager().open(folder / "memory_store.db")
        if not journal.soul():
            journal.add_soul(f"I live in house {profile.home}. I am {profile.role}.")
        for other in others:
            if other != profile.slug:
                relationships.ensure(other)


def open_world(
    settings: Settings, map_key: str | None = None, seed: int | None = None
) -> list[str]:
    """Open everything. Returns the slugs of the villagers. Safe to call again. ``map_key``
    and ``seed`` apply to a brand-new world only."""
    registry = get_registry_manager()
    registry.open(settings.REGISTRY_PATH)
    profiles = registry.agents()
    agents.register(profiles)
    get_database_manager().open_world(settings.WORLD_PATH)
    village = get_village_manager()
    village.set_seed(seed if seed is not None else settings.WORLD_SEED)
    if map_key and village.current_round() == 0 and not village.populated():
        village.set_map_key(map_key)
    get_map_manager().select_map(village.map_key())
    added = village.populate(profiles)
    slugs = [p.slug for p in profiles]
    for profile in profiles:
        _open_agent(settings, profile, slugs)
    village.apply_ties(added)  # needs each villager's own store open
    configure_model(settings)
    wiring.wire()
    get_narrator_manager().configure_news(settings.NEWS_FEED_URL)
    return slugs
