"""Save and recall memories with provenance (doc 07).

Ranking: similarity, weighted by confidence (a claim from someone distrusted ranks lower) and
a small bonus for recent rounds. Lines show where a memory came from.
"""

from __future__ import annotations

import asyncio

import numpy as np

from app.foundation.common_service import agents
from app.mind.memory_service.functions import embeddings, store, vectors
from app.mind.memory_service.models.memory import MemoryRecord

__all__ = ["describe", "recall", "remember"]

_RECENT_ROUNDS = 48


def _remember_sync(content: str, **provenance: object) -> int:
    return store.add(content, embeddings.to_blob(embeddings.embed(content)), **provenance)


async def remember(content: str, **provenance: object) -> int:
    return await asyncio.to_thread(_remember_sync, content.strip(), **provenance)


def describe(record: MemoryRecord) -> str:
    """One line for the prompt, with provenance when the memory was told."""
    text = record.content
    if record.kind == "told" and record.source_agent:
        chain = f" (via {record.chain})" if record.chain else ""
        hedge = "a claim by" if record.confidence < 0.4 else "told by"
        text = f"{text} [{hedge} {agents.name_of(record.source_agent)}{chain}]"
    if record.secret:
        text += " [secret]"
    return text


def _recall_sync(query: str, limit: int, now_round: int) -> list[MemoryRecord]:
    records, matrix = vectors.load()
    if not records:
        return []
    vector = embeddings.embed(query)
    if matrix.shape[1] != vector.shape[0]:
        return []  # stored with another embedding model: no similarity (as before)
    similar = matrix @ vector
    keep = np.flatnonzero(similar > 0)
    scored = []
    for i in keep:
        record = records[i]
        score = float(similar[i]) * (0.5 + 0.5 * record.confidence)
        if now_round - record.round <= _RECENT_ROUNDS:
            score += 0.05
        scored.append((score, record.id, record))
    scored.sort(key=lambda item: (item[0], item[1]), reverse=True)
    return [record for _, _, record in scored[:limit]]


async def recall(query: str, limit: int = 6, now_round: int = 0) -> list[MemoryRecord]:
    return await asyncio.to_thread(_recall_sync, query, limit, now_round)
