"""The embedding matrix of each memory store, kept in memory, so recall scores in one numpy step.

Module-level state: one index per store path. Each read checks the index against the store's
newest id and its active and archived counts. New memories are appended. Any other change (an
archive, a restored save) loads the index again. Only the newest ``SCAN_LIMIT`` memories are
kept, so a long run has a fixed ceiling on memory use and recall time.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from app.mind.memory_service.functions import embeddings, store
from app.mind.memory_service.models.memory import MemoryRecord

__all__ = ["SCAN_LIMIT", "forget", "load", "reset"]

SCAN_LIMIT = 10_000  # 10,000 x 384 floats: about 15 MB per villager at the most


@dataclass
class _Index:
    signature: tuple[int, int, int]
    records: list[MemoryRecord]
    matrix: np.ndarray


_indexes: dict[Path, _Index] = {}
_lock = threading.Lock()


def _stack(records: list[MemoryRecord], width: int | None = None) -> np.ndarray:
    """One row per record. A vector of another width becomes a zero row (it scores 0)."""
    vectors = [embeddings.from_blob(r.embedding) for r in records]
    width = width or (vectors[-1].shape[0] if vectors else 0)
    rows = [v if v.shape[0] == width else np.zeros(width, np.float32) for v in vectors]
    return np.vstack(rows) if rows else np.zeros((0, width), np.float32)


def _grown(index: _Index, signature: tuple[int, int, int]) -> _Index | None:
    """The index with the new rows appended, or None if anything else changed."""
    last_id, active, archived = signature
    if archived != index.signature[2] or last_id < index.signature[0]:
        return None
    fresh = store.after(index.signature[0])
    records = (index.records + fresh)[-SCAN_LIMIT:]
    if len(records) != min(active, SCAN_LIMIT):
        return None
    added = _stack(fresh, index.matrix.shape[1] or None)
    if index.matrix.shape[0] and added.shape[1] != index.matrix.shape[1]:
        return None
    matrix = np.vstack([index.matrix, added]) if index.matrix.shape[0] else added
    return _Index(signature, records, matrix[-SCAN_LIMIT:])


def load() -> tuple[list[MemoryRecord], np.ndarray]:
    """The current agent's newest active memories, oldest first, and their matrix."""
    path = store.path()
    signature = store.signature()
    with _lock:
        index = _indexes.get(path)
        if index is not None and index.signature != signature:
            index = _grown(index, signature)
        if index is None:
            records = store.newest(SCAN_LIMIT)
            index = _Index(signature, records, _stack(records))
        _indexes[path] = index
        return index.records, index.matrix


def forget(path: Path) -> None:
    """Drop the index of one store (it was opened again, perhaps from a save)."""
    with _lock:
        _indexes.pop(Path(path), None)


def reset() -> None:
    with _lock:
        _indexes.clear()
