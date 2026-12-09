# Pantheon

(Formerly called The Matrix. The folder on disk is still `Matrix`.)

A small pixel village where ten LLM agents live, remember, trust, argue, trade, vote and look
after each other, turn by turn. It recreates the **Emergence World** experience (Emergence AI,
2026) on top of the memory and trust systems built for the **Long Horizon Telegram Agent**
(`C:\Users\crims\Desktop\HyenaBot`).

Status: **phases 0 to 6 and the phase 8 options are built**.
Phase 7, the 3-day and 15-day runs with tuning, is what remains.

## Run it

1. `uv sync`
2. Set `PANTHEON_NVIDIA_API_KEYS` in `.env` to a JSON list (see `.env.example`), or copy a
   single key from HyenaBot's registry once:
   `uv run python -m scripts.import_key` (the key is stored in `app/data/registry.db`, never
   printed). Matrix rotates keys between agent turns and can fail over within a turn after a 429.
   Each key is paced at `PANTHEON_LLM_RATE_LIMIT_RPM`. Add more than one key only if each has
   its own quota you are entitled to use (separate accounts or projects you may use); using
   several keys of one account to get past its rate limit may break the provider's terms.
3. `uv run python -m app.main` (or `run_pantheon.bat`). Host and port come from
   `PANTHEON_WEB_HOST` and `PANTHEON_WEB_PORT` (default 127.0.0.1:8090).
4. Open http://127.0.0.1:8090 for the Viewer and http://127.0.0.1:8090/desk for the Desk.
   The world starts paused: press play, or step one hour at a time.

Tests: `uv run pytest`. Lint: `uv run ruff check .`. Data lives in `app/data/` (git-ignored).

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
