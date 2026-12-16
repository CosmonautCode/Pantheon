"""What each simulation setting is, for the New simulation screen: its group, label, help,
and whether it may change in a running world (plan 16, decision P3)."""

from __future__ import annotations

__all__ = ["CATALOGUE", "CHOICES", "LIMITS"]


# name: (group, label, help, can it change in a running world?)
CATALOGUE: dict[str, tuple[str, str, str, bool]] = {
    "TURN_MODE": ("Pace", "Round mode", "turns: one villager at a time; dynamic: villagers at different places act at the same time", True),
    "TURN_LANES": ("Pace", "At the same time", "Dynamic mode: the most villagers who act at the same time (1 to 8)", True),
    "TREASURY_START": ("Starting state", "Treasury", "The Treasury's cash on day one (€)", False),
    "NATION": ("Starting state", "Nation", "Name, kind, starting wage tax (%) and flag colour", False),
    "BODY": ("Starting state", "Villagers' bodies", "Health, energy, fullness, mood, social and cash (€) on arrival", False),
    "STARTING_FOOD": ("Starting state", "Food carried", "What every villager carries on arrival", False),
    "STARTING_KIT": ("Starting state", "Own things", "Items particular villagers bring", False),
    "STARTING_TIES": ("Starting state", "Ties", "Relationships before day one: villager, villager, trust, feeling, romance", False),
    "STARTING_CONTRACTS": ("Starting state", "Jobs", "Hired on day one: employer, worker, place, daily wage, days", False),
    "STARTING_OFFICES": ("Starting state", "Offices", "Offices filled on day one (empty: none; the governor is then elected)", False),
    "STARTING_COUNCIL": ("Starting state", "Council", "Up to two councillors on day one", False),
    "STARTING_LAWS": ("Starting state", "Laws", "Laws in force on day one: a text, or a law of any kind", False),
    "STARTING_REGIME": ("Starting state", "Government", "How the island is governed on day one", False),
    "MARKET_STOCK": ("Starting state", "Market stall", "The Market trader's stock on day one", False),
    "KETTLE_STOCK": ("Starting state", "Kettle shelf", "The Kettle's shelf on day one", False),
    "CONDITION_START_RANGE": ("Starting state", "Building condition", "Each building starts in this range (0 to 100)", False),
    "STOCK_TOPUP": ("Starting state", "Stock top-up", "Raise to top up the Kettle and the Market once more", True),
    "MANIFEST": ("Economy", "Boat cargo", "What the supply boat brings each morning", True),
    "PUBLIC_WORKS_RESERVE": ("Economy", "Public works reserve", "Above this, the Treasury pays idle villagers to work the common field (€)", True),
    "HUNGER": ("Health and sleep", "Hunger", "Fullness lost an hour, awake and asleep", True),
    "MARKET_SCARCE": ("Economy", "Scarce at", "At or below this many on the stall, prices rise by half", True),
    "ECON_RULES": ("Economy", "Money rules", "Wages, prices, upkeep, salaries, Bank terms, customs and fees", True),
    "PRICES": ("Economy", "Base prices", "Meal, drink and treatment (€)", True),
    "PUBLIC_ROLES": ("Work and pay", "Public roles", "Villagers paid by the Treasury for a role: place, salary, title", True),
    "SHIFT_ENERGY": ("Work and pay", "Shift energy", "Energy a shift costs", True),
    "MAX_SHIFTS": ("Work and pay", "Shifts a day", "Most shifts a villager may work in a day", True),
    "TIRED_ENERGY": ("Work and pay", "Too tired below", "Below this energy nobody can work", True),
    "LUNCH_HOUR": ("Work and pay", "Lunch hour", "Nobody works in this hour", True),
    "WORK_FROM": ("Work and pay", "Work starts", "Normal working hours start (hour)", True),
    "WORK_TO": ("Work and pay", "Work ends", "Normal working hours end (hour)", True),
    "OVERTIME": ("Work and pay", "Overtime", "Pay for a shift outside normal hours (1.25 is 25% more)", True),
    "FULL_DAY": ("Work and pay", "Full day", "Shifts in a full working day", True),
    "WAGE_FALLBACK": ("Work and pay", "Fallback wage", "Used only when no wage is set (€)", True),
    "FARM_OUTPUT_PER_SHIFT": ("Work and pay", "Farm output", "Crops made by a shift at the Farm", True),
    "HARVEST_BASE": ("Work and pay", "Apple harvest", "Apples picked, plus Farming skill", True),
    "UPKEEP_HOUR": ("Work and pay", "Upkeep hour", "When house upkeep is taken", True),
    "SALARY_HOUR": ("Work and pay", "Payday hour", "When wages and salaries are paid", True),
    "DEBT_WARN_DAYS": ("Work and pay", "Debt notice", "Days of unpaid upkeep before a public notice", True),
    "DEBT_BANK_DAYS": ("Work and pay", "Debt to the Bank", "Days of unpaid upkeep before the Bank takes it", True),
    "SKILL_MAX_LEVEL": ("Work and pay", "Top skill level", "Highest level of a skill", True),
    "SKILL_XP_PER_LEVEL": ("Work and pay", "Practice per level", "Practice needed for a skill level", True),
    "GOLF_LESSON_FEE": ("Work and pay", "Golf lesson", "What a pupil pays for a lesson (€)", True),
    "SELL_HINT_AT": ("Work and pay", "Selling prompt", "Holding this many of a good prompts where to sell it", True),
    "KETTLE_LOW": ("Work and pay", "Kettle restock prompt", "Below this many items the cook restocks", True),
    "QUIET_SHOP_HOURS": ("Work and pay", "Quiet shop prompt", "Hours without a sale before a shopkeeper is told", True),
    "VOTE_RULES": ("Government", "Voting rules", "Hours open, share needed, terms, decrees, petition, compulsory voting", True),
    "MAX_SOLO_TAX": ("Government", "Governor's tax limit", "Highest tax the governor may set alone (%)", True),
    "MAX_SOLO_SPEND": ("Government", "Governor's spending limit", "Most the governor may spend alone (€)", True),
    "SLEEP_RULES": ("Health and sleep", "Sleep rules", "Bedtime hours and the energy at which a faint ends", True),
    "CARRY_LIMIT": ("Health and sleep", "Carrying", "Items a villager can carry", True),
    "BACKPACK_CAPACITY": ("Health and sleep", "Backpack", "Extra items a backpack carries", True),
    "LOW_ENERGY": ("Health and sleep", "Exhaustion warning", "Below this energy a villager is warned", True),
    "NIGHT_TALK_ENERGY": ("Health and sleep", "Night talk", "Below this energy at night nobody is drawn into talk", True),
    "FAINT_REST": ("Health and sleep", "Faint recovery", "Energy regained an hour while unconscious", True),
    "BED_REST": ("Health and sleep", "Clinic recovery", "Energy regained an hour unconscious at the Clinic", True),
    "DAMP_HOUSE": ("Health and sleep", "Damp house", "Below this condition a house gives half a night's rest", True),
    "ZERO_ENERGY_FADE": ("Health and sleep", "No-energy death", "Hours at zero energy before death", True),
    "SICK_LEAVE_HOURS": ("Health and sleep", "Sick leave", "Hours of rest after a faint or treatment", True),
    "SICK_LEAVE_PENALTY": ("Health and sleep", "Working while sick", "What a shift on sick leave costs", True),
    "BANK_GARNISH": ("Bank and justice", "Wage deduction", "An overdue borrower gives 1 / this of each wage", True),
    "BANK_LOW_STANDING": ("Bank and justice", "Lending standing", "The Bank's rule lends to nobody below this standing", True),
    "BANK_DEFAULT_GRACE": ("Bank and justice", "Default after", "Hours past due before a loan defaults", True),
    "BANK_BAN_HOURS": ("Bank and justice", "Borrowing ban", "Hours a defaulter cannot borrow", True),
    "CRIMES": ("Bank and justice", "Crimes", "For each crime: fine (€), hours detained, damages (€)", True),
    "CALENDAR": ("Village life", "Calendar", "Weekly events: name, place, from, to, what it gives", True),
}  # fmt: skip

# Settings that take one of a few words.
CHOICES: dict[str, tuple[str, ...]] = {
    "TURN_MODE": ("turns", "dynamic"),
    "STARTING_REGIME": ("democracy", "emergency rule", "dictatorship"),
}
# Numbers with a lowest and a highest value.
LIMITS: dict[str, tuple[int, int]] = {"TURN_LANES": (1, 8)}
