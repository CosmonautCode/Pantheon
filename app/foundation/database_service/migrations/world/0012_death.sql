-- Death and burial (doc 24): health 0 is death, final. A body lies where the villager fell
-- until someone carries it to the Graveyard and buries it. The status "faded" becomes "dead";
-- villagers who faded in an old save count as already buried, so their graves stay.
ALTER TABLE bodies ADD COLUMN buried_round INTEGER;
UPDATE bodies SET status = 'dead', buried_round = 0 WHERE status = 'faded';
