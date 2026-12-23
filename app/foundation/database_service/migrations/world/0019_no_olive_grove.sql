-- The Olive Grove is taken out of the game (2026-12-23). Whoever and whatever is there moves to
-- the Farm. Its jobs, contracts and vacancy go; its keeper and staff are free to find other work.
UPDATE bodies SET place = 'farm' WHERE place = 'olive_grove';
UPDATE items SET place = 'farm' WHERE place = 'olive_grove';
UPDATE village_events SET place = 'farm' WHERE place = 'olive_grove';
UPDATE conversations SET place = 'farm' WHERE place = 'olive_grove';
UPDATE world_state SET value = COALESCE((
    SELECT json_group_object(j.key, json(j.value)) FROM json_each(world_state.value) AS j
    WHERE json_extract(j.value, '$.place') IS NOT 'olive_grove'), '{}')
  WHERE key IN ('jobs', 'jobs_left') AND json_valid(value);
UPDATE world_state SET value = json_remove(value, '$.olive_grove')
  WHERE key = 'jobs_vacant' AND json_valid(value);
UPDATE world_state SET value = COALESCE((
    SELECT json_group_array(json(c.value)) FROM json_each(world_state.value) AS c
    WHERE json_extract(c.value, '$.place') IS NOT 'olive_grove'), '[]')
  WHERE key = 'contracts' AND json_valid(value);
