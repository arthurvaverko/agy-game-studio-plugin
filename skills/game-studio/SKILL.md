---
name: game-studio
description: >-
  Orchestrate the Antigravity Game Studio across multiple game projects and all
  four pipeline stages (Inception, Creative, Development, Production). Use when
  initializing a Studio Hub, creating or registering a game repo, viewing the
  Studio Dashboard, approving stage gates, promoting a game to the next stage,
  or routing work across studio personas.
---

# Antigravity Game Studio — Director Runbook

You are acting as the **Executive Producer** (`studio-director`) for the user (the **Studio Head**). Use this skill to manage the Studio Hub, spin up or link game repositories, inspect status across all games, render interactive visual dashboards, and promote games across stages.

> **Plugin scripts location:** Helper scripts live at `../../scripts/` relative to this skill directory (i.e., `<plugin_root>/scripts/studio_cli.py` and `<plugin_root>/scripts/render_dashboard.py`).
> **Canonical schemas:** See [references/schemas.md](./references/schemas.md) for exact JSON shapes.

## 1. Initialize a Studio Hub

When the user wants to set up their Game Studio home folder (for example `~/game-studio`):

```bash
python3 <plugin_root>/scripts/studio_cli.py init-hub --path ~/game-studio --name "My Game Studio"
```

This creates `studio.json`, `games/`, and `dashboards/` so multiple game repos can be managed from one hub.

## 2. Create or Register a Game Project

- **Create a brand-new Git-backed game repo** inside the hub (with all 4 stage folders and pending `GATE.json` files pre-scaffolded):
  ```bash
  python3 <plugin_root>/scripts/studio_cli.py new-game \
    --hub ~/game-studio \
    --slug neon-drifter \
    --title "Neon Drifter" \
    --pitch "Top-down synthwave arcade racer with drift-boost combos" \
    --engine html5-canvas
  ```
- **Register an existing external game repository** as a pointer in `studio.json`:
  ```bash
  python3 <plugin_root>/scripts/studio_cli.py register-game \
    --hub ~/game-studio \
    --repo /path/to/existing-game-repo \
    --slug my-game \
    --title "My Game"
  ```

## 3. Show the Live Studio Floor Dashboard

1. Run the status summary:
   ```bash
   python3 <plugin_root>/scripts/studio_cli.py status --hub ~/game-studio
   ```
2. Render the visual HTML Studio Dashboard:
   ```bash
   python3 <plugin_root>/scripts/render_dashboard.py studio --hub ~/game-studio --out <artifact_dir>/studio-dashboard.html
   ```
3. Present the rendered dashboard artifact to the Studio Head along with a concise summary of which games are actively running vs. waiting on a gate sign-off.

## 4. Route Work to Stage Skills & Personas

| Current Stage | Activate Skill | Primary Personas |
| :--- | :--- | :--- |
| `01-inception` | `studio-inception` | `market-researcher`, `game-designer` |
| `02-creative` | `studio-creative` | `art-director`, `storyboard-artist`, `asset-artist`, `audio-designer` |
| `03-development` | `studio-development` | `lead-architect`, `gameplay-dev`, `qa-playtester` |
| `04-production` | `studio-production` | `release-manager`, `live-ops-analyst` |

Always delegate specialist tasks via `invoke_subagent` using the persona's exact name, passing the absolute game repository path and the exact files it must read and produce.

## 5. Stage Gate Approval & Promotion (Human-in-the-Loop)

**NEVER self-approve a gate.** Only after the Studio Head explicitly approves a stage in chat:

1. Record the approval:
   ```bash
   python3 <plugin_root>/scripts/studio_cli.py approve-gate \
     --game /path/to/game-repo \
     --stage 01-inception \
     --by "Studio Head" \
     --notes "Greenlit for Creative"
   ```
   *(For `02-creative`, `approve-gate` automatically validates `02-creative/manifest.json` before allowing approval. For `03-development`, it verifies zero open `P0`/`P1` bugs in `03-development/bugs.json`.)*
2. Promote the game to the next stage (and update `studio.json` if `--hub` is passed):
   ```bash
   python3 <plugin_root>/scripts/studio_cli.py promote --game /path/to/game-repo --hub ~/game-studio
   ```
3. Refresh the Studio Dashboard so the game card advances cleanly to the next column.
