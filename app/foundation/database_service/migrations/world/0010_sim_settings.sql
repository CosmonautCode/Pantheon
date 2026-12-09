-- A simulation's own settings (plan 16): any value from app/defaults.py, as JSON. A setting
-- with no row here takes its factory value.
CREATE TABLE sim_settings (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL
);
