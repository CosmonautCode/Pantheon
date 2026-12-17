# Changelog

All notable changes to Pantheon are in this file.

Versioning: Pantheon is in alpha, so every version is 0.x until 1.0.0 is reached. Each feature
branch merged into `main` starts a new minor version (0.4.0, 0.5.0). Each fix branch merged into
`main` on its own is a patch version (0.4.1). Work committed straight to `main` before the first
feature branch is in 0.0.1 and 0.1.x, one version for each milestone. Dates are commit dates.

## [0.4.1] - 2026-12-14

Merge of `fix/watch-ledger`.

### Fixed
- Civic life: the Watch House ledger shows one card per complaint. A head line gives who
  complained against whom, the state (open, upheld or dismissed) and the day. The complaint and
  the Warden's ruling follow on full lines. Before, a long ruling squeezed the complaint into a
  column one or two words wide.

### Changed
- The main menu shows "Alpha 0.4.1" (`APP_VERSION` in `app/config.py`).

## [0.4.0] - 2026-12-14

Merge of `feat/desktop-bridge` (with `fix/acting-vs-waiting`).

### Added
- The desktop bridge (plan 33). The desktop window opens the pages as files and calls the app
  in the same process, through the pywebview bridge. The app opens no network port for its UI,
  so other programs and web pages on the computer can no longer call it.
- Live events reach the desktop window in batches, at most every 100 ms.
- The desktop app keeps the window's own storage between launches (the music choice, folded
  badges), in `webview` in the app data folder.
- WebView2 DevTools (F12) in the desktop app when `PANTHEON_LOG_LEVEL=DEBUG`.
- Insights: in the desktop app, "Export the event log" opens a save dialog.

### Changed
- The pages use relative paths. Browser mode (`python -m app.main`) serves them at their file
  paths, `/menu/menu.html` and `/viewer/index.html`. `/`, `/sim` and `/desk` redirect there.
- The Settings page has the Music card only.
- Dynamic mode: a villager who waits outside a busy place is shown as waiting, not acting, for
  example "5 villagers are acting, 1 is waiting outside the Market."

### Removed
- The read-only watch server: its setting, its port, the `READ_ONLY` setting and its Settings
  fields.

### Fixed
- The status line could show more villagers acting than the dynamic-mode cap. The extra
  villagers were walkers waiting at a door, which send nothing to the model.

## [0.3.0] - 2026-12-14

Merge of `feat/dynamic-mode`.

### Added
- Round mode (plan 31). A simulation plays its rounds in one of two modes:
  - **Turns**: one villager acts at a time, in the same order as before.
  - **Dynamic**: villagers at different places act at the same time. Villagers at the same place
    still take their turns in order, and reactions and conversations stay at their place.
- A choice of how many villagers act at the same time in dynamic mode (1 to 8, default 2).
- The Round mode card on the New simulation screen, and on the AI page inside a simulation, to
  the right of the NVIDIA card. A note under Dynamic says how many villagers this computer or
  key set can run at the same time.
- The Viewer status line shows "{n} villagers are acting." when more than one acts.
- Local engine: in dynamic mode the engine runs one slot for each villager that acts at the same
  time, up to what the graphics card memory holds. A change of mode restarts the engine when the
  slot count changes, after the turns now running finish.

### Changed
- `end_turn` no longer uses one of the turn's actions. A turn that has used all its actions can
  still end and keep its plan. A turn now gets one action fewer, as the extra action that was
  kept for `end_turn` is gone.

### Fixed
- A villager that walks to a busy place gives its slot back while it waits, so villagers at
  other places can act.
- Two villagers that walk past each other into each other's place no longer wait for each other
  forever.
- Esc menu > Settings: the Back button lines up with Save settings.
- Town > Chamber: the vote bars of the proposals line up. The proposal text has a fixed
  four-line box, and the full text shows when you hover over it.

## [0.2.0] - 2026-12-14

Merge of `feat/ai-page`, which also brought in `feat/player-and-llm-improvements`,
`feat/system-live-logs` and `fix/free-refused-actions`.

### Added
- Play as a villager (plan 27). Join the island with a name and a colour, and get a body like
  the villagers. Each round the world waits for your turn. You use the villagers' own tools.
- AI providers (plan 28): NVIDIA, Local or Hybrid. Local models run on this computer through
  a bundled `llama-server` engine.
- The AI page, on the main menu and the Esc menu. It shows the provider, the keys, the local
  models and the engine. It can download the engine and the models. A first visit shows a tour
  of the page.
- Recommended models that follow this computer's hardware. Qwen3.5-4B is Recommended and
  MiniCPM5-2B is Fastest.
- Local engine speed (plans 29 and 30): a CUDA pack on NVIDIA graphics cards, thinking off by
  default, saved prompts and a shared prompt start. The engine also runs on a processor alone.
- Insights > System: a Live logs section with the provider's back-offs and the key failovers
  after an HTTP 429, newest first.
- Esc menu > Load: opening a simulation with no AI provider set up says so, with a Set up AI
  button.

### Changed
- An action that the world refuses gives the action back, up to 5 times a turn. Wrong guesses
  no longer use up the turn's actions.
- Esc goes back one layer on every menu page. In the map editor, Esc first picks the select
  tool.
- With no graphics card, the AI page warns that a local model is very slow.

### Fixed
- A key added or removed during a run no longer stops a round.
- The engine goes back to the graphics card after a late crash, and it stops when the app stops.
- A second engine start during a first start no longer moves the model to the processor.
- Kettle: the cook is told that the shelf is sold with `buy_meal`.

## [0.1.5] - 2026-12-11

### Added
- Olive Grove and Press: Jonas's second field on Lemonos and Mancia. Shifts make olives and
  olive oil, which the boat buys.
- Insights: 15 more charts across every topic. "Who is worst off now" shows each villager's
  lowest need by name.

### Fixed
- Esc menu: fast presses no longer stack menus, and the clock always matches the menu.
- Payroll: a public servant is paid only for shifts at their own post.

## [0.1.4] - 2026-12-10

### Added
- Desk UI polish: no page scrolls as a whole, and panels scroll inside themselves.
- Mancia, a third map: a long island with an east bay.
- The main menu backdrop: a statue in ASCII, with slow camera shots.
- The editors: a map editor and an agent editor on the main menu, with a library of maps and
  agents as files.
- Insights (was Metrics): a Society health scorecard, topic tabs and charts that fit the window.
- Overseer: a game-style effects menu in the Pantheon style, with an ASCII Lady Justice.
- New simulation: choose the starting mayor, treasurer, councillors and laws.
- An "Are you sure?" popup before deleting, removing keys, or leaving with unsaved changes.
- The desktop app: Pantheon in its own window (pywebview), and a one-file `Pantheon.exe` with a
  splash screen and a temple icon.
- The Statue of Themis: villagers pray to a higher power.
- Death and burial: health 0 is final, and 48 hours at no energy also kills.
- Theme music on the main menu and, quieter, in a simulation, with controls in Settings.
- Lemonos: the Lemnos map with a new layout made in the editor.
- The Mayor becomes the Governor, and the nation starts as the Lemonos Republic.
- The Government Hall (was the Town Hall), and the Town page as one stone hall with the Chamber.
- A proprietary licence.

### Changed
- Memory search and Insights queries are faster on long runs.
- Pages and scripts are served with no-cache, so new pages never run with old scripts.
- No coloured accent stripes in the UI.

### Fixed
- At start, a program that holds the app's port is stopped, and the stop is logged.

## [0.1.3] - 2026-12-09

### Added
- More than one NVIDIA key. Each key has its own rate limit, keys rotate between turns, and a
  turn moves to another key after an HTTP 429.
- A backpack, more food and changed starting stock.
- Simulation settings stored in the database, app settings with encrypted keys, and simulations
  as folders.
- The main menu, the New simulation screen, the Esc menu and the Settings page.
- Start scripts and a Getting started guide.
- The Town page as a Town Hall, and cash by villager as a ring chart.

### Changed
- All defaults are in `app/defaults.py`.
- Money moves only at the island's edge.

### Fixed
- Rate limiting of requests per minute.
- Layering of the code, and startup and shutdown.

## [0.1.2] - 2026-12-04

### Added
- The east quarter: Tavern, Bank, Graveyard and Black Market, with new villagers and homes.
- Plan 14: sleep, work and wages for all, Treasury salaries, Bank loans, upkeep, public jobs,
  reputation, society health, council and budget, elections and regimes, laws with fines,
  a calendar, families, cooking and building materials.
- A closed economy (plan 15): money moves only between accounts and through the boat. Shifts
  make goods, wages are paid daily, and the boat imports and exports with customs.
- Finch, Kodi and Waffles join the island.

### Changed
- Votes happen at the Town Hall, and a majority of the votes cast decides.

## [0.1.0] - 2026-12-04

### Added
- Halden island in 2.5D: an isometric Viewer with a free camera, a harbour with a supply boat,
  and a live turn stream.
- The Pantheon single page with Desk tabs, god tools and charts.
- Romance and relationship colours, building condition and repair, and weather with forecasts.
- An island nation with mayor powers, the Overseer on the island, and a choice of map.
- Save, load and new simulations.
- The Lemnos map, traced from OpenStreetMap, with Myrina as the main town.
- The Timeline tab with scripted events.
- A Market with limited stock that the supply boat restocks.
- A pistol for the watchman.

## [0.0.1] - 2026-12-04

The first version of the village.

### Added
- The repository, house style, databases and a registry of ten villagers.
- The world core, the turn engine, villager minds, the Viewer and the Desk.
- Needs, credits, items, work and place tools.
- Agent-to-agent offers, commitments, jobs, letters and conversations.
- The Town Hall, the Clerk, the Warden, conflict, events, projects and the Press.
- Metrics, a trust matrix, the Town and Economy pages and a log export.
- Groups, appeals, voted recipes, world events, replay and models per villager.
