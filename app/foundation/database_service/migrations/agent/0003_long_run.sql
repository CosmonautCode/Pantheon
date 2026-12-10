-- Long runs: an agent's own tables grow every hour, so the reads by round, person or open
-- status use an index.
CREATE INDEX observations_round ON observations(round);
CREATE INDEX relationship_events_other ON relationship_events(other, id);
CREATE INDEX todo_open ON todo(done, kind);
