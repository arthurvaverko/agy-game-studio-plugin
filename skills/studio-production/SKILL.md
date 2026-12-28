---
name: studio-production
description: >-
  Run Stage 4 (Production) for a game project: package, tag, and deploy the
  approved build via release-manager, monitor live health and telemetry via
  live-ops-analyst, and loop patch or content tickets back to Creative or
  Development.
---

# Stage 4: Production (`04-production/`)

**Goal:** Ship the approved Release Candidate safely with full version traceability, watch real-world stability and player behavior, and turn insights into clean patch/update cycles.

## Precondition
Confirm `03-development/GATE.json` is `"approved"` and `03-development/bugs.json` has zero open `P0`/`P1` defects.

> **Android APK Packaging:** When shipping a web/Three.js game as an installable Android `.apk` via Capacitor + GitHub Releases, read [`references/capacitor-android-apk.md`](references/capacitor-android-apk.md) before delegating to `release-manager`.

## Workflow

### Step 1: Package, Tag & Deploy (`release-manager`)
Delegate to `release-manager` (`invoke_subagent`) to:
1. Run pre-flight checks (Gate 3 approved, zero open P0/P1, manifest validated, fresh `03-development/dist/`).
2. Create `04-production/releases/vX.Y.Z/release-notes.md` and `release-manifest.json` (with SHA-256 bundle checksums and rollback steps).
3. Create an annotated Git tag `vX.Y.Z` so research, art, and code are permanently linked.
4. Confirm deployment target with the Studio Head, deploy to the configured host, and smoke-check the live URL.

### Step 2: Live-Ops Monitoring & Telemetry (`live-ops-analyst`)
Delegate to `live-ops-analyst` (`invoke_subagent`) to:
1. Inspect live uptime, runtime error logs, and player funnel/balance telemetry.
2. Write `04-production/telemetry/digest-YYYY-MM-DD.md`.
3. Create structured patch/content tickets in `04-production/tickets/TKT-###.json` using:
   ```bash
   python3 <plugin_root>/scripts/studio_cli.py new-ticket \
     --game <game-repo> \
     --title "<short title>" \
     --type bug|balance|art_revision|content_update \
     --severity P0|P1|P2|P3 \
     --target-stage 02-creative|03-development
   ```
4. Optionally configure a recurring scheduled health check (via `create_trigger` or `/schedule`) if requested by the Studio Head.

### Step 3: Patch / Season Loop-Back
When the Studio Head chooses tickets from `04-production/tickets/` to ship in the next patch (`vX.Y.Z+1`):
- Route `art_revision` tickets back to `studio-creative` (`asset-artist` / `audio-designer` → visual review → updated `manifest.json`).
- Route `bug` / `balance` / `content_update` tickets to `studio-development` (`gameplay-dev` → `qa-playtester`).
- Cut the next release through `release-manager` and close resolved tickets.
