# Antigravity Game Studio — Canonical JSON Schemas

All studio state and inter-stage handoff contracts use strict, human-readable JSON so scripts, hooks, and personas stay synchronized.

## 1. `studio.json` (Studio Hub Root)

```json
{
  "schema_version": "1.0",
  "studio_name": "My Game Studio",
  "created_at": "2026-12-25T10:00:00Z",
  "games": [
    {
      "slug": "neon-drifter",
      "title": "Neon Drifter",
      "repo_path": "games/neon-drifter",
      "remote_url": "",
      "current_stage": "01-inception",
      "status": "active",
      "updated_at": "2026-12-25T10:00:00Z"
    }
  ]
}
```

`repo_path` may be relative to the Studio Hub directory (e.g., `games/neon-drifter`) or an absolute path pointing to an external repository.

## 2. `game.json` (Game Repo Root)

```json
{
  "schema_version": "1.0",
  "slug": "neon-drifter",
  "title": "Neon Drifter",
  "pitch": "Top-down synthwave arcade racer with drift-boost combos",
  "engine": "html5-canvas",
  "current_stage": "01-inception",
  "status": "active",
  "created_at": "2026-12-25T10:00:00Z",
  "updated_at": "2026-12-25T10:00:00Z",
  "stage_history": [
    {
      "stage": "01-inception",
      "entered_at": "2026-12-25T10:00:00Z"
    }
  ]
}
```

Valid `current_stage` values: `"01-inception"`, `"02-creative"`, `"03-development"`, `"04-production"`.

## 3. `<stage>/GATE.json` (Stage Gate Sign-Off)

```json
{
  "stage": "01-inception",
  "gate_name": "Greenlight",
  "status": "pending",
  "approved_by": null,
  "approved_at": null,
  "notes": "",
  "required_artifacts": [
    "01-inception/market-research.md",
    "01-inception/gdd.md",
    "01-inception/asset-brief.json",
    "01-inception/tech-target.json"
  ]
}
```

Valid `status` values: `"pending"`, `"ready_for_review"`, `"changes_requested"`, `"approved"`.

## 4. `01-inception/asset-brief.json`

```json
{
  "schema_version": "1.0",
  "game_slug": "neon-drifter",
  "assets": [
    {
      "asset_id": "player_car_sheet",
      "category": "sprite",
      "type": "image",
      "description": "Top-down neon sports car with 4 turning/drift frames",
      "dimensions": { "width": 256, "height": 64 },
      "frames": 4,
      "transparent": true,
      "priority": "P0"
    },
    {
      "asset_id": "sfx_drift_boost",
      "category": "sfx",
      "type": "audio",
      "description": "Punchy synth turbo whoosh on drift release",
      "duration_ms": 450,
      "loop": false,
      "priority": "P0"
    }
  ]
}
```

## 5. `01-inception/tech-target.json`

```json
{
  "schema_version": "1.0",
  "engine": "html5-canvas",
  "language": "typescript",
  "resolution": { "width": 1280, "height": 720 },
  "aspect_ratio": "16:9",
  "target_fps": 60,
  "inputs": ["keyboard", "gamepad"],
  "hosting_target": "cloudflare-pages"
}
```

## 6. `02-creative/manifest.json` (Frozen Contract for Development)

```json
{
  "schema_version": "1.0",
  "game_slug": "neon-drifter",
  "locked": true,
  "locked_at": "2026-12-25T12:00:00Z",
  "style_bible": "02-creative/style-bible.md",
  "assets": [
    {
      "asset_id": "player_car_sheet",
      "kind": "sprite",
      "path": "02-creative/assets/approved/player_car_sheet.png",
      "width": 256,
      "height": 64,
      "frames": 4,
      "frame_width": 64,
      "frame_height": 64,
      "pivot": { "x": 0.5, "y": 0.5 },
      "status": "approved"
    },
    {
      "asset_id": "sfx_drift_boost",
      "kind": "sfx",
      "path": "02-creative/audio/approved/sfx_drift_boost.wav",
      "duration_ms": 450,
      "loop": false,
      "volume": 0.8,
      "pitch_jitter": 0.05,
      "status": "approved"
    }
  ]
}
```

## 7. `03-development/tasks.json`

```json
{
  "schema_version": "1.0",
  "tasks": [
    {
      "id": "DEV-001",
      "title": "Wire manifest asset preloader",
      "owner": "lead-architect",
      "status": "done",
      "acceptance": "All manifest.json assets preload with zero 404s"
    }
  ]
}
```

## 8. `03-development/bugs.json`

```json
{
  "schema_version": "1.0",
  "bugs": [
    {
      "id": "BUG-001",
      "severity": "P1",
      "title": "Restart leaves previous drift audio looping",
      "status": "open",
      "repro_steps": ["Start game", "Hold drift", "Collide to trigger Game Over", "Click Retry"],
      "expected": "Audio resets cleanly on restart",
      "actual": "Looping drift SFX persists into new run"
    }
  ]
}
```

## 9. `04-production/releases/vX.Y.Z/release-manifest.json`

```json
{
  "schema_version": "1.0",
  "version": "v0.1.0",
  "released_at": "2026-12-26T15:00:00Z",
  "git_commit": "abc1234",
  "git_tag": "v0.1.0",
  "host": "cloudflare-pages",
  "live_url": "https://neon-drifter.pages.dev",
  "bundle_sha256": "...",
  "previous_version": null,
  "rollback_steps": "Redeploy previous tagged release or roll back deployment in host dashboard."
}
```

## 10. `04-production/tickets/TKT-###.json`

```json
{
  "id": "TKT-001",
  "title": "Level 2 difficulty spike causes 68% drop-off",
  "type": "balance",
  "severity": "P1",
  "status": "open",
  "target_stage": "03-development",
  "created_at": "2026-12-27T09:00:00Z",
  "evidence": "04-production/telemetry/digest-2026-12-27.md",
  "acceptance_criteria": [
    "Reduce Level 2 hazard spawn rate by 20%",
    "Verify Level 2 completion rate in QA playtest"
  ]
}
```
