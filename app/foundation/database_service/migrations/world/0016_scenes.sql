-- Plan 39, feature 5: an event is also a scene: a wedding, a funeral, an opening. ``scene`` says
-- which kind it is, and ``roles`` who it is for (JSON).
ALTER TABLE village_events ADD COLUMN scene TEXT NOT NULL DEFAULT 'event';
ALTER TABLE village_events ADD COLUMN roles TEXT NOT NULL DEFAULT '{}';
