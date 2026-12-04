-- The world: shared truth. Bodies, items and the log of every resolved effect.
CREATE TABLE world_state (key TEXT PRIMARY KEY, value TEXT NOT NULL);

CREATE TABLE bodies (
  slug TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  role TEXT NOT NULL,
  home INTEGER NOT NULL,
  place TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'awake',
  status_until INTEGER,
  health INTEGER NOT NULL DEFAULT 100,
  energy INTEGER NOT NULL DEFAULT 80,
  fullness INTEGER NOT NULL DEFAULT 70,
  mood INTEGER NOT NULL DEFAULT 60,
  social INTEGER NOT NULL DEFAULT 60,
  credits INTEGER NOT NULL DEFAULT 20,
  skills TEXT NOT NULL DEFAULT '{}',
  collapses TEXT NOT NULL DEFAULT '[]',
  zero_energy_since INTEGER,
  sick INTEGER NOT NULL DEFAULT 0,
  home_locked INTEGER NOT NULL DEFAULT 0,
  needs_round INTEGER NOT NULL DEFAULT 0,
  mood_word TEXT,
  intention TEXT
);

CREATE TABLE items (
  id INTEGER PRIMARY KEY,
  kind TEXT NOT NULL,
  owner TEXT,
  held_in TEXT NOT NULL DEFAULT 'hand',
  place TEXT
);
CREATE INDEX items_owner ON items(owner, held_in);

CREATE TABLE events (
  id INTEGER PRIMARY KEY,
  round INTEGER NOT NULL,
  at_ms INTEGER NOT NULL,
  kind TEXT NOT NULL,
  actor TEXT,
  target TEXT,
  place TEXT,
  public INTEGER NOT NULL DEFAULT 1,
  text TEXT,
  data TEXT NOT NULL DEFAULT '{}'
);
CREATE INDEX events_round ON events(round);
CREATE INDEX events_actor ON events(actor);
