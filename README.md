# The Matrix

A small pixel village where ten LLM agents live, remember, trust, argue, trade, vote and look
after each other, turn by turn. It recreates the **Emergence World** experience (Emergence AI,
2026) on top of the memory and trust systems built for the **Long Horizon Telegram Agent**
(`C:\Users\crims\Desktop\HyenaBot`).

Status: **planning**. Nothing is built. Read the documents in order.

| # | Document | What it decides |
|---|---|---|
| 00 | Goal and research | What we are building, what Emergence World did and found, what we copy and what we change |
| 01 | Architecture | Process, services, data stores, and how the HyenaBot memory and trust code is reused |
| 02 | World and locations | The village map, its 14 locations, what each one unlocks, time, weather |
| 03 | Turn engine | Turn types, scheduling, budgets, the turn pipeline, reactions, conversations, cost |
| 04 | Agents, health and economy | The ten villagers, health and needs, death and recovery, credits, items |
| 05 | Agent to agent | Every way agents affect each other, consent, promises, governance, conflict, loop guards |
| 06 | Tool catalogue | Every tool: tier, where it works, cost, effect |
| 07 | Memory and trust in the world | The nine prompt layers, stores and relationship model, adapted to a world |
| 08 | Viewer and observability | The pixel viewer, the control desk, metrics, logs, replay |
| 09 | Phases, decisions and risks | Build order, decisions for you, risks, cost estimate |
| | Tracking | Task table (filled once the plan is approved) |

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
