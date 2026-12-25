---
name: studio-inception
description: >-
  Run Stage 1 (Inception) for a game project: delegate market & genre research
  to market-researcher, produce the Game Design Document, asset brief, and tech
  target via game-designer, and prepare the Gate 1 Greenlight review package
  for the Studio Head.
---

# Stage 1: Inception (`01-inception/`)

**Goal:** Validate the game concept against the market and lock a sharp, buildable Game Design Document (`gdd.md`), asset shopping list (`asset-brief.json`), and technical target (`tech-target.json`) before any art or code starts.

## Workflow

### Step 1: Clarify Core Pitch (Only if Underspecified)
If the user gave only a 1-line idea, ask at most 2–3 focused questions (target platform/engine preference, core fantasy/genre vibe, session length) via `ask_question` before spawning research. If the pitch is already clear, proceed immediately.

### Step 2: Market & Genre Research (`market-researcher`)
Delegate to the `market-researcher` subagent (`invoke_subagent`) with the game repo path and pitch.
- **Expected artifacts:**
  - `01-inception/market-research.md`
  - `01-inception/references.json`

### Step 3: Game Design & Spec (`game-designer`)
Once `market-research.md` is complete, delegate to `game-designer` (`invoke_subagent`) to read the research and author:
- `01-inception/gdd.md` (core loop, mechanics, controls, HUD/screen flow, numbered MVP acceptance criteria, explicit Non-Goals)
- `01-inception/asset-brief.json` (every visual & audio asset ID Creative must deliver)
- `01-inception/tech-target.json` (engine, resolution, aspect ratio, FPS, hosting target)

### Step 4: Prepare Gate 1 (Greenlight) Package
1. Verify all 4 files exist and `asset-brief.json` / `tech-target.json` are valid JSON.
2. Mark `01-inception/GATE.json` as `"ready_for_review"` (NEVER `"approved"`).
3. Present a crisp Greenlight brief to the Studio Head summarizing:
   - Market verdict & key differentiation hook
   - Core gameplay loop & MVP scope (plus explicit Non-Goals)
   - Asset count summary (sprites, backgrounds, UI, SFX) & chosen tech target
   - Clickable links to `market-research.md`, `gdd.md`, `asset-brief.json`, and `tech-target.json`
4. Ask the Studio Head to either **Approve Gate 1 (promote to Creative)** or **Request Revisions**.

## After Studio Head Approval
Run `studio_cli.py approve-gate --game <repo> --stage 01-inception` and `studio_cli.py promote --game <repo>`, then hand off to `studio-creative`.
