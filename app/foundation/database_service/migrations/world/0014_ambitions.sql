-- What each villager wants (plan 39, feature 1): one ambition for life (rank 0) and small goals on
-- the way (rank 1). Progress is measured by the game, from 0 to 100.
CREATE TABLE ambitions (
  id INTEGER PRIMARY KEY,
  slug TEXT NOT NULL,
  rank INTEGER NOT NULL DEFAULT 0,
  kind TEXT NOT NULL,
  target TEXT NOT NULL DEFAULT '',
  amount INTEGER NOT NULL DEFAULT 0,
  why TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT 'open',
  progress INTEGER NOT NULL DEFAULT 0,
  best INTEGER NOT NULL DEFAULT 0,
  since_round INTEGER NOT NULL,
  ended_round INTEGER
);
CREATE INDEX ambitions_open ON ambitions(status, slug);
