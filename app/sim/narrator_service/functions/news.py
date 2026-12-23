"""What counts as news: a village where none of it happened for hours is a quiet one."""

from __future__ import annotations

__all__ = ["BIG"]

BIG = frozenset({
    "died", "faded", "buried", "married", "event_held", "ambition_reached", "project_done",
    "place_built", "contract_opened", "proposal_submitted", "proposal_passed",
    "proposal_rejected", "election_opened", "election_result", "ruling", "verdict",
    "loan_defaulted", "issue_named", "strike", "coup",
    "stole", "broke_in", "attacked", "punched", "arson", "killed", "fraud", "detained",
    "fire_started", "place_destroyed", "outbreak_started", "evacuation_ordered", "aid_landed",
    "newcomer_arrived", "left_island", "group_formed", "world_sickness", "world_shortage",
    "world_glitch", "world_festival", "world_bounty", "world_fire", "world_trader",
    "world_leak", "world_rats", "world_storm", "world_wallet", "world_letter",
    "secret_found", "stores_counted", "freezing",
    "abroad_letter", "abroad_answered", "abroad_news", "treaty_signed", "treaty_broken",
    "business_sold", "business_offered", "business_failed", "business_inherited",
    "boat_lost", "crew_found", "stray_arrived", "adopted", "pet_mourns", "animal_lost",
})  # fmt: skip
