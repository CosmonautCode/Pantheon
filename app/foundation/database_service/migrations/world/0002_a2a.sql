-- Agent to agent: offers with escrow, promises, loans, jobs, letters, questions, conversations.
CREATE TABLE offers (
  id INTEGER PRIMARY KEY,
  from_slug TEXT NOT NULL,
  to_slug TEXT,
  give TEXT NOT NULL DEFAULT '{}',
  want TEXT NOT NULL DEFAULT '{}',
  status TEXT NOT NULL DEFAULT 'open',
  note TEXT,
  created_round INTEGER NOT NULL,
  expires_round INTEGER NOT NULL
);
CREATE INDEX offers_to ON offers(to_slug, status);

CREATE TABLE promises (
  id INTEGER PRIMARY KEY,
  from_slug TEXT NOT NULL,
  to_slug TEXT NOT NULL,
  what TEXT NOT NULL,
  by_round INTEGER NOT NULL,
  status TEXT NOT NULL DEFAULT 'open',
  created_round INTEGER NOT NULL
);

CREATE TABLE loans (
  id INTEGER PRIMARY KEY,
  lender TEXT NOT NULL,
  borrower TEXT NOT NULL,
  amount INTEGER NOT NULL,
  repaid INTEGER NOT NULL DEFAULT 0,
  due_round INTEGER NOT NULL,
  status TEXT NOT NULL DEFAULT 'offered',
  created_round INTEGER NOT NULL
);

CREATE TABLE jobs (
  id INTEGER PRIMARY KEY,
  poster TEXT NOT NULL,
  task TEXT NOT NULL,
  reward INTEGER NOT NULL,
  taker TEXT,
  status TEXT NOT NULL DEFAULT 'open',
  created_round INTEGER NOT NULL
);

CREATE TABLE letters (
  id INTEGER PRIMARY KEY,
  from_slug TEXT NOT NULL,
  to_slug TEXT NOT NULL,
  text TEXT NOT NULL,
  round INTEGER NOT NULL,
  read INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE questions (
  id INTEGER PRIMARY KEY,
  from_slug TEXT NOT NULL,
  to_slug TEXT NOT NULL,
  text TEXT NOT NULL,
  round INTEGER NOT NULL,
  answered INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE conversations (
  id INTEGER PRIMARY KEY,
  starter TEXT NOT NULL,
  partner TEXT NOT NULL,
  place TEXT NOT NULL,
  topic TEXT,
  status TEXT NOT NULL DEFAULT 'asked',
  exchanges INTEGER NOT NULL DEFAULT 0,
  next_speaker TEXT,
  started_round INTEGER NOT NULL
);

CREATE TABLE avoids (slug TEXT NOT NULL, other TEXT NOT NULL, PRIMARY KEY (slug, other));

CREATE TABLE cooldowns (
  actor TEXT NOT NULL,
  target TEXT NOT NULL,
  kind TEXT NOT NULL,
  until_round INTEGER NOT NULL,
  PRIMARY KEY (actor, target, kind)
);
