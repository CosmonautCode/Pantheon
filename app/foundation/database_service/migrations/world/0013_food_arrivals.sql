-- Food that comes into the village without being made here (the day-4 review): food the boat
-- brings to the Market (the trader's restock and wholesale), and food bought in (from the boat
-- by a villager, or the Treasury's relief bread). Older saves: the boat's restocks are in the
-- event log, so they are counted back, and each hourly snapshot gets the two new numbers.
ALTER TABLE metric_flows ADD COLUMN food_brought INTEGER NOT NULL DEFAULT 0;
ALTER TABLE metric_flows ADD COLUMN food_bought INTEGER NOT NULL DEFAULT 0;
INSERT INTO metric_flows (round, food_brought)
  SELECT e.round, SUM(j.value) FROM events AS e, json_each(e.data, '$.bought') AS j
  WHERE e.kind = 'restocked' AND e.round > 0
    AND j.key IN ('apple', 'bread', 'fish', 'olives', 'soup', 'stew', 'vegetables')
  GROUP BY e.round
  ON CONFLICT(round) DO UPDATE SET food_brought = excluded.food_brought;
UPDATE metric_snapshots SET data = json_set(data,
  '$.food_brought', COALESCE((SELECT f.food_brought FROM metric_flows AS f
                              WHERE f.round = metric_snapshots.round - 1), 0),
  '$.food_bought', 0);
