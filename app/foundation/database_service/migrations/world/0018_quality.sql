-- Plan 39, feature 9: a made thing is plain, good or fine, by its maker's skill.
ALTER TABLE items ADD COLUMN quality TEXT NOT NULL DEFAULT 'plain';
