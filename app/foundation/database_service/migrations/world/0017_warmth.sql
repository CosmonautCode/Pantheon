-- Plan 39, feature 10: how warm a villager is, 0 (freezing to death) to 100. It only falls in winter.
ALTER TABLE bodies ADD COLUMN warmth INTEGER NOT NULL DEFAULT 100;
