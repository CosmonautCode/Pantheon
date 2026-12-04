-- Items the Overseer invents (point 4): sold by the harbour trader when ``boat`` is 1.
CREATE TABLE custom_items (
  kind TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  price INTEGER NOT NULL,
  about TEXT NOT NULL,
  effects TEXT NOT NULL DEFAULT '{}',
  target_effects TEXT NOT NULL DEFAULT '{}',
  consumed INTEGER NOT NULL DEFAULT 1,
  boat INTEGER NOT NULL DEFAULT 1
);
