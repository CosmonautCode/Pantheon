"""Memory recall over a long run: one in-memory matrix per villager scores every memory at
once, follows new and archived memories, and keeps only the newest ``SCAN_LIMIT``."""

from __future__ import annotations

import sqlite3
from contextlib import closing

import pytest

from app.foundation.common_service import agents
from app.mind.memory_service import get_memory_manager
from app.mind.memory_service.functions import embeddings, store, vectors


@pytest.fixture
def memory(tmp_path):
    manager = get_memory_manager()
    manager.configure("hashed", enabled=False)  # the hashed stand-in: no model download
    with agents.use("mira"):
        manager.open(tmp_path / "memory_store.db")
        yield manager


async def test_recall_finds_the_closest_memory_and_follows_new_and_archived_ones(memory):
    await memory.remember("the baker sells bread at the market", round=1)
    await memory.remember("jonas owes me ten pounds", round=1)
    assert (await memory.recall("who owes me pounds", 1, 2))[0].content.startswith("jonas")
    fish = await memory.remember("the boat brings fish at noon", round=3)
    assert (await memory.recall("when does the fish boat come", 1, 4))[0].id == fish
    memory.archive([fish])
    found = await memory.recall("when does the fish boat come", 5, 4)
    assert fish not in [m.id for m in found]


async def test_recall_reloads_when_the_store_is_opened_again_from_a_save(memory, tmp_path):
    live = tmp_path / "memory_store.db"
    await memory.remember("the well is dry", round=1)
    assert (await memory.recall("well", 1, 1))[0].content == "the well is dry"
    saved = tmp_path / "saved.db"
    memory.open(saved)
    store.add("the well is full", embeddings.to_blob(embeddings.embed("the well is full")))
    with closing(sqlite3.connect(saved)) as a, closing(sqlite3.connect(live)) as b:
        a.backup(b)  # a restore: same path, same newest id and counts, other content
    memory.open(live)
    assert (await memory.recall("well", 1, 1))[0].content == "the well is full"


async def test_recall_keeps_only_the_newest_memories_when_there_are_too_many(memory, monkeypatch):
    monkeypatch.setattr(vectors, "SCAN_LIMIT", 5)
    for i in range(8):
        await memory.remember(f"note number {i} about apples", round=i)
    records, matrix = vectors.load()
    assert [r.content for r in records] == [f"note number {i} about apples" for i in range(3, 8)]
    assert matrix.shape == (5, 384)
    await memory.remember("note number 8 about apples", round=8)
    records, matrix = vectors.load()
    assert records[-1].content.endswith("8 about apples") and matrix.shape == (5, 384)
