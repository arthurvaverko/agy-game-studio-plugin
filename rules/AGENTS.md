---
description: Core rules, folder topology, persona routing, and stage-gate contracts for the Antigravity Game Studio plugin.
---

# Antigravity Game Studio — Studio Rules

These rules apply whenever you are working inside a **Game Studio Hub** (a directory containing `studio.json`) or a **Game Repository** (a directory containing `game.json`). Outside of those directories, stay unobtrusive unless the user explicitly invokes a game-studio skill.

## 1. Repository & Pipeline Layout

A **Studio Hub** tracks multiple games in `studio.json`, where each game points to its own standalone Git repository (either under `games/<slug>/` or at an external repo path).

Every **Game Repository** follows this exact 4-stage folder contract:

```text
<game-repo>/
├── game.json                     # Current stage, metadata, gate history
├── 01-inception/                 # Stage 1: Validate & Specify
│   ├── market-research.md
│   ├── references.json
│   ├── gdd.md
│   ├── asset-brief.json
│   ├── tech-target.json
│   └── GATE.json                 # Gate 1: Greenlight
├── 02-creative/                  # Stage 2: Art Direction, Storyboards & Assets
│   ├── style-bible.md
│   ├── moodboard/
│   ├── storyboards/
│   │   └── storyboard.md
│   ├── assets/
│   │   ├── drafts/
│   │   └── approved/
│   ├── audio/
│   │   ├── drafts/
│   │   └── approved/
│   ├── manifest.json             # Frozen asset contract for Development
│   └── GATE.json                 # Gate 2: Creative Lock
├── 03-development/               # Stage 3: Engineering & QA
│   ├── tech-spec.md
│   ├── tasks.json
│   ├── src/
│   ├── tests/
│   ├── dist/
│   ├── qa-report.md
│   ├── bugs.json
│   └── GATE.json                 # Gate 3: Release Candidate
└── 04-production/                # Stage 4: Release & Live Ops
    ├── releases/
    ├── telemetry/
    └── tickets/
```

## 2. Non-Negotiable Stage-Gate Invariants

1. **Human-in-the-Loop Sign-Off:** The user is the **Studio Head**. Agents NEVER mark a `GATE.json` file as `"approved"` without explicit confirmation from the user in the conversation.
2. **Hard Phase Boundaries:**
   - Do not author production art or storyboards in `02-creative/` until `01-inception/GATE.json` has `"status": "approved"`.
   - Do not write game implementation code in `03-development/` until `02-creative/GATE.json` has `"status": "approved"` AND `02-creative/manifest.json` passes validation.
   - Do not cut a release in `04-production/releases/` until `03-development/GATE.json` has `"status": "approved"` AND `03-development/bugs.json` has zero open `P0` or `P1` defects.
3. **Zero Placeholder Drift:** Development personas (`lead-architect`, `gameplay-dev`) must load visual and audio assets strictly by ID from `02-creative/manifest.json`. If an asset is missing or needs changes, file a revision request back to `02-creative/` instead of inventing untracked placeholders.
4. **Art Consistency First:** Creative artists (`storyboard-artist`, `asset-artist`) must always read `02-creative/style-bible.md` and pass the Art Director's `02-creative/moodboard/*.png` anchors as reference images when generating assets.
5. **Drafts Before Approved:** Never write freshly generated assets directly into `02-creative/assets/approved/` or `02-creative/audio/approved/`. Put drafts in `drafts/`, audit them with `art-director`, present the visual review board to the Studio Head, and promote only approved items.

## 3. Persona Delegation & Skills

- Activate the matching stage skill before starting stage work:
  - Hub/orchestration: `game-studio`
  - Stage 1: `studio-inception`
  - Stage 2: `studio-creative`
  - Stage 3: `studio-development`
  - Stage 4: `studio-production`
- Delegate specialized work to the matching custom subagent persona (`market-researcher`, `game-designer`, `art-director`, `storyboard-artist`, `asset-artist`, `audio-designer`, `lead-architect`, `gameplay-dev`, `qa-playtester`, `release-manager`, `live-ops-analyst`).
- Keep `game.json` and `studio.json` synchronized using `scripts/studio_cli.py`, and refresh visual HTML review boards with `scripts/render_dashboard.py` whenever assets, storyboards, or stages change.
