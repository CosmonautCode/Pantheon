-- One agent's private store: what it saw and heard, its turns, people, diary, soul and to-do.
CREATE TABLE observations (
  id INTEGER PRIMARY KEY,
  round INTEGER NOT NULL,
  event_id INTEGER,
  kind TEXT NOT NULL,
  place TEXT,
  source TEXT,
  text TEXT NOT NULL,
  seen INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX observations_seen ON observations(seen, id);

CREATE TABLE turns (
  id INTEGER PRIMARY KEY,
  round INTEGER NOT NULL,
  kind TEXT NOT NULL,
  started_ms INTEGER NOT NULL,
  finished_ms INTEGER,
  status TEXT NOT NULL DEFAULT 'running',
  mood TEXT,
  intention TEXT,
  instructions TEXT,
  layers TEXT,
  history_json TEXT,
  output_text TEXT,
  reasoning TEXT,
  prompt_tokens INTEGER,
  completion_tokens INTEGER,
  error TEXT
);

CREATE TABLE tool_calls (
  id INTEGER PRIMARY KEY,
  turn_id INTEGER NOT NULL,
  name TEXT NOT NULL,
  args TEXT,
  result TEXT,
  refused INTEGER NOT NULL DEFAULT 0,
  round INTEGER NOT NULL,
  place TEXT,
  at_ms INTEGER NOT NULL
);
CREATE INDEX tool_calls_turn ON tool_calls(turn_id);

CREATE TABLE relationships (
  other TEXT PRIMARY KEY,
  trust INTEGER NOT NULL DEFAULT 50,
  feeling INTEGER NOT NULL DEFAULT 0,
  level TEXT NOT NULL DEFAULT 'acquaintance',
  opinion TEXT,
  interactions INTEGER NOT NULL DEFAULT 0,
  since_review INTEGER NOT NULL DEFAULT 0,
  last_seen_place TEXT,
  last_seen_round INTEGER,
  notes TEXT NOT NULL DEFAULT '[]'
);

CREATE TABLE relationship_events (
  id INTEGER PRIMARY KEY,
  other TEXT NOT NULL,
  round INTEGER,
  kind TEXT NOT NULL,
  trust_delta INTEGER NOT NULL DEFAULT 0,
  feeling_delta INTEGER NOT NULL DEFAULT 0,
  reason TEXT
);

CREATE TABLE diary (
  id INTEGER PRIMARY KEY,
  day INTEGER NOT NULL,
  author TEXT NOT NULL,
  text TEXT NOT NULL,
  round INTEGER NOT NULL
);

CREATE TABLE soul (
  id INTEGER PRIMARY KEY,
  text TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'approved',
  round INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE todo (
  id INTEGER PRIMARY KEY,
  text TEXT NOT NULL,
  kind TEXT NOT NULL DEFAULT 'own',
  ref TEXT,
  done INTEGER NOT NULL DEFAULT 0,
  round INTEGER NOT NULL
);
