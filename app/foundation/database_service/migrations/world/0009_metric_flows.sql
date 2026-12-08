CREATE TABLE metric_flows (
  round INTEGER PRIMARY KEY,
  food_produced INTEGER NOT NULL DEFAULT 0,
  food_consumed INTEGER NOT NULL DEFAULT 0,
  money_spent INTEGER NOT NULL DEFAULT 0,
  money_earned INTEGER NOT NULL DEFAULT 0
);
