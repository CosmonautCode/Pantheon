-- Romance, 0 to 100: grows from mutual kind acts once there is warm feeling (decision A).
ALTER TABLE relationships ADD COLUMN romance INTEGER NOT NULL DEFAULT 0;
