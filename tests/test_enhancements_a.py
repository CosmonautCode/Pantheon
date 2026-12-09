"""Plan 14 batch A: sleep and fainting (E1), doctors revive (E2), social from talk (E3)."""

from __future__ import annotations

from app import defaults
from app.foundation.common_service import agents
from app.foundation.database_service.repositories import (
    bodies,
    events,
    items,
    relationships,
    world_state,
)
from app.sim.turn_service import get_turn_manager
from app.sim.turn_service.functions import extras, reactions
from app.world.item_service import get_item_manager
from app.world.needs_service import get_needs_manager
from app.world.needs_service.functions import bedtime, decay
from app.world.work_service import get_work_manager
from tests.fakes import call

END = [call("end_turn", mood="fine", intention="carry on")]
AT_23 = 17  # round 17 is day 1 at 23:00


def test_the_bedtime_line_heads_the_to_do_of_an_awake_villager_at_23_00(world):
    world_state.set_value("round", AT_23)
    assert extras.todo("rex")[0] == bedtime.BEDTIME_LINE
    bodies.update("rex", status="asleep")
    assert bedtime.BEDTIME_LINE not in extras.todo("rex")
    world_state.set_value("round", 6)  # 12:00
    bodies.update("jonas", status="awake")
    assert bedtime.BEDTIME_LINE not in extras.todo("jonas")


def test_bedtime_hours_are_adjustable(world):
    needs = get_needs_manager()
    assert not needs.is_bedtime(15)  # 21:00
    assert needs.set_sleep_rules(bed_from=20)["bed_from"] == 20
    assert needs.is_bedtime(15) and not needs.is_bedtime(23)  # 05:00 is morning


def test_low_energy_warns_the_villager_to_sleep(world):
    bodies.update("rex", energy=20)
    assert "You are exhausted. Go home and sleep now" in get_needs_manager().describe(
        bodies.get("rex")
    )
    bodies.update("rex", energy=60)
    assert "Go home and sleep now" not in get_needs_manager().describe(bodies.get("rex"))


def test_a_faint_lasts_until_energy_reaches_40(world):
    bodies.update("rex", energy=1, fullness=100, needs_round=0)
    needs = get_needs_manager()
    needs.tick_all(1)
    rex = bodies.get("rex")
    assert rex.status == "unconscious" and rex.status_until is None and rex.energy == 0
    needs.tick_all(7)  # six hours at +6
    rex = bodies.get("rex")
    assert rex.status == "unconscious" and rex.energy == 36
    needs.tick_all(8)
    rex = bodies.get("rex")
    assert rex.status == "awake" and rex.energy == 42


def test_unconscious_patients_regain_more_energy_in_a_clinic_bed(world):
    bodies.update("rex", status="unconscious", place="clinic")
    assert decay.hour_deltas(bodies.get("rex"), 2)["energy"] == defaults.BED_REST == 8
    bodies.update("rex", place="square")
    assert decay.hour_deltas(bodies.get("rex"), 2)["energy"] == defaults.FAINT_REST == 6


def test_a_tired_villager_is_not_pulled_into_a_reaction_at_night(world):
    reactions.new_round()
    bodies.update("jonas", energy=10)
    said = events.append(AT_23, "said", actor="mira", target="jonas", place="cafe", text="x")
    assert reactions.queue([said], from_reaction=False) == []
    bodies.update("jonas", energy=50)
    assert [slug for slug, _ in reactions.queue([said], from_reaction=False)] == ["jonas"]


def _clinic_with_patient(**patient) -> None:
    bodies.update("mira", place="clinic")
    bodies.update("rex", place="clinic", status="unconscious", **patient)


async def test_revive_wakes_a_fainted_patient_and_uses_one_medicine(world):
    _clinic_with_patient(energy=10, health=50, status_until=None)
    items.add("medicine", "mira")
    held = get_item_manager().carried("mira").get("medicine", 0)
    with agents.use("rex"):
        trust_before = relationships.get("mira")["trust"]
    world.script["mira"] = [[call("revive", villager="Rex")], END]
    await get_turn_manager().run_turn("mira", "regular", 2)
    rex = bodies.get("rex")
    assert rex.status == "awake" and rex.energy == 30 and rex.health == 55
    assert get_item_manager().carried("mira").get("medicine", 0) == held - 1
    with agents.use("rex"):
        assert relationships.get("mira")["trust"] > trust_before


async def test_revive_is_refused_for_a_collapsed_patient_under_30_health(world):
    _clinic_with_patient(energy=10, health=20, status_until=14)
    items.add("medicine", "mira")
    held = get_item_manager().carried("mira").get("medicine", 0)
    world.script["mira"] = [[call("revive", villager="Rex")], END]
    await get_turn_manager().run_turn("mira", "regular", 2)
    assert bodies.get("rex").status == "unconscious"
    assert get_item_manager().carried("mira").get("medicine", 0) == held


async def test_revive_is_refused_without_medicine(world):
    _clinic_with_patient(energy=10, health=50, status_until=None)
    for _ in range(get_item_manager().carried("mira").get("medicine", 0)):
        get_item_manager().take("mira", "medicine")
    world.script["mira"] = [[call("revive", villager="Rex")], END]
    await get_turn_manager().run_turn("mira", "regular", 2)
    assert bodies.get("rex").status == "unconscious"


def test_the_doctor_is_sent_home_at_night_unless_a_patient_lies_at_the_clinic(world):
    assert "go home and sleep" in get_work_manager().routine("mira", AT_23)[0]
    _clinic_with_patient(status_until=None)
    assert "Rex lies unconscious" in get_work_manager().routine("mira", AT_23)[0]


async def test_talking_raises_social_for_both_and_is_capped_each_hour(world):
    bodies.update("mira", place="cafe", social=50)
    bodies.update("jonas", place="cafe", social=50)
    world.script["mira"] = [
        [call("say_to", villager="Jonas", text="Hello"), call("ask", villager="Jonas",
                                                              question="How are you?")],
        [call("whisper", villager="Jonas", text="A secret"),
         call("tell", villager="Jonas", fact="The boat is late.")],
        END,
    ]  # fmt: skip
    await get_turn_manager().run_turn("mira", "regular", 2)
    assert bodies.get("mira").social == 59 and bodies.get("jonas").social == 59
    world.script["jonas"] = [[call("say_to", villager="Mira", text="Thanks")], END]
    await get_turn_manager().run_turn("jonas", "regular", 3)
    assert bodies.get("mira").social == 62 and bodies.get("jonas").social == 62
