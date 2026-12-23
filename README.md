<div align="center">

<h1><sub><img src="app/web/pantheon.svg" alt="" width="40" height="40" /></sub> Pantheon</h1>

<h3>An island of eighteen AI villagers who live, remember, trade, vote and look after each other.</h3>

<a href="#get-pantheon">Get Pantheon</a> · <a href="#run-from-source">Run from source</a> · <a href="#what-you-can-do">Features</a> · <a href="#setup-guide">Setup guide</a> · <a href="CHANGELOG.md">Changelog</a>

<p>
  <a href="CHANGELOG.md"><img src="https://img.shields.io/badge/release-v1.0.0-d9b45a?style=flat-square&labelColor=27272a" alt="Release 1.0.0" /></a>
  <img src="https://img.shields.io/badge/platform-Windows-0a7ac2?style=flat-square&labelColor=27272a" alt="Windows" />
  <img src="https://img.shields.io/badge/python-3.11+-3776ab?style=flat-square&labelColor=27272a" alt="Python 3.11+" />
  <img src="https://img.shields.io/badge/made%20with-uv-de5fe9?style=flat-square&labelColor=27272a" alt="Made with uv" />
  <img src="https://img.shields.io/badge/built%20on-pydantic--ai-e92063?style=flat-square&labelColor=27272a" alt="Built on Pydantic AI" />
  <a href="LICENSE"><img src="https://img.shields.io/badge/licence-commercial-52525b?style=flat-square&labelColor=27272a" alt="Commercial licence" /></a>
</p>

</div>

<p align="center">
  <img src=".github/readme/hero.webp" alt="A flight over the village of Lemonos: the Harbour, the Market, the Town Square, the Government Hall, the Park and the Farm" width="100%" />
  <br />
  <sub>The village of Lemonos on its first morning. Every villager is a language model that takes its own turn.</sub>
</p>

<p align="center">
  <a href="#get-pantheon"><img src="https://img.shields.io/badge/Get_Pantheon-Windows-d9b45a?style=for-the-badge&labelColor=27272a" alt="Get Pantheon for Windows" height="24" /></a>
  <a href="#setup-guide"><img src="https://img.shields.io/badge/Setup_guide-5_steps-27272a?style=for-the-badge" alt="Setup guide" height="24" /></a>
  <a href="CHANGELOG.md"><img src="https://img.shields.io/badge/What's_new-1.0.0-27272a?style=for-the-badge" alt="What's new in 1.0.0" height="24" /></a>
</p>

Pantheon is a village simulation where every villager is an LLM agent. Eighteen people share a
small Mediterranean island. Each one wakes up, looks around, decides what to do with the hour and
uses real tools to do it: work a shift, buy bread, talk to a neighbour, write in a diary, propose
a law, vote, report a crime or fight a fire. They remember what happened, build trust and grudges,
and the village grows its own history from that. You watch, and when you want to, you step in.

---

## What you can do

<table>
  <tr>
    <td width="50%" valign="top">
      <img src=".github/readme/world.png" alt="The island map with villagers in the village" width="100%" />
      <br />
      <strong>Watch a living island</strong>
      <br />
      An isometric map with a Square, a Market, a Harbour, a Farm and a Government Hall. Pan, turn
      and zoom, or let cinema mode find the action for you.
    </td>
    <td width="50%" valign="top">
      <img src=".github/readme/villager.png" alt="A villager card with needs, goals, relationships and the latest turn" width="100%" />
      <br />
      <strong>Read every mind</strong>
      <br />
      Click a villager for their needs, money, ambition, skills, relationships and diary. The Live
      panel shows each turn as it happens: every thought and every tool call.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <img src=".github/readme/government.png" alt="The Government Hall with its offices and the floor of the house" width="100%" />
      <br />
      <strong>Politics that matter</strong>
      <br />
      Elections, laws, taxes, trials and recalls. A democracy, a dictatorship or a communist state,
      each with its own name, flag and rules.
    </td>
    <td width="50%" valign="top">
      <img src=".github/readme/winter.png" alt="The island under snow in The Long Winter" width="100%" />
      <br />
      <strong>Seasons and snow</strong>
      <br />
      A year of four 8-day seasons. Winter snows: the island turns white, the fountain freezes and
      cold becomes a need that can kill.
    </td>
  </tr>
</table>

<details>
<summary><strong>More screenshots</strong></summary>
<br />
<table>
  <tr>
    <td width="50%" valign="top">
      <img src=".github/readme/scenarios.png" alt="The scenarios page" width="100%" />
      <br />
      <strong>Scenarios</strong>: five stories to start from and watch.
    </td>
    <td width="50%" valign="top">
      <img src=".github/readme/diplomacy.png" alt="The Diplomacy page with Malden and Altis" width="100%" />
      <br />
      <strong>Diplomacy</strong>: Malden and the Altis Federation, treaties, letters and aid.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <img src=".github/readme/setup.png" alt="The New simulation page" width="100%" />
      <br />
      <strong>New simulation</strong>: pick a map, the villagers, the government and its laws.
    </td>
    <td width="50%" valign="top">
      <img src=".github/readme/relationships.png" alt="The Relationships page" width="100%" />
      <br />
      <strong>Relationships</strong>: who trusts whom, and how that changed.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <img src=".github/readme/economy.png" alt="The Economy page" width="100%" />
      <br />
      <strong>Economy</strong>: money, prices, shops, the Treasury and the boat.
    </td>
    <td width="50%" valign="top">
      <img src=".github/readme/menu.png" alt="The main menu" width="100%" />
      <br />
      <strong>Main menu</strong>: new simulation, scenarios, saves, the editor and AI setup.
    </td>
  </tr>
</table>
</details>

<p align="center">
  <img src=".github/readme/winter.webp" alt="A flight over the village under snow in The Long Winter" width="49%" />
  <img src=".github/readme/cinema.gif" alt="Cinema mode following the action" width="49%" />
</p>

### Features

- **Eighteen LLM villagers** — Each has a persona, a job, a home, needs (hunger, energy, health,
  cold) and money. Each turn is built from nine prompt layers: soul, rules, tools, where, who,
  people, memories, recently and to-do.
- **Memory and trust** — Every villager keeps long-term memories with who said what, a nightly
  diary, and a trust level and feeling for every other villager.
- **Ambitions, rumours and reputation** — Each villager wants one thing that the game can measure.
  Stories about people travel in what villagers say.
- **A working economy** — Wages, shops with their own tills, a Market, a supply boat, exports,
  taxes, loans and a Treasury. Made things are plain, good or fine by the maker's skill.
- **Government and justice** — Elections, laws put to the vote, trials, a constable and a warden.
  The Clerk names real problems and offers laws as answers.
- **Occasions** — Weddings, funerals, openings and inaugurations, with the village there.
- **Disasters** — Fire, overgrowth, a zombie outbreak, evacuation by helicopter, and aid flown in
  from Altis.
- **Diplomacy** — Malden and the Altis Federation, with relations from Hostile to Allied, treaties,
  letters, levies and random events abroad.
- **Animals** — Goats and hens at the Farm, strays that come on the boat, pets that follow their
  owners, gulls and a dolphin at the Harbour.
- **Scenarios** — Last Light, The Usurper, Two Houses, Plague Ship and The Long Winter.
- **The Chronicle** — The run as a book with portraits and pictures, and cinema mode that takes the
  camera to what matters most.
- **Rewind and branch** — The world is kept every village night. Start a new simulation from any
  kept night.
- **Step in as the Overseer** — Send thoughts, speak through the statue, give gifts, bring in a
  newcomer, revive the dead, start a disaster, or play your own villager.
- **Share** — A villager, a map or a scenario travels as one small file. A whole simulation is one
  `.pantheon` file.
- **Editor** — Make your own maps and villagers.
- **Comfort** — Text size, colour-blind chart colours, less motion, sound captions and full
  keyboard use.
- **Your choice of AI** — Any provider that speaks the OpenAI format (NVIDIA, OpenAI, Google
  Gemini, Anthropic, xAI, DeepSeek, Mistral, Ollama, LM Studio or your own address), or a local
  model on your own GPU through llama.cpp, or both with automatic fallback.

---

## Get Pantheon

<details open>
<summary><strong>Windows 10 and 11</strong> · desktop app · x64</summary>
<br />

> **Stable · v1.0.0**<br />
> Buy Pantheon from the official Pantheon website (coming soon) and download `Pantheon.exe`.

1. Put `Pantheon.exe` anywhere, for example on the Desktop, and double-click it. The first start
   shows the temple logo for some seconds while it unpacks itself.
2. If Windows shows "Windows protected your PC", choose **More info**, then **Run anyway**. The app
   is not code-signed yet.
3. On Windows 10 you may need the free Microsoft Edge WebView2 runtime. Windows 11 already has it.

The desktop app keeps its data in `%LOCALAPPDATA%\Pantheon`.

> [!NOTE]
> The villagers need an AI provider. See [Choose your AI](#3-choose-your-ai) below.

</details>


---

## Run from source

For people with access to this repository. Buyers use the desktop app above.

```bash
# Clone and enter the project
git clone https://github.com/CosmonautCode/Pantheon.git
cd Pantheon

# Install dependencies (creates a .venv from pyproject.toml and uv.lock)
uv sync

# Run in your browser, then open http://127.0.0.1:8090
uv run python -m app.main

# Or run in its own desktop window
uv run --group desktop python -m app.desktop
```

**Requirements:**
- Python 3.11 or later
- [uv](https://docs.astral.sh/uv/) package manager
- A key for an online AI provider (for example from [build.nvidia.com](https://build.nvidia.com/)),
  Ollama or LM Studio running on your computer, or a GPU for a local model

From source, everything is stored in `app/data/` (not in git): `app.db` holds the app settings and
keys, and each simulation has its own folder under `app/data/simulations/`.

---

## Setup guide

### 1. Install the tools
- **uv**: on Windows `powershell -c "irm https://astral.sh/uv/install.ps1 | iex"`, on macOS or
  Linux `curl -LsSf https://astral.sh/uv/install.sh | sh`. uv can also fetch Python for you.
- **Git**: [git-scm.com](https://git-scm.com/downloads).

Only needed to run from source. Skip this step if you use the desktop app.

### 2. Start Pantheon
Double-click `Pantheon.exe`, or run `uv run python -m app.main` from the project folder.

### 3. Choose your AI
Open **AI** on the main menu.

- **Online.** Choose a provider in the list: NVIDIA, OpenAI, Google Gemini, Anthropic, xAI,
  DeepSeek, Mistral, Ollama, LM Studio, or Custom for any other OpenAI-compatible address. Paste
  the provider's key (Ollama and LM Studio need none), press **List models** and pick a model
  that supports tool calls, then **Save** and **Test the connection**. Each provider keeps its
  own keys. Keys are stored encrypted on your computer and never shown in full. For NVIDIA, sign
  in at [build.nvidia.com](https://build.nvidia.com/), open any model page and choose **Get API
  Key**.
- **Local model.** Pantheon checks your hardware, suggests a model that fits your GPU, and
  downloads the llama.cpp engine and the model for you.
- **Hybrid.** The online provider first, with the local model when a request to it fails.

> **Privacy:** with an online provider, each villager's prompt goes to that provider's API. With
> a local model, Ollama or LM Studio, nothing leaves your computer. Your saves always stay on your computer.

### 4. Start a simulation
Choose **New simulation**. Pick a map, name the simulation, choose the villagers and the
government, and adjust any setting. Press **Start**. The island opens paused: press play.

Or choose **Scenarios** and pick a story to start from.

### 5. Watch and step in

| Key | Does |
|-----|------|
| Space or P | Pause or resume |
| `,` and `.` | Slower or faster |
| `[` and `]` | Previous or next villager |
| 1 to 9, 0 | The tabs across the top |
| W A S D or arrows | Move the camera |
| Q and E | Turn the camera |
| C | Cinema mode |
| Esc | Close a card, or open the menu |
| ? | Every key |

Press **Esc** for the menu: Resume, Save simulation, Settings, Back to main menu. **Load
simulation** and **Continue last** bring a simulation back where it left off.

### Troubleshooting

| You see | Do this |
|---------|---------|
| "No AI provider is set up yet" | Open **AI** on the main menu and set up an online provider or a local model |
| Villagers think for a long time | The hosted model is busy. Choose a slower speed, or use a local model |
| "Windows protected your PC" | Choose **More info**, then **Run anyway** |
| The window stays blank on Windows 10 | Install the Microsoft Edge WebView2 runtime |

---

## How a turn works

```
                 ┌──────────────────── the village (one process) ───────────────────┐
  you ── viewer ─┤  map + its places ─── world state (time, weather, items, laws)   │
  (map, panels,  │        │                                                          │
   Overseer)     │   turn engine ── picks the next villager ── builds its prompt     │
                 │        │            (nine layers: soul, rules, tools, where,      │
                 │        │             who, people, memories, recently, to-do)      │
                 │        v                                                          │
                 │   villager turn: think ─> tools (gated by place, health, money)   │
                 │        │                                                          │
                 │        v                                                          │
                 │   world resolves effects ─> events ─> those nearby react          │
                 │        │                                                          │
                 │        v                                                          │
                 │   memory + trust update (one store per villager)                  │
                 └───────────────────────────────────────────────────────────────────┘
```

---

## For developers

```bash
uv sync                      # install
uv run pytest                # tests
uv run ruff check .          # lint
```

Every setting a new simulation starts from is in `app/defaults.py`. A `.env` file overrides the
app settings (see `.env.example`).

<details>
<summary><strong>Build the desktop app (.exe)</strong></summary>
<br />

Both builds run the same app, keep their data in `%LOCALAPPDATA%\Pantheon`, need no Python on the
player's computer, and carry no `.env` and no keys.

| | Folder build | One-file build |
|---|---|---|
| Spec | `pantheon.spec` | `pantheon_self_contained.spec` |
| Build | `uv run --group desktop --group dev pyinstaller pantheon.spec --noconfirm` | `uv run --group desktop --group dev pyinstaller pantheon_self_contained.spec --noconfirm` |
| Output | the folder `dist\pantheon\` | the file `dist\Pantheon.exe` (about 230 MB) |
| Start | fastest | about 30 s: it unpacks itself first, with a logo splash |

**Folder build.** `pantheon.exe` needs the `_internal` folder next to it. Do not move the exe out
of the folder. Make a shortcut to it instead.

**One-file build.** Each start unpacks about 500 MB to `%TEMP%\_MEI...`, and closing the window
removes it. The next start removes folders that a crash left behind: only Pantheon's own, only
ones older than 10 minutes, and never one that a running copy uses.

To change the logo or the splash, edit `scripts/make_icon.py` and run
`uv run python -m scripts.make_icon`.

</details>

---

## Documentation

| Need | Start here |
|---|---|
| What changed in each version | [CHANGELOG.md](CHANGELOG.md) |
| Ideas for later versions | [BACKLOG.md](BACKLOG.md) |
| Open-source parts and their licences | [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) |
| What you may and may not do | [LICENSE](LICENSE) |

---

## Licence

Copyright (c) 2026 CosmonautCode. All rights reserved.

Pantheon is commercial software. It is not free and it is not open source. A licence comes with
each copy bought from the official Pantheon website. The full terms are in [LICENSE](LICENSE). In
short:

| You may | You may not |
|---|---|
| Play the copy you bought on your own computers | Change the game, or share a changed version |
| Keep backup copies for yourself | Copy, re-upload, resell or share the game or your licence |
| Make and share screenshots, videos and streams, and earn from them | Use its art, music, characters or code in other work |
| Share your own saves, villagers, maps and scenarios | Use it to build or train a competing product or an AI model |

The third-party open-source components that Pantheon uses stay under their own licences (see
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)).

**Disclaimer:** the villagers' words and actions come from language models and can be wrong,
strange or upsetting. Pantheon is a simulation for entertainment and study. Nothing a villager
says is advice.
