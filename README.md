# Pantheon

(Formerly called The Matrix. The folder on disk is still `Matrix`.)

A small pixel village where ten LLM agents live, remember, trust, argue, trade, vote and look
after each other, turn by turn. It recreates the **Emergence World** experience (Emergence AI,
2026) on top of the memory and trust systems built for the **Long Horizon Telegram Agent**
(`C:\Users\crims\Desktop\HyenaBot`).

Status: **phases 0 to 6 and the phase 8 options are built**.
Phase 7, the 3-day and 15-day runs with tuning, is what remains.

## Getting started

You need [uv](https://docs.astral.sh/uv/) and an NVIDIA API key (build.nvidia.com).

1. Download or clone this folder.
2. Start it: double-click `run_pantheon.bat` on Windows, or run `./run_pantheon.sh` on macOS
   or Linux. The first start installs what it needs with `uv`.
3. Open http://127.0.0.1:8090. You land on the **main menu**.
4. Open **Settings**, add your NVIDIA key and press **Test**. Keys are stored encrypted on this
   computer and never shown in full. Add more than one key only if each has its own quota you
   are entitled to use; several keys of one account used to get past its rate limit may break
   the provider's terms.
5. Choose **New simulation**: pick a map (a preview shows on the left), name the simulation,
   choose the villagers and adjust any setting on the right, then press **Start**. The island
   opens paused: press play.
6. Press **Esc** at any time for the menu: Resume, Save simulation, Settings, Back to main menu.
   **Load simulation** and **Continue last** bring a simulation back where it left off.

Everything is stored in `app/data/` (git-ignored): `app.db` holds the app settings and keys,
and each simulation has its own folder under `app/data/simulations/` with its world, villagers,
settings and saves. To share a run with others, switch on the read-only server in Settings and
restart; it serves a watch-only view (no controls, no private data) on its own port.

A `.env` file still works and overrides Settings (see `.env.example`), for anyone who prefers
it. Upgrading from a version before simulations had their own folders removes the old single
world once (copy `app/data/` first if you want to keep it).

Developers: `uv sync`, `uv run python -m app.main`, tests `uv run pytest`, lint
`uv run ruff check .`. Every setting a new simulation starts from is in `app/defaults.py`.

## The idea on one page

```
                 ┌──────────────────── the village (one process) ───────────────────┐
  you ── viewer ─┤  map + 14 locations ── world state (time, weather, items, laws)  │
  (pixel canvas, │        │                                                          │
   control desk) │   turn engine ── picks the next agent ── builds its prompt        │
                 │        │            (nine layers: soul, rules, tools, where,      │
                 │        │             who, people, memories, recently, to-do)      │
                 │        v                                                          │
                 │   agent turn: think ─> tools (gated by place, health, credits)    │
                 │        │                                                          │
                 │        v                                                          │
                 │   world resolves effects ─> events ─> overhearers react          │
                 │        │                                                          │
                 │        v                                                          │
                 │   memory + trust update (HyenaBot systems, one store per agent)   │
                 └───────────────────────────────────────────────────────────────────┘
```
