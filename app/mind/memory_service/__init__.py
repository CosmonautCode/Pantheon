"""Long-term memory with embeddings and provenance (from HyenaBot)."""

from app.mind.memory_service.service import MemoryManager

__all__ = ["MemoryManager", "get_memory_manager"]

_manager = MemoryManager()


def get_memory_manager() -> MemoryManager:
    return _manager
