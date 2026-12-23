"""The Olive Grove is out of the game (2026-12-23), and its olives and olive oil with it: no map,
job, tool or item has them, an old map that has a grove opens without it, and an old save moves
whoever was there to the Farm and loses its olives."""

from __future__ import annotations

import json
import shutil
import sqlite3
from contextlib import closing

from app.fleet.library_service import get_library_manager
from app.foundation.database_service.functions import migrations
from app.world.item_service.functions import boat_trade, catalogue
from app.world.map_service.functions import custom, places


def test_no_map_job_or_name_leads_to_an_olive_grove():
    for key, spec in places.MAPS.items():
        assert "olive_grove" not in {p.key for p in spec.places}, key
    assert "olive_grove" not in {k["key"] for k in custom.kinds()}
    assert "olive_grove" not in get_library_manager().workplaces()
    assert places.resolve("the olive grove") is None
    for kind in ("olives", "olive_oil"):
        assert kind not in catalogue.ITEMS and kind not in boat_trade.EXPORTS


def test_an_old_map_with_an_olive_grove_opens_without_it():
    old = custom.to_data("lemnos")
    grove = {**old.places, "olive_grove": (57, 49, 8, 4)}
    old = old.model_copy(update={"key": "old_lemnos", "builtin": False, "places": grove})
    found = {p.key for p in custom.spec_of(old).places}
    assert "olive_grove" not in found and "farm" in found


def test_the_farm_has_room_for_its_crops_and_a_paddock_on_every_map():
    for key in ("lemnos", "mancia"):
        farm = next(p for p in places.MAPS[key].places if p.key == "farm")
        assert farm.w * farm.h >= 90, key
    size = next(k for k in custom.kinds() if k["key"] == "farm")
    assert (size["w"], size["h"]) == (14, 7)


def test_an_old_save_moves_the_grove_people_to_the_farm_and_drops_its_jobs(tmp_path):
    old = tmp_path / "old"
    old.mkdir()
    for sql in sorted(migrations.WORLD_DIR.glob("*.sql")):
        if sql.name < "0019":
            shutil.copy(sql, old / sql.name)
    db = tmp_path / "world.db"
    migrations.apply(db, old)
    jobs = {"jonas": {"place": "olive_grove", "post": "keeper"},
            "mira": {"place": "cafe", "post": "keeper"}}  # fmt: skip
    contracts = [{"id": 1, "worker": "rex", "place": "olive_grove"},
                 {"id": 2, "worker": "finch", "place": "cafe"}]  # fmt: skip
    vacant = {"olive_grove": {"since": 1}, "bank": {"since": 2}}
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute("INSERT INTO bodies (slug, name, role, home, place) "
                     "VALUES ('jonas', 'Jonas', 'farmer', 1, 'olive_grove')")  # fmt: skip
        conn.executemany("INSERT INTO world_state VALUES (?, ?)", [
            ("jobs", json.dumps(jobs)), ("contracts", json.dumps(contracts)),
            ("jobs_vacant", json.dumps(vacant))])  # fmt: skip
    assert migrations.apply(db, migrations.WORLD_DIR)[0] == "0019"
    with closing(sqlite3.connect(db)) as conn:
        place = conn.execute("SELECT place FROM bodies WHERE slug = 'jonas'").fetchone()[0]
        state = dict(conn.execute("SELECT key, value FROM world_state").fetchall())
    assert place == "farm"
    assert json.loads(state["jobs"]) == {"mira": jobs["mira"]}
    assert json.loads(state["contracts"]) == [contracts[1]]
    assert json.loads(state["jobs_vacant"]) == {"bank": {"since": 2}}


def test_an_old_save_loses_its_olives_and_olive_oil(tmp_path):
    old = tmp_path / "old"
    old.mkdir()
    for sql in sorted(migrations.WORLD_DIR.glob("*.sql")):
        if sql.name < "0020":
            shutil.copy(sql, old / sql.name)
    db = tmp_path / "world.db"
    migrations.apply(db, old)
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.executemany("INSERT INTO items (kind, owner) VALUES (?, 'jonas')",
                         [("olives",), ("olive_oil",), ("bread",)])  # fmt: skip
        conn.execute("INSERT INTO world_state VALUES ('market_stock', ?)",
                     (json.dumps({"olives": 3, "bread": 2}),))  # fmt: skip
    assert migrations.apply(db, migrations.WORLD_DIR)[0] == "0020"
    with closing(sqlite3.connect(db)) as conn:
        kinds = [r[0] for r in conn.execute("SELECT kind FROM items")]
        stock = conn.execute("SELECT value FROM world_state WHERE key = 'market_stock'").fetchone()
    assert kinds == ["bread"] and json.loads(stock[0]) == {"bread": 2}
