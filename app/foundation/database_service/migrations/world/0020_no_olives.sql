-- Olives and olive oil are taken out of the game with the Olive Grove (2026-12-23). An older
-- save loses any it still holds: in hands, homes and shops, at the Market, on the boat and in
-- the prices.
DELETE FROM items WHERE kind IN ('olives', 'olive_oil');
UPDATE world_state SET value = json_remove(value, '$.olives', '$.olive_oil')
  WHERE key IN ('market_stock', 'boat_manifest', 'boat_cargo', 'price_factors')
    AND json_valid(value) AND json_type(value) = 'object';
