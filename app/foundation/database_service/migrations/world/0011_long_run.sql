-- Long runs (100 days is about 36,000 rounds): the event log reaches millions of rows, so a
-- query by kind uses an index, and the counts per kind are kept as events are written.
CREATE INDEX events_kind ON events(kind, id);

CREATE TABLE event_counts (
  kind TEXT PRIMARY KEY,
  n INTEGER NOT NULL
);
INSERT INTO event_counts (kind, n) SELECT kind, COUNT(*) FROM events GROUP BY kind;

CREATE TRIGGER events_counted AFTER INSERT ON events
BEGIN
  INSERT INTO event_counts (kind, n) VALUES (NEW.kind, 1)
  ON CONFLICT(kind) DO UPDATE SET n = n + 1;
END;

-- Tables that grow every day, read by person or by open status.
CREATE INDEX promises_status ON promises(status);
CREATE INDEX loans_status ON loans(status);
CREATE INDEX jobs_status ON jobs(status);
CREATE INDEX letters_unread ON letters(to_slug, read);
CREATE INDEX questions_open ON questions(to_slug, answered);
CREATE INDEX conversations_status ON conversations(status);
CREATE INDEX comments_proposal ON comments(proposal_id);
CREATE INDEX statements_complaint ON statements(complaint_id);
CREATE INDEX articles_round ON articles(round);
CREATE INDEX village_events_status ON village_events(status);
