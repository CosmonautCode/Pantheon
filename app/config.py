"""Start-up settings. One ``Settings`` class, read from the environment and ``.env``.

Behaviour that changes while the world runs (speed, pause) lives in ``registry.db``.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import AliasChoices, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

__all__ = ["APP_DIR", "APP_VERSION", "Settings", "get_settings"]

APP_DIR = Path(__file__).resolve().parent
# The version on the main menu. Each feature branch merged into main is a new major version
# (CHANGELOG.md).
APP_VERSION = "Alpha 3.0.0"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="PANTHEON_", extra="ignore")

    NVIDIA_API_KEYS: list[SecretStr] = Field(
        default_factory=list,
        validation_alias=AliasChoices("PANTHEON_NVIDIA_API_KEYS", "NVIDIA_API_KEYS"),
    )
    NVIDIA_API_KEY: SecretStr | None = Field(
        default=None, validation_alias=AliasChoices("PANTHEON_NVIDIA_API_KEY", "NVIDIA_API_KEY")
    )
    NVIDIA_API_KEY_2: SecretStr | None = Field(
        default=None,
        validation_alias=AliasChoices("PANTHEON_NVIDIA_API_KEY_2", "NVIDIA_API_KEY_2"),
    )
    LLM_BASE_URL: str = "https://integrate.api.nvidia.com/v1"
    LLM_MODEL: str = "nvidia/nemotron-3-ultra-550b-a55b"
    LLM_TIMEOUT_SECONDS: float = 180.0
    LLM_MAX_RETRIES: int = 2
    LLM_MAX_CONCURRENCY: int = 4
    LLM_RATE_LIMIT_RPM: int = 30  # Per NVIDIA key
    LLM_BACKOFF_SECONDS: float = 20.0  # First 429 backoff per key
    LLM_MAX_BACKOFF_SECONDS: float = 40.0  # Cap on exponential backoff per key
    TEMPERATURE: float = 0.9
    TOP_P: float = 0.95
    MAX_OUTPUT_TOKENS: int = 4096
    HISTORY_TURNS: int = 1  # earlier turns replayed to the model

    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    SENTIMENT_MODEL: str = "cardiffnlp/twitter-roberta-base-sentiment-latest"
    USE_LOCAL_MODELS: bool = True  # embeddings and sentiment; off in tests

    WORLD_SEED: int = 7
    SECONDS_PER_ROUND: float = 240.0  # D8: one village hour per 4 real minutes
    AUTOSTART: bool = False  # start the clock at boot; otherwise press play on the Viewer
    REGULAR_CALLS: int = 10
    REACTION_CALLS: int = 2
    CONVERSATION_EXCHANGES: int = 8

    WEB_HOST: str = "127.0.0.1"
    WEB_PORT: int = 8090
    READ_ONLY: bool = False  # serve a read-only UI; mutating /api/* returns 403
    LOG_LEVEL: str = "INFO"
    DATA_DIR: Path = APP_DIR / "data"
    # Plan 16: an open simulation's settings point DATA_DIR at its own folder; the app's own
    # data (app.db, the simulations folder) stays here.
    APP_DATA_DIR: Path | None = None

    @property
    def REGISTRY_PATH(self) -> Path:
        return self.DATA_DIR / "registry.db"

    @property
    def APP_PATH(self) -> Path:
        """The app's own settings (plan 16): model, keys, pacing, sharing."""
        return (self.APP_DATA_DIR or self.DATA_DIR) / "app.db"

    @property
    def SIMS_DIR(self) -> Path:
        """Every simulation, one folder each (plan 16)."""
        return (self.APP_DATA_DIR or self.DATA_DIR) / "simulations"

    @property
    def LIBRARY_DIR(self) -> Path:
        """Maps and agents made in the editors (plan 18): one JSON file each."""
        return (self.APP_DATA_DIR or self.DATA_DIR) / "library"

    @property
    def WORLD_PATH(self) -> Path:
        return self.DATA_DIR / "world.db"

    def agent_dir(self, slug: str) -> Path:
        return self.DATA_DIR / "agents" / slug


@lru_cache
def get_settings() -> Settings:
    return Settings()
