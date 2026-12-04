-- Scripted events from the Timeline (stage 4): an action at an hour, an optional condition
-- checked later, and an effect for success and one for failure.
CREATE TABLE scripts (
  id INTEGER PRIMARY KEY,
  title TEXT NOT NULL,
  at_round INTEGER NOT NULL,
  repeat_hours INTEGER,
  action TEXT NOT NULL,
  params TEXT NOT NULL DEFAULT '{}',
  condition TEXT,
  check_round INTEGER,
  on_success TEXT,
  on_failure TEXT,
  status TEXT NOT NULL DEFAULT 'scheduled',
  result TEXT,
  created_round INTEGER NOT NULL
);
CREATE INDEX scripts_due ON scripts(status, at_round);
