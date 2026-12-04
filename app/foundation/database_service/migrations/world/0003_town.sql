-- The town: governance, justice, notices, events, projects and the Press.
CREATE TABLE proposals (
  id INTEGER PRIMARY KEY,
  author TEXT NOT NULL,
  kind TEXT NOT NULL,
  text TEXT NOT NULL,
  details TEXT NOT NULL DEFAULT '{}',
  status TEXT NOT NULL DEFAULT 'open',
  opened_round INTEGER NOT NULL,
  closes_round INTEGER NOT NULL
);

CREATE TABLE votes (
  proposal_id INTEGER NOT NULL,
  voter TEXT NOT NULL,
  choice TEXT NOT NULL,
  PRIMARY KEY (proposal_id, voter)
);

CREATE TABLE comments (
  id INTEGER PRIMARY KEY,
  proposal_id INTEGER NOT NULL,
  author TEXT NOT NULL,
  text TEXT NOT NULL,
  round INTEGER NOT NULL
);

CREATE TABLE laws (
  id INTEGER PRIMARY KEY,
  proposal_id INTEGER,
  kind TEXT NOT NULL,
  text TEXT NOT NULL,
  data TEXT NOT NULL DEFAULT '{}',
  active INTEGER NOT NULL DEFAULT 1,
  round INTEGER NOT NULL
);

CREATE TABLE offices (office TEXT PRIMARY KEY, holder TEXT, since_round INTEGER);

CREATE TABLE complaints (
  id INTEGER PRIMARY KEY,
  filer TEXT NOT NULL,
  accused TEXT NOT NULL,
  what TEXT NOT NULL,
  round INTEGER NOT NULL,
  status TEXT NOT NULL DEFAULT 'open',
  ruling TEXT,
  ruled_round INTEGER
);

CREATE TABLE statements (
  id INTEGER PRIMARY KEY,
  complaint_id INTEGER NOT NULL,
  author TEXT NOT NULL,
  text TEXT NOT NULL,
  round INTEGER NOT NULL
);

CREATE TABLE notices (
  id INTEGER PRIMARY KEY,
  author TEXT NOT NULL,
  text TEXT NOT NULL,
  round INTEGER NOT NULL
);

CREATE TABLE village_events (
  id INTEGER PRIMARY KEY,
  leader TEXT NOT NULL,
  title TEXT NOT NULL,
  place TEXT NOT NULL,
  round INTEGER NOT NULL,
  status TEXT NOT NULL DEFAULT 'planned'
);

CREATE TABLE rsvps (event_id INTEGER NOT NULL, slug TEXT NOT NULL, PRIMARY KEY (event_id, slug));

CREATE TABLE projects (
  id INTEGER PRIMARY KEY,
  starter TEXT NOT NULL,
  name TEXT NOT NULL,
  goal TEXT NOT NULL,
  parts_needed INTEGER NOT NULL,
  parts_have INTEGER NOT NULL DEFAULT 0,
  status TEXT NOT NULL DEFAULT 'open',
  round INTEGER NOT NULL
);

CREATE TABLE project_members (
  project_id INTEGER NOT NULL,
  slug TEXT NOT NULL,
  parts INTEGER NOT NULL DEFAULT 0,
  hours INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (project_id, slug)
);

CREATE TABLE articles (
  id INTEGER PRIMARY KEY,
  author TEXT NOT NULL,
  title TEXT NOT NULL,
  text TEXT NOT NULL,
  round INTEGER NOT NULL,
  readers TEXT NOT NULL DEFAULT '[]'
);

CREATE TABLE newspapers (day INTEGER PRIMARY KEY, text TEXT NOT NULL, round INTEGER NOT NULL);
