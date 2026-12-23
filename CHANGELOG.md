# Changelog

All notable changes to Pantheon are in this file.

Versioning: versions before 1.0.0 were alpha releases. Each feature
branch merged into `main` starts a new minor version (0.4.0, 0.5.0). Each fix branch merged into
`main` on its own is a patch version (0.4.1). Work committed straight to `main` before the first
feature branch is in 0.0.1 and 0.1.x, one version for each milestone. Dates are commit dates.

## [1.0.0] - 2026-12-23

Merge of `feat/1.0.0`. The first full release: Pantheon is no longer in alpha.

### Added
- Seasons: a year of four 8-day seasons. Harvests follow the season. Winter brings cold as a
  need, firewood and a village woodpile, and coats on the boat.
- Snow on the map. Every winter starts with a day of snow. In winter the snow only builds up
  and lies until spring. Ground, roofs, ledges, awnings, trees, the café's umbrellas, the
  hedges, the quay and the pier turn white. The fountain and the birdbath freeze. Falling snow
  stays in place when the camera pans.
- Living politics and trials: the Clerk names real problems and offers laws as answers.
  Candidates make promises that the game checks, debate, and get a poll in the paper.
- Occasions and the Story Director: a wedding, a funeral, an opening or an inauguration
  follows a marriage, a burial, a finished place or an election.
- Ambitions, rumours and reputation. Each villager wants one thing that the game can measure.
- Rewind and branch: the world is kept each village night at 04:00. A branch starts a new
  simulation from any kept night.
- Scenarios: Last Light, The Usurper, Two Houses, Plague Ship and The Long Winter. Each is a
  start to play through and watch, with no goal. Every scenario starts with all 18 villagers.
  Each scenario card has its own small scene and colour.
- The Chronicle and cinema mode: the camera goes to what matters most. The run is a book with
  portraits and pictures.
- Businesses: each shop has its own till for its sales, stock and staff.
- Made things are plain, good or fine, by the maker's crafting skill.
- Animals: the Farm's goats and hens give milk and eggs. Strays come on the boat to be adopted.
  Pets follow their owners. Gulls and a dolphin at the Harbour.
- Diplomacy, in place of the Abroad tab: Malden (the Free Traders) and the Altis Federation.
  - Our relation with each nation is on a bar from -100 to +100, in seven levels from Hostile
    to Allied. The level sets the price and the wait for aid from Altis.
  - Altis has random events: war, a good harvest, a strike and a plague. They change prices,
    boat loads and aid.
  - Altis writes letters: a war levy, a free arms shipment in war, treaty offers, a levy, a
    grant and a survey.
  - The M16, a new item. An arms shipment brings 4 to the Government Hall, and the governor
    decides who gets them.
- The island's name follows its government: the Lemonos Republic, the Greater Lemonos State
  under a dictatorship and the People's Union of Lemonos under communism.
- Sharing: a villager, a map or a scenario is one small file. A whole simulation is one
  `.pantheon` file. A file from someone else is shown and checked before it is added.
- Comfort settings: text size, colour-blind chart colours, less motion and sound captions.
- Keyboard use on the world page: Space or P pauses, comma and full stop change the speed,
  [ and ] step through the villagers, 1 to 0 open the tabs and ? lists every key.
- A save keeps a copy of each database before an update migrates it.
- Any AI provider that speaks the OpenAI format. The AI page offers NVIDIA, OpenAI, Google
  Gemini, Anthropic, xAI, DeepSeek, Mistral, Ollama, LM Studio or a custom address. Each
  provider keeps its own keys, address and model. "List models" asks the provider which models
  it serves. Each request is shaped to what the provider accepts.

### Changed
- Lemonos has a new map layout. The Farm is bigger (14 x 7), north of the Park, with a fenced
  paddock.
- Under a ruler, a proposal becomes a request that the governor grants, refuses or lets lapse.
- The Chamber always shows one whole proposal on the floor.
- "Mainland" is now "Altis" everywhere. Kastri is now Malden.
- The main menu shows "1.0.0" (`APP_VERSION` in `app/config.py`).
- Building budgets are what the work costs: the materials at the Market price, and every work
  hour at the builders' wage and the foreman's. The proposal sets both wages (`foreman_wage`),
  and the foreman's is usually higher. The budget goes into a public works account, which is
  counted in the money on the island. It pays the deliverers, the builders and the foreman,
  and what is left goes back to the Treasury. Public works show each project's budget and
  where the money went.
- A building project can be cancelled, by the governor at the Government Hall or by a vote
  (`cancel_construction`). The unspent budget goes back to the Treasury. The material not yet
  built in goes to the Government Hall's store, and the next project uses it first.
- The licence: Pantheon is free to download from its GitHub repository and to use. Nobody may
  change, redistribute or rework it, or claim it as their own. The README is written for the
  public release, with a flight over the island and screenshots.

### Removed
- The Olive Grove, olives and olive oil. An older save loses any olives that it still holds.
- Scenario goals, medals and achievements, and the scenario card over the map.
- The Lab.
- Cinema mode (the cinema button and the C key). The record button stays.
- Sounds that repeat: a burning place makes no sound, and hammering, the helicopter's rotor
  and zombie groans play once, when a villager works a site, a helicopter lands or a zombie
  comes. The fire bell, the siren and shots play once, as before.

### Fixed
- The map stays drawn after another tab is shown.
- Villagers in the Park stay in front of the hedge and the benches.
- Animals are there as soon as a world is made or opened.
- Every "While you were away" card has a picture, also for a reached ambition.
- Altis's M16s are real items in the Government Hall's store, so they show on its card. An
  older save's rifles move there once.
- Replay ends cleanly. The button reads "back to live" while you replay, and the bar's newest
  hour, Esc and resume also end it. The orange outline and the bar no longer stay after a
  replay. An hour still loading when the replay ends no longer brings it back.
- Villagers in the Graveyard and at the Farm are no longer drawn behind the railings and fences
  they stand in front of.
- Building sites: each site is called after what will stand there ("the Fire Station building
  site"), and `go_to` finds it by that name. The contracts say where each site is, how many
  work hours are done, and the next step. When the materials are all in, villagers are told
  that only work is left and to use `build_here`. Villagers can deliver and build as soon as
  they reach a site, not only from the next hour.

## [0.5.0] - 2026-12-17

Merge of `enhancements` (with `feat/enhancements`, `feat/disasters-and-building`, `feat/skills`
and `fix/food-reaches-people`).

### Added
- Disasters:
  - Fire. A burning building has a fire level that grows each hour, burns the building down,
    scorches the people there and can spread to buildings within 2 tiles. Villagers fight it
    with buckets (`fetch_water`, `douse_fire`). `set_fire` is arson, a crime. A random fire
    has a 10% chance each day, 20% in a heatwave. Kitchens and houses catch fire more often.
  - The village knows about a fire: people at or near it see it at once, and the alarm reaches
    everyone (at night, an empty building is seen only when the fire is big).
  - Fire insurance at the Bank, for shops, houses and public buildings. The premium is 2% of
    the rebuild cost a week. After a fire the Bank pays the share that burned. Arson by the
    insured pays nothing.
  - The zombie outbreak. Only the Overseer starts and ends it. A bitten villager turns within
    the hour. Zombies follow the loudest noise they hear and cannot get into a boarded-up home.
    Everyone at the place reacts before a zombie attacks. One shot or three punches put a
    zombie down.
  - Boarding up: a villager can board up their home and must take the boards down to leave.
  - Overgrowth. Places and roads that nobody uses grow over. Heavy overgrowth wears buildings
    down. `clear_weeds` cuts it back.
  - Evacuation: leaving the island by helicopter or on the morning boat. How it starts depends
    on the government (a vote, an emergency order or a decree).
  - Watch the island: after a world ends, hours play quickly with no villager turns, so you can
    see the island decay.
- Aid from the Mainland by helicopter: medics, firefighters, soldiers and food crates. The
  governor calls it at the Radio Station or the Government Hall and the Treasury pays. It needs
  a Helipad and lands 2 hours later (a storm grounds it). The Overseer can send aid at once and
  free. The governor is told at once when aid arrives and gives the crews their orders.
  - Crews of four walk from the helicopter to the job and back. The helicopter waits for them.
  - Soldiers stay 48 hours. Orders: spread out, patrol, guard, arrest, enforce the curfew,
    clear a place of zombies, or shoot a villager. They fire at zombies until a place is clear,
    also when they land. To arrest or shoot a villager, they search for them, the villager's
    home first.
- New places: the Fire Station, the Helipad and the Radio Station. At the Radio Station a
  villager orders goods for the next boat (wholesale price plus a 20% fee).
- Building. The governor opens a contract for a new place, or to rebuild a destroyed one at
  half the cost. The foreman picks one of three free sites, which the game names in plain
  words. Anyone delivers materials and works at the site for the contract's wage. The Overseer
  can place a building, with a live outline of where it will go.
- Building condition is shown on the map: fine, worn, damaged, unsafe, a ruin, or destroyed.
  Walls fade, windows are boarded up, roofs open and ruins lie in rubble. A building below
  condition 10 is closed. At 0 it is destroyed and must be rebuilt.
- Map: helicopters, soldier, gun and tool models, fire, building sites and boarded homes.
- World sounds, on at half volume by default. Zombie groans are recordings (CC0, by saturn91).
- Crime and arrest. Witnesses report a crime to the constable or the watchman. An officer must
  find and arrest the suspect, and the Warden rules within the hour after the arrest. A crime
  nobody reports, or a suspect nobody catches, goes unpunished.
- Skills matter. Every level of medicine, farming, crafting, cooking, writing and trading
  brings something. Work teaches a skill slowly, study at the Library teaches it fast, and
  villagers are told what each skill is good for.
- The end of a world. When no villager is alive, the world pauses and a popup shows the run's
  stats, with small charts. From it you can go back to the menu, look around, save the stats,
  revive a villager, bring a newcomer, or let the world run on empty. The save list says
  "ended on day N".
- The Overseer brings people in and takes them out, at any time:
  - Bring in a newcomer from the character library. It arrives on the pier by charter boat.
  - Revive a dead villager. It wakes at the Graveyard.
  - Take a villager away: this removes them, or a dead body, from the simulation.
  - A newcomer takes an empty house. If none is free, it may pay a resident to share, or
    leaves on the boat after 48 hours. Upkeep is per house, split among its residents.
- Government presets for a new simulation: Default, Democracy, Communism and Dictatorship, each
  a box in its own colour, with editable starting laws. Any law kind can be a starting law:
  bans, curfew, punishments, votes suspended, basic income, state jobs, price caps and wealth
  tax.
- Banners and flags follow the government: red for communism, black for a dictatorship.
- Votes: the Town page shows who voted yes, no or abstain on each proposal and election. A
  villager knows its own votes, and a second identical vote is refused.
- The Anchor serves hot meals from its keeper's shelf, and its keeper cooks there. Its drinks
  have a stock count.
- Work blocks (`start_shift`): a villager works several hours with no model turns. Talking to
  them ends the block. The map marks a villager at work with the hours left.
- Buy orders (`post_buy_order`, `sell_to_order`), with the buyer's money held until a sale.
- The Market trader restocks the stall when the boat docks. Public works on the common field
  are paid by the Treasury while it holds more than €600.
- Walks follow the roads. Villagers have idle poses and work poses. The supply boat is a modern
  cargo ferry that sails in bow first.
- Bottom bar: a dead villager's box is red, with a DEAD label.
- An economy model (`python -m scripts.economy_model`) plays the game's money and food rules
  with no LLM, for testing the economy over many days.

### Changed
- More food and goods: a Farm shift makes 6, an apple harvest 6, a Harbour or Olive Grove shift
  2, and a Workshop shift 2. Every third Workshop shift makes an item for export. A rod catches
  a fish two times in three. The boat buys up to 30 items a day.
- Money: export duty is 10%, the Treasury starts with €2,000, and loan interest is 20%. Wages
  and roles start at €14, and the banker's wage at €12. Tax is counted on a day's takings, so
  small sales are taxed. Hunger is slower while asleep.
- The Kettle's and the Anchor's meal prices follow what is on their shelves.
- The chosen government is in place as soon as a new world opens, not at its first hour.
- Only a storm shuts the Market stalls. Rain leaves them open.
- Walks cost 1 energy, or 2 across the village (was up to 3).
- Older saves keep their own numbers: they get no random fires and no overgrowth, and keep
  their output, exports and duty.
- The main menu shows "Alpha 0.5.0" (`APP_VERSION` in `app/config.py`).

### Fixed
- Hunger hints follow the real stock, so nobody is sent to an empty kitchen. At the Market it
  is clear that food comes from the trader's stall, not from other shoppers.
- A shopkeeper can buy from and eat their own stock. A villager can buy several of one item at
  once.
- Buying with full hands took the money and lost the item. Hands are now checked first.
- `eat` with empty hands inside an open Kettle or Anchor now buys a hot meal. Before, villagers
  called `eat` again and again, or paid the cook and got nothing.
- A refused meal (not enough money) no longer uses up the shelf's food.
- Villagers below 25 energy in the daytime are told to go home and sleep, so fewer faint before
  bedtime. A fainted villager gets hungry at the sleeping rate.
- A death shows at once, also when the world is paused.
- The end-of-world popup did not open. The run's stats failed when nobody was alive. "Days
  lived" was one too high.
- The clock no longer starves the app at top speed when turns fail.
- Villagers walk home before they lie down to sleep. They no longer slide along the road lying
  down.
- Villagers at a busy door no longer vanish behind the building.
- No waves or nods when nobody is there to see them.
- The Overseer tab loads in milliseconds: the database keeps one connection open.
- The agent editor no longer redraws the panel when an agent is saved or deleted.
- New simulation: smoother scrolling in the settings.
- The world-sound groan no longer buzzes.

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
