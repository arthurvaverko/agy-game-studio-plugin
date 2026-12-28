---
name: studio-development
description: >-
  Run Stage 3 (Development) for a game project: generate tech-spec and scaffold
  via lead-architect, implement the playable game against locked manifest.json
  via gameplay-dev, playtest and verify via qa-playtester, and prepare Gate 3
  Release Candidate approval.
---

# Stage 3: Development (`03-development/`)

**Goal:** Build a polished, verified playable game strictly consuming `01-inception/gdd.md` and the frozen `02-creative/manifest.json`, passing both automated tests and live playtesting with zero open `P0`/`P1` defects.

## Precondition
Confirm `02-creative/GATE.json` is `"approved"` AND `studio_cli.py validate-manifest --game <game-repo>` passes. (The `PreToolUse` stage-gate hook enforces this automatically.)

> **3D Open-World / Mobile Touch / Iterative Polish:** When building a Three.js / WebGL 3D game, mobile twin-stick HUD, or running post-MVP Council review loops, read [`references/threejs-studio-architecture.md`](references/threejs-studio-architecture.md) before delegating to `lead-architect` or `gameplay-dev`.

## Workflow

### Step 1: Architecture & Scaffold (`lead-architect`)
Delegate to `lead-architect` (`invoke_subagent`) to read `gdd.md`, `tech-target.json`, and `02-creative/manifest.json` and produce:
- `03-development/tech-spec.md`
- `03-development/tasks.json`
- Runnable project scaffold in `03-development/` with a typed manifest asset loader and telemetry hook interface.

### Step 2: Gameplay Implementation (`gameplay-dev`)
Delegate to `gameplay-dev` (`invoke_subagent`) to implement all milestones in `03-development/tasks.json`:
- Core gameplay loop, controls, physics/collisions, progression, HUD, audio cues, end states, and clean restart.
- Automated unit/logic tests in `03-development/tests/`.
- Clean production build in `03-development/dist/`.

### Step 3: Playtest & QA Verification (`qa-playtester`)
Delegate to `qa-playtester` (`invoke_subagent`) to run the test suite, launch the built game locally, play through every GDD acceptance criterion, and output:
- `03-development/qa-report.md`
- `03-development/bugs.json`

### Step 4: Fix & Retest Loop
- If `03-development/bugs.json` has any open `P0` or `P1` bugs:
  1. Send `gameplay-dev` to fix all `P0`/`P1` defects and rebuild `03-development/dist/`.
  2. Re-run `qa-playtester` to verify fixes and update `qa-report.md` & `bugs.json`.
  3. Repeat until zero open `P0`/`P1` bugs remain (escalate to the Studio Head if a bug reveals a missing art asset or GDD ambiguity).

### Step 5: Release Candidate Demo & Gate 3 Sign-Off
1. Mark `03-development/GATE.json` as `"ready_for_review"`.
2. Present the Release Candidate to the Studio Head:
   - Summary of `qa-report.md` (acceptance criteria matrix + remaining `P2`/`P3` notes)
   - How to play/preview the build in `03-development/dist/`
   - Clickable links to `tech-spec.md`, `qa-report.md`, and `bugs.json`
3. Once the Studio Head explicitly approves Gate 3, run:
   ```bash
   python3 <plugin_root>/scripts/studio_cli.py approve-gate --game <game-repo> --stage 03-development
   python3 <plugin_root>/scripts/studio_cli.py promote --game <game-repo>
   ```
   Then hand off cleanly to `studio-production`.
