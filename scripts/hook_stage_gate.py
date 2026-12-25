#!/usr/bin/env python3
"""Antigravity PreToolUse stage-gate enforcement hook.

Blocks file writes into a downstream Game Studio stage unless the upstream
stage gate has been explicitly approved by the Studio Head:
  - Writing inside 02-creative/            requires 01-inception/GATE.json == approved
  - Writing inside 03-development/         requires 02-creative/GATE.json == approved
                                           AND locked 02-creative/manifest.json
  - Writing inside 04-production/releases/ requires 03-development/GATE.json == approved
                                           AND zero open P0/P1 bugs in bugs.json

Returns {} immediately for any path outside a Game Studio repository.
"""

from __future__ import annotations

import json
from pathlib import Path
import sys
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import studio_cli  # noqa: E402

PATH_ARG_KEYS = (
    "TargetFile",
    "target_file",
    "AbsolutePath",
    "file_path",
    "path",
    "Path",
)


def extract_target_path(args: dict[str, Any], cwd: str | None) -> Path | None:
    for key in PATH_ARG_KEYS:
        val = args.get(key)
        if isinstance(val, str) and val.strip():
            p = Path(val).expanduser()
            if not p.is_absolute() and cwd:
                p = Path(cwd) / p
            return p.resolve()
    return None


def find_game_root(target: Path) -> Path | None:
    start = target if target.is_dir() else target.parent
    for parent in [start, *start.parents]:
        if (parent / "game.json").is_file():
            return parent
    return None


def gate_approved(game_root: Path, stage: str) -> bool:
    gate_path = game_root / stage / "GATE.json"
    if not gate_path.is_file():
        return False
    try:
        return studio_cli.read_json(gate_path).get("status") == "approved"
    except Exception:  # noqa: BLE001
        return False


def evaluate_write(target: Path) -> dict[str, Any]:
    game_root = find_game_root(target)
    if game_root is None:
        return {}

    try:
        rel = target.relative_to(game_root)
    except ValueError:
        return {}

    parts = rel.parts
    if not parts:
        return {}

    top = parts[0]

    # Always allow writing GATE.json metadata files themselves
    if len(parts) == 2 and parts[1] == "GATE.json":
        return {}

    # Guard Stage 2: Creative
    if top == "02-creative":
        if not gate_approved(game_root, "01-inception"):
            return {
                "decision": "deny",
                "reason": (
                    "Stage Gate 1 (Greenlight) is not approved. "
                    "Complete Inception and get Studio Head sign-off on 01-inception/GATE.json "
                    "before creating files in 02-creative/."
                ),
            }
        return {}

    # Guard Stage 3: Development
    if top == "03-development":
        if not gate_approved(game_root, "02-creative"):
            return {
                "decision": "deny",
                "reason": (
                    "Stage Gate 2 (Creative Lock) is not approved. "
                    "Finish visual/audio asset review and get Studio Head sign-off on "
                    "02-creative/GATE.json before writing code in 03-development/."
                ),
            }
        manifest_path = game_root / "02-creative" / "manifest.json"
        if not manifest_path.is_file():
            return {
                "decision": "deny",
                "reason": (
                    "02-creative/manifest.json is missing. Development must consume a locked "
                    "asset manifest from Creative."
                ),
            }
        try:
            manifest = studio_cli.read_json(manifest_path)
            if not manifest.get("locked", False):
                return {
                    "decision": "deny",
                    "reason": (
                        "02-creative/manifest.json is not locked yet. Run "
                        "studio_cli.py approve-gate --stage 02-creative after Studio Head approval."
                    ),
                }
        except Exception as exc:  # noqa: BLE001
            return {
                "decision": "deny",
                "reason": f"02-creative/manifest.json is invalid JSON: {exc}",
            }
        return {}

    # Guard Stage 4 Releases
    if top == "04-production" and len(parts) >= 2 and parts[1] == "releases":
        if not gate_approved(game_root, "03-development"):
            return {
                "decision": "deny",
                "reason": (
                    "Stage Gate 3 (Release Candidate) is not approved. "
                    "Complete QA verification and get Studio Head sign-off on "
                    "03-development/GATE.json before cutting a release in 04-production/releases/."
                ),
            }
        ok, blockers, err = studio_cli.open_critical_bugs(game_root)
        if err or not ok:
            detail = err or f"{len(blockers)} open P0/P1 bug(s) remain in 03-development/bugs.json"
            return {
                "decision": "deny",
                "reason": f"Release blocked by QA gate: {detail}.",
            }
        return {}

    return {}


def main() -> int:
    try:
        raw = sys.stdin.read().strip()
        payload: dict[str, Any] = json.loads(raw) if raw else {}
    except Exception:  # noqa: BLE001
        print("{}")
        return 0

    tool_call = payload.get("toolCall") or {}
    args = tool_call.get("args") or {}
    if not isinstance(args, dict):
        print("{}")
        return 0

    target = extract_target_path(args, payload.get("cwd"))
    if target is None:
        print("{}")
        return 0

    result = evaluate_write(target)
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
