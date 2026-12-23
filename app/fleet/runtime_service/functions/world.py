"""Open the world: registry, world.db, bodies, each agent's stores, the model."""

from __future__ import annotations

from app.agent.llm_service import get_llm_manager
from app.agent.llm_service.service import Sampling
from app.config import Settings
from app.fleet.registry_service import get_registry_manager
from app.fleet.runtime_service.functions import ai, cast, numbers, wiring
from app.foundation.app_settings_service import get_app_settings_manager
from app.foundation.common_service import agents
from app.foundation.database_service import get_database_manager
from app.foundation.database_service.repositories import journal, relationships
from app.mind.memory_service import get_memory_manager
from app.mind.relationship_service import get_relationship_manager
from app.sim.turn_service import get_turn_manager
from app.world.animal_service import get_animal_manager
from app.world.governance_service import get_governance_manager
from app.world.map_service import get_map_manager
from app.world.village_service import get_village_manager
from app.world.work_service import get_work_manager

__all__ = ["configure_model", "open_agent", "open_world"]


def _pick(settings: Settings, field: str, saved: object) -> object:
    """A value set in the environment (``.env``) wins; otherwise the app's saved setting."""
    return getattr(settings, field) if field in settings.model_fields_set else saved


def configure_model(settings: Settings) -> None:
    """Keys: for NVIDIA the environment, else the encrypted keys in ``app.db``, else the older
    registry keys. Another online provider (plan 41): its keys in ``app.db``. Pacing and model:
    the environment if set there, else ``app.db``."""
    app = get_app_settings_manager()
    app.open(settings.APP_PATH)
    saved = app.values()
    nvidia = saved["llm_provider"] == "nvidia"
    env_keys = [key.get_secret_value() for key in settings.NVIDIA_API_KEYS] if nvidia else []
    api_keys = env_keys or app.api_keys()
    if not api_keys and nvidia:
        registry = get_registry_manager()
        # The older registry keys exist only once a simulation is open; a first start has none.
        old = registry.get_setting if registry.is_open() else (lambda key: None)
        key_a = settings.NVIDIA_API_KEY.get_secret_value() if settings.NVIDIA_API_KEY else None
        key_a = key_a or old("nvidia_api_key")
        key_b = settings.NVIDIA_API_KEY_2.get_secret_value() if settings.NVIDIA_API_KEY_2 else None
        key_b = key_b or old("nvidia_api_key_2")
        api_keys = [key for key in (key_a, key_b) if key]
    get_llm_manager().configure(
        api_keys=api_keys,
        base_url=_pick(settings, "LLM_BASE_URL", saved["llm_base_url"]) if nvidia
        else saved["llm_base_url"],
        model=_pick(settings, "LLM_MODEL", saved["llm_model"]) if nvidia else saved["llm_model"],
        timeout=_pick(settings, "LLM_TIMEOUT_SECONDS", saved["llm_timeout_seconds"]),
        max_retries=settings.LLM_MAX_RETRIES,
        max_concurrency=_pick(settings, "LLM_MAX_CONCURRENCY", saved["llm_concurrency"]),
        rpm=_pick(settings, "LLM_RATE_LIMIT_RPM", saved["llm_rpm"]),
        first_pause=_pick(settings, "LLM_BACKOFF_SECONDS", saved["llm_backoff_seconds"]),
        max_backoff=_pick(settings, "LLM_MAX_BACKOFF_SECONDS", saved["llm_max_backoff_seconds"]),
        preset=saved["llm_provider"],
    )
    ai.apply()  # the provider (NVIDIA, local or Hybrid) and the local engine (plan 28)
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


def open_agent(settings: Settings, profile: agents.AgentProfile, others: list[str]) -> None:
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
    numbers.pin(village.populated())  # doc 34: older saves keep the numbers they played with
    village.set_seed(seed if seed is not None else settings.WORLD_SEED)
    if map_key and village.current_round() == 0 and not village.populated():
        village.set_map_key(map_key)
    cast.load_map(settings)  # the simulation's own copy of its map (plan 18)
    get_map_manager().select_map(village.map_key())
    added = village.populate(profiles)
    village.name_houses()  # after the map is chosen and everyone is home
    slugs = [p.slug for p in profiles]
    for profile in profiles:
        open_agent(settings, profile, slugs)
    village.apply_ties(added)  # needs each villager's own store open
    # Plan 37: jobs before the government, so the founding notice can rely on them.
    get_work_manager().seed_jobs(village.current_round())
    # Now, not at the first hour: a new world is paused, and its government must already show.
    get_governance_manager().found(village.current_round())
    get_animal_manager().settle(village.current_round())  # plan 39: on the map while paused
    get_map_manager().begin_snow(village.current_round())  # plan 39: a winter start lies white
    configure_model(settings)
    wiring.wire()
    return slugs
