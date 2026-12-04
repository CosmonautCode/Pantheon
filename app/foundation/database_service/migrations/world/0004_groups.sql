-- Groups (doc 05 section 5): clubs, guilds, parties with a private group chat.
CREATE TABLE groups (
  id INTEGER PRIMARY KEY,
  founder TEXT NOT NULL,
  name TEXT NOT NULL,
  purpose TEXT NOT NULL,
  round INTEGER NOT NULL
);

CREATE TABLE group_members (
  group_id INTEGER NOT NULL,
  slug TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'member',
  PRIMARY KEY (group_id, slug)
);
