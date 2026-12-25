# Antigravity Game Studio Plugin (`agy-game-studio-plugin`)

An agentic, stage-gated game studio built natively as a **Google Antigravity Plugin**. Run an entire multi-project game studio directly on your existing Antigravity subscription—no custom backend, no extra API keys, and no separate desktop wrapper required.

---

## What It Bundles

* **12 Specialized Persona Agents (`agents/`):** Discoverable in `/agents` and callable via `invoke_subagent`.
* **5 Progressive Workflow Skills (`skills/`):** `game-studio`, `studio-inception`, `studio-creative`, `studio-development`, and `studio-production`.
* **Studio Rules (`rules/AGENTS.md`):** Enforces repository layout, art consistency, and manifest-first engineering.
* **Lifecycle Hooks (`hooks.json`):**
  * `SessionStart`: Automatically summarizes your active Studio Hub or Game Repo status on startup (silent outside studio folders).
  * `PreToolUse`: Hard-enforces stage gates so downstream phases cannot start until you explicitly sign off upstream gates.
* **Zero-Dependency Tooling (`scripts/`):**
  * `scripts/studio_cli.py`: Manage Studio Hubs (`studio.json`), standalone Git-backed game repos (`game.json`), manifest validation, gate approvals, stage promotion, and live-ops tickets.
  * `scripts/render_dashboard.py`: Generates self-contained interactive HTML dashboards (**Studio Floor Kanban** and **Creative Storyboard & Asset Review Board** with embedded images and approve/revise feedback export).

---

## Installation

Install directly from GitHub or a local clone using the Antigravity CLI:

```bash
# From GitHub
agy plugin install https://github.com/arthurvaverko/agy-game-studio-plugin

# Or from a local directory
agy plugin install /path/to/agy-game-studio-plugin
```

Or copy/symlink the folder into `~/.gemini/config/plugins/agy-game-studio-plugin/` (global) or `.agents/plugins/agy-game-studio-plugin/` (workspace-only).

---

## Studio & Repository Layout

Your **Studio Hub** (`~/game-studio/`) tracks all games in `studio.json`, while each game lives in its own standalone Git repository (either under `games/<slug>/` or registered as an external repo pointer):

```text
~/game-studio/
├── studio.json                       # Registry of all games & stages
├── dashboards/                       # Rendered Studio Floor HTML snapshots
└── games/
    └── neon-drifter/                 # Standalone Git repo per game
        ├── game.json                 # Current stage & stage history
        ├── 01-inception/             # market-research.md, gdd.md, asset-brief.json, tech-target.json, GATE.json
        ├── 02-creative/              # style-bible.md, moodboard/, storyboards/, assets/{drafts,approved}/, audio/, manifest.json, GATE.json
        ├── 03-development/           # tech-spec.md, tasks.json, src/, tests/, dist/, qa-report.md, bugs.json, GATE.json
        └── 04-production/            # releases/vX.Y.Z/, telemetry/, tickets/TKT-###.json
```

---

## The 12 Studio Personas

| Stage | Persona | Role | Primary Artifacts |
| :--- | :--- | :--- | :--- |
| **Studio** | `studio-director` | Executive Producer orchestrating projects, subagents & stage gates | `studio.json`, `GATE.json`, HTML dashboards |
| **1. Inception** | `market-researcher` | Competitor teardown, player sentiment & differentiation thesis | `01-inception/market-research.md`, `references.json` |
| **1. Inception** | `game-designer` | Core loop, mechanics, MVP scope & asset shopping list | `01-inception/gdd.md`, `asset-brief.json`, `tech-target.json` |
| **2. Creative** | `art-director` | Palette, visual rules, pinned moodboards & consistency audits | `02-creative/style-bible.md`, `moodboard/*.png` |
| **2. Creative** | `storyboard-artist` | 5–6 key-frame storyboards anchored to the Style Bible | `02-creative/storyboards/frame-*.png`, `storyboard.md` |
| **2. Creative** | `asset-artist` | Generates & post-processes sprites/UI/backgrounds, freezes manifest | `02-creative/assets/{drafts,approved}/*.png`, `manifest.json` |
| **2. Creative** | `audio-designer` | Synthesizes SFX & loops, registers audio cues in manifest | `02-creative/audio/approved/*`, `manifest.json` |
| **3. Development** | `lead-architect` | Technical architecture, milestone tasks & manifest-wired scaffold | `03-development/tech-spec.md`, `tasks.json`, `src/` |
| **3. Development** | `gameplay-dev` | Core loop, controls, HUD, audio, telemetry & unit tests | `03-development/src/`, `tests/`, `dist/` |
| **3. Development** | `qa-playtester` | Automated & live interactive playtesting against GDD criteria | `03-development/qa-report.md`, `bugs.json` |
| **4. Production** | `release-manager` | Pre-flight checks, semantic version tag, checksums & deployment | `04-production/releases/vX.Y.Z/` |
| **4. Production** | `live-ops-analyst` | Scheduled health/telemetry digests & loop-back patch tickets | `04-production/telemetry/`, `tickets/TKT-###.json` |

---

## Quick Start

1. Open Antigravity and ask:
   > *"Initialize my Game Studio hub at `~/game-studio` and start Inception for a top-down synthwave arcade racer called Neon Drifter."*
2. Review Gate 1 (`market-research.md` + `gdd.md`) and say **"Approve Gate 1 and move to Creative."**
3. Review storyboards and sprite drafts in the generated interactive HTML **Creative Review Board**, request revisions on anything you want tweaked, and approve Gate 2 to lock `manifest.json`.
4. Let Development build and QA-verify the playable game, approve Gate 3, and ship through Production!

---

## Running Plugin Tests

```bash
python3 -m unittest discover -s tests -v
```
