"""Crash (the user's character of 2026-12-18): Moba's boyfriend, living with him, an engineer at
the Workshop paid by the Treasury. Moba and Finch are men (he/him), and older saves learn it."""

from __future__ import annotations

from app.fleet.registry_service import get_registry_manager
from app.fleet.registry_service.functions import old_personas, store
from app.fleet.runtime_service import get_runtime_manager
from app.foundation.common_service import agents
from app.foundation.database_service.functions import sqlite
from app.foundation.database_service.repositories import bodies, relationships
from app.foundation.database_service.repositories import jobs as register


def test_crash_lives_with_moba_and_starts_close_to_his_friends(world):
    assert bodies.get("crash").home == bodies.get("moba").home
    with agents.use("crash"):
        assert relationships.get("moba")["romance"] >= 90
        assert all(relationships.get(f)["trust"] >= 75 for f in ("waffles", "kodi", "finch"))
    with agents.use("moba"):
        assert relationships.get("crash")["romance"] >= 90


def test_kodi_and_finch_share_a_house_and_waffles_is_friends_with_moba(world):
    assert bodies.get("finch").home == bodies.get("kodi").home
    with agents.use("finch"):
        found = relationships.get("kodi")
        assert found["trust"] >= 90 and found["feeling"] >= 90
    with agents.use("waffles"):
        assert relationships.get("moba")["trust"] >= 75


def test_crash_works_at_the_workshop_on_a_treasury_salary_not_a_keepers_wage(world):
    job = register.job_of("crash")
    assert job["place"] == "workshop" and int(job["salary"]) > 0
    assert not int(job.get("wage") or 0)


def test_moba_finch_and_crash_know_they_are_men(world):
    profiles = {p.slug: p.persona for p in get_registry_manager().agents()}
    assert all("(he/him)" in profiles[s] for s in ("moba", "finch", "crash"))


def test_crash_brought_into_an_older_save_moves_in_with_moba(world, settings):
    bodies.delete("crash")
    found = get_runtime_manager().bring_newcomer(settings, "crash")
    assert found["home"] == bodies.get("moba").home
    with agents.use("crash"):
        assert relationships.get("moba")["romance"] >= 90


def test_an_older_registry_gets_the_fixed_personas_but_keeps_an_edited_one(world):
    path = store.path()
    with sqlite.write(path) as conn:
        old = old_personas.OLD["moba"]
        conn.execute("UPDATE agents SET persona = ? WHERE slug = 'moba'", (old,))
        conn.execute("UPDATE agents SET persona = 'My own Finch.' WHERE slug = 'finch'")
    store.configure(path)
    profiles = {p.slug: p.persona for p in get_registry_manager().agents()}
    assert "(he/him)" in profiles["moba"] and profiles["finch"] == "My own Finch."
