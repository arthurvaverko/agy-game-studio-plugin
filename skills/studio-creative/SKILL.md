---
name: studio-creative
description: >-
  Run Stage 2 (Creative) for a game project: establish visual identity and
  moodboard anchors via art-director, generate storyboards via
  storyboard-artist, produce game assets and audio via asset-artist and
  audio-designer, render the HTML Asset Review Board, and lock manifest.json
  for Gate 2 approval.
---

# Stage 2: Creative (`02-creative/`)

**Goal:** Lock a cohesive visual identity, review key-frame storyboards, generate and approve every asset listed in `01-inception/asset-brief.json`, and freeze `02-creative/manifest.json` so Development receives a rock-solid contract.

## Precondition
Confirm `01-inception/GATE.json` has `"status": "approved"`. If not, stop and direct the Studio Head to complete Gate 1 first.

> **3D / PBR / WebAudio Projects:** When `01-inception/tech-target.json` targets 3D (`threejs`, WebGL, or Blender `.glb` assets), read [`references/3d-assets-and-pbr.md`](references/3d-assets-and-pbr.md) before briefing `art-director`, `asset-artist`, or `audio-designer`.

## Workflow

### Step 1: Art Direction & Style Anchors (`art-director`)
Delegate to `art-director` (`invoke_subagent`) in **Mode A (Establish Direction)**.
- **Expected artifacts:**
  - `02-creative/style-bible.md` (palette hexes, camera/scale rules, Reusable Prompt Lock)
  - `02-creative/moodboard/*.png` (2–3 pinned visual reference anchors)

### Step 2: Storyboards (`storyboard-artist`)
Delegate to `storyboard-artist` (`invoke_subagent`) using `style-bible.md` and `moodboard/*.png`.
- **Expected artifacts:**
  - `02-creative/storyboards/frame-01-*.png` … `frame-06-*.png`
  - `02-creative/storyboards/storyboard.md`
- **Early Checkpoint (Recommended):** Render the visual review board and show the storyboards to the Studio Head before generating the full sprite library, so layout or style pivots happen cheaply!

### Step 3: Asset & Audio Foundry (Parallel!)
Once storyboards and visual direction look good, run in parallel via `invoke_subagent`:
- **`asset-artist`**: Produces every visual item from `01-inception/asset-brief.json` into `02-creative/assets/drafts/<asset_id>.png` (with alpha cleanup, sizing, and sprite-sheet packing).
- **`audio-designer`**: Produces every audio cue from `01-inception/asset-brief.json` into `02-creative/audio/drafts/` (or `audio-bank.json`).

### Step 4: Art Director Consistency Audit (`art-director`)
Delegate to `art-director` in **Mode B (Visual Consistency Audit)** to inspect all drafts against `style-bible.md` and write `02-creative/art-review-notes.md`.
- If any draft is marked `REDO`, send `asset-artist` back for one targeted fix pass before presenting to the Studio Head.

### Step 5: Visual Review Board & Studio Head Sign-Off
1. Render the interactive HTML Asset & Storyboard Review Board:
   ```bash
   python3 <plugin_root>/scripts/render_dashboard.py assets \
     --game <game-repo> \
     --out <artifact_dir>/<game-slug>-asset-review.html
   ```
2. Present the visual review board to the Studio Head. Ask them to:
   - **Approve all** ready assets, OR
   - List specific `asset_id`s to **revise** (with feedback notes).
3. On revision requests: route notes back to `asset-artist` / `storyboard-artist` / `audio-designer`, regenerate only those items, re-render the review board, and re-submit.

### Step 6: Promote Approved Assets & Lock Manifest (Gate 2)
Once the Studio Head approves the asset set:
1. Move/copy approved drafts into `02-creative/assets/approved/` and `02-creative/audio/approved/`.
2. Finalize `02-creative/manifest.json` with `"locked": true` and every approved visual & audio asset entry.
3. Validate manifest integrity:
   ```bash
   python3 <plugin_root>/scripts/studio_cli.py validate-manifest --game <game-repo>
   ```
4. With explicit Gate 2 approval from the Studio Head, run:
   ```bash
   python3 <plugin_root>/scripts/studio_cli.py approve-gate --game <game-repo> --stage 02-creative
   python3 <plugin_root>/scripts/studio_cli.py promote --game <game-repo>
   ```
   Then hand off cleanly to `studio-development`.
