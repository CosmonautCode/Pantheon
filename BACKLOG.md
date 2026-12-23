# Backlog

Options we keep for later. Each entry has the finding behind it, a short design and the files it
touches. Plans live in `docs/` (not tracked); this file is the long-term scratchpad in the repo.

## O12: a shift that fits the hour

- **Finding.** In the day-4 run, 110 of 241 `work` calls (46%) were refused for lack of minutes.
  A turn has 60 minutes (`app/sim/turn_service/functions/budgets.py`). A shift costs 45
  (`app/world/work_service/functions/tools.py`). After a walk (about 12) or a meal (20), a shift
  does not fit.
- **Design.** `work` takes the minutes that are left, at least 15. Pay and goods are prorated
  (a 30-minute shift pays two thirds). Payroll counts minutes, not shifts.
- **When.** The fallback if work blocks (O11, `start_shift`) fail in real runs.
- **Files.** `work_service/functions/tools.py`, `employment.py`, `economy_service/functions/payroll.py`.

## O2: a minimum-wage law

- **Finding.** Wages are set by employers and by the wage guide. Nothing stops a wage under the
  cost of living (about €10 a day).
- **Design.** Law kind `min_wage {euros_a_day}`. `hire` and the wage guide refuse a lower wage.
  The law-kind list in `law_forms.py` already leaves room for it.
- **Files.** `governance_service/functions/law_forms.py`, `world/work_service/functions/hiring.py`.

## Other end-of-world reasons

- **Finding.** The only end reason today is "every villager is dead" (doc 34, section 3).
- **Design.** More reasons in `ending.check`: a day limit set at creation, a bankrupt Treasury
  for 7 days, a revolt (most villagers sign a petition to dissolve the government).
- **Files.** `sim/turn_service/functions/ending.py`, the New simulation page.

## Sprite art for the villagers

- **Finding.** Villagers and poses are drawn from rectangles (`app/web/viewer/life.js`,
  `poses.js`).
- **Design.** A sprite sheet per look (walk, idle, work, sit, sleep), with the rectangles as the
  fallback.
- **Files.** `app/web/viewer/life.js`, `poses.js`, new `app/web/viewer/sprites/`.

## A public roll call of votes

- **Finding.** Only the overseer sees who voted for what (doc 34, section 1). Villagers learn
  another villager's vote only when told.
- **Design.** A vote rule, `roll_call`. When it is on, the `voted` event text names the choice,
  and `list_proposals` shows the names.
- **Files.** `governance_service/functions/vote_rules.py`, `tools.py`.

## Set aside from 1.0.0

- **Interiors.** Rooms you can see into. After 1.0.0.
- **New trades and the guided start.** Dropped from 1.0.0 for now.
- **Installer and update notice.** After a code-signing certificate.
