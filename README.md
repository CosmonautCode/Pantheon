# Pantheon

**Proprietary software. Copyright (c) 2026 CosmonautCode. All rights reserved.**
You may not copy, modify, distribute or use this software without written permission.
See [LICENSE](LICENSE).

(Formerly called The Matrix. The folder on disk is still `Matrix`.)

A small pixel village where ten LLM agents live, remember, trust, argue, trade, vote and look
after each other, turn by turn. It recreates the **Emergence World** experience (Emergence AI,
2026) on top of the memory and trust systems built for the **Long Horizon Telegram Agent**
(`C:\Users\crims\Desktop\HyenaBot`).

Status: **phases 0 to 6 and the phase 8 options are built**.
Phase 7, the 3-day and 15-day runs with tuning, is what remains.

## Getting started

### Testers: the desktop app

1. You get Pantheon in one of two forms (see [Build the desktop app](#build-the-desktop-app-exe)):
   - **One file, `Pantheon.exe`:** put it anywhere, for example on the Desktop.
   - **A folder, `pantheon`:** unzip it and keep every file in it together.
2. Double-click `Pantheon.exe` (the one file) or `pantheon\pantheon.exe` (in the folder).
   Pantheon opens in its own window, not in a web browser. The one file first shows the temple
   logo for some seconds while it unpacks itself.
   If Windows shows "Windows protected your PC", choose **More info**, then **Run anyway**
   (the app is not code-signed yet). On Windows 10 you may need the free Microsoft Edge
   WebView2 runtime. Windows 11 already has it.
3. Open **Settings**, add your NVIDIA key (build.nvidia.com) and press **Test**. Keys are
   stored encrypted on your computer and never shown in full. Add more than one key only if
   each has its own quota you are entitled to use. Several keys of one account used to get
   past its rate limit may break the provider's terms.
4. Choose **New simulation**: pick a map (a preview shows on the left), name the simulation,
   choose the villagers and adjust any setting on the right, then press **Start**. The island
   opens paused: press play.
5. Press **Esc** at any time for the menu: Resume, Save simulation, Settings, Back to main menu.
   **Load simulation** and **Continue last** bring a simulation back where it left off.

The desktop app keeps its data in `%LOCALAPPDATA%\Pantheon`.

### From source (owner and approved developers only)

You need [uv](https://docs.astral.sh/uv/).

- In a browser: `uv run python -m app.main`, then open http://127.0.0.1:8090.
- In its own window: `uv run --group desktop python -m app.desktop`.

From source, everything is stored in `app/data/` (git-ignored): `app.db` holds the app settings and keys,
and each simulation has its own folder under `app/data/simulations/` with its world, villagers,
settings and saves. To share a run with others, switch on the read-only server in Settings and
restart; it serves a watch-only view (no controls, no private data) on its own port.

A `.env` file still works and overrides Settings (see `.env.example`), for anyone who prefers
it. Upgrading from a version before simulations had their own folders removes the old single
world once (copy `app/data/` first if you want to keep it).

Developers: `uv sync`, tests `uv run pytest`, lint `uv run ruff check .`. Every setting a new
simulation starts from is in `app/defaults.py`.

### Build the desktop app (.exe)

There are two builds. Both run the same app, keep their data in `%LOCALAPPDATA%\Pantheon`, need
no Python on the tester's computer, and carry no `.env` and no keys.

| | Folder build | One-file build |
|---|---|---|
| Spec | `pantheon.spec` | `pantheon_self_contained.spec` |
| Build | `uv run --group desktop --group dev pyinstaller pantheon.spec --noconfirm` | `uv run --group desktop --group dev pyinstaller pantheon_self_contained.spec --noconfirm` |
| Output | the folder `dist\pantheon\` | the file `dist\Pantheon.exe` (about 230 MB) |
| Run | double-click `dist\pantheon\pantheon.exe` | double-click `dist\Pantheon.exe` |
| Send to a tester | zip the whole `dist\pantheon\` folder | send the one file |
| Start | fastest | about 30 s: it unpacks itself first, with a logo splash |

**Folder build.** `pantheon.exe` needs the `_internal` folder next to it. Do not move the exe out
of the folder. Make a shortcut to it instead.

**One-file build.** Each start unpacks about 500 MB to `%TEMP%\_MEI...`, and closing the window
removes it. A crash or a forced stop leaves that folder behind. The next start of Pantheon
removes the folders it left (`app/foundation/common_service/unpacked.py`): only Pantheon's own
folders, only ones older than 10 minutes, and never one a running copy uses. Other programs'
`_MEI` folders are never touched.

To change the logo, or the splash of the one-file build, edit `scripts/make_icon.py` and run
`uv run python -m scripts.make_icon`.

## Licence

Pantheon is proprietary. It is not open source and it is not free to use, copy, modify or
distribute. A tester may use a copy received from the owner only for the testing asked for,
and may not share it. The full terms are in [LICENSE](LICENSE). The third-party open-source
components that Pantheon uses stay under their own licences.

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
1. Folder build: pantheon.exe plus its supporting files

uv run --group desktop --group dev pyinstaller pantheon.spec --noconfirm

- Output: the folder dist\pantheon\, holding pantheon.exe and its _internal folder.
- To run it: double-click dist\pantheon\pantheon.exe.
- To send it: zip the whole dist\pantheon\ folder. The exe needs _internal next to it.

2. Self-contained build: one .exe, nothing beside it

uv run --group desktop --group dev pyinstaller pantheon_self_contained.spec --noconfirm

- Output: the single file dist\Pantheon.exe, about 230 MB.
- To run it: double-click dist\Pantheon.exe. The temple splash shows for about 30 seconds while it unpacks, then the window opens.
- To send it: just that one file.