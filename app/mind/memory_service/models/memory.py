"""One long-term memory with its provenance (HyenaBot's record plus the village fields)."""

from __future__ import annotations

from pydantic import BaseModel

__all__ = ["MemoryRecord"]


class MemoryRecord(BaseModel):
    id: int
    content: str
    embedding: bytes
    round: int = 0
    kind: str = "memory"  # memory, told, summary, seen
    source_agent: str | None = None  # who told it; None when the agent saw or thought it
    chain: str | None = None  # "Tilly < Bram": who passed it on, newest first
    about: str | None = None  # the agent it is about, if any
    confidence: float = 1.0
    secret: bool = False
    archived: bool = False
