"""Facade of the memory domain."""

from __future__ import annotations

from pathlib import Path

from app.foundation.common_service.models.tools import ToolDef
from app.mind.memory_service.errors import MemoryStoreNotConfigured
from app.mind.memory_service.functions import embeddings as memory_embeddings
from app.mind.memory_service.functions import recall as memory_recall
from app.mind.memory_service.functions import store as memory_store
from app.mind.memory_service.functions import tools as memory_tools
from app.mind.memory_service.functions import vectors as memory_vectors
from app.mind.memory_service.models import MemoryRecord

__all__ = ["MemoryManager", "MemoryRecord", "MemoryStoreNotConfigured"]


class MemoryManager:
    """Long-term memory of the current agent; stateless."""

    def configure(self, model_name: str, *, enabled: bool) -> None:
        memory_embeddings.configure(model_name, enabled=enabled)

    def open(self, path: Path) -> None:
        memory_store.configure(path)
        memory_vectors.forget(path)

    async def remember(self, content: str, **provenance: object) -> int:
        return await memory_recall.remember(content, **provenance)

    async def recall(self, query: str, limit: int, now_round: int) -> list[MemoryRecord]:
        return await memory_recall.recall(query, limit, now_round)

    def describe(self, record: MemoryRecord) -> str:
        return memory_recall.describe(record)

    def all(self) -> list[MemoryRecord]:
        return memory_store.all_memories()

    def count(self) -> int:
        return memory_store.count()

    def archive(self, memory_ids: list[int]) -> int:
        return memory_store.archive(memory_ids)

    def tools(self) -> tuple[ToolDef, ...]:
        return memory_tools.TOOLS
