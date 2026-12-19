-- What people say about each other (plan 39, feature 4). A rumour is one story about a villager. A
-- hop is one person learning it: from what they saw (no from_slug) or from someone's words.
CREATE TABLE rumours (
  id INTEGER PRIMARY KEY,
  about TEXT NOT NULL,
  trait TEXT NOT NULL DEFAULT '',
  sign INTEGER NOT NULL DEFAULT 0,
  weight INTEGER NOT NULL DEFAULT 0,
  text TEXT NOT NULL,
  event_id INTEGER,
  source TEXT NOT NULL UNIQUE,
  secret INTEGER NOT NULL DEFAULT 0,
  since_round INTEGER NOT NULL,
  last_round INTEGER NOT NULL
);
CREATE TABLE rumour_hops (
  id INTEGER PRIMARY KEY,
  rumour_id INTEGER NOT NULL,
  from_slug TEXT,
  to_slug TEXT NOT NULL,
  round INTEGER NOT NULL,
  words TEXT NOT NULL DEFAULT '',
  belief REAL NOT NULL DEFAULT 1
);
CREATE INDEX rumour_hops_to ON rumour_hops(to_slug, rumour_id);
CREATE INDEX rumour_hops_rumour ON rumour_hops(rumour_id);
