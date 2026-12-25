#!/usr/bin/env python3
"""Antigravity SessionStart hook for Game Studio.

Detects whether the active workspace is a Game Studio Hub (studio.json) or a
Game Repository (game.json) and injects a concise studio status context message.
Emits {} immediately outside of studio workspaces so non-studio projects stay clean.
"""

from __future__ import annotations

import json
from pathlib import Path
import sys
from typing import Any

# Allow importing sibling studio_cli helpers
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import studio_cli  # noqa: E402


def find_marker(start: Path, filename: str) -> Path | None:
    cur = start.resolve()
    for parent in [cur, *cur.parents]:
        candidate = parent / filename
        if candidate.is_file():
            return parent
    return None


def build_message(paths: list[Path]) -> str | None:
    for p in paths:
        game_root = find_marker(p, "game.json")
        if game_root is not None:
            info = studio_cli.inspect_game(game_root)
            c = info["counts"]
            stage = info["current_stage"]
            skill_map = {
                "01-inception": "studio-inception",
                "02-creative": "studio-creative",
                "03-development": "studio-development",
                "04-production": "studio-production",
            }
            return (
                f"[Antigravity Game Studio] Active Game Repo: {info['title']} ({info['slug']}) | "
                f"Stage: {stage} (skill: {skill_map.get(stage, 'game-studio')}) | "
                f"Gates: G1={info['gates']['01-inception']}, G2={info['gates']['02-creative']}, "
                f"G3={info['gates']['03-development']} | "
                f"Assets: {c['approved_assets']} approved / {c['draft_assets']} drafts | "
                f"Open P0/P1 Bugs: {c['open_p0_p1_bugs']} | Open Tickets: {c['open_tickets']}."
            )

    for p in paths:
        hub_root = find_marker(p, "studio.json")
        if hub_root is not None:
            studio = studio_cli.read_json(hub_root / "studio.json")
            games = studio.get("games", [])
            counts: dict[str, int] = {}
            for g in games:
                st = str(g.get("current_stage", "01-inception"))
                counts[st] = counts.get(st, 0) + 1
            breakdown = ", ".join(f"{k}={v}" for k, v in sorted(counts.items())) or "no games yet"
            return (
                f"[Antigravity Game Studio] Active Studio Hub: {studio.get('studio_name', hub_root.name)} "
                f"({len(games)} projects: {breakdown}). Activate the 'game-studio' skill to orchestrate "
                f"personas or render the Studio Floor dashboard."
            )
    return None


def main() -> int:
    try:
        raw = sys.stdin.read().strip()
        payload: dict[str, Any] = json.loads(raw) if raw else {}
    except Exception:  # noqa: BLE001
        print("{}")
        return 0

    candidate_paths: list[Path] = []
    if payload.get("cwd"):
        candidate_paths.append(Path(str(payload["cwd"])))
    for wp in payload.get("workspacePaths") or []:
        candidate_paths.append(Path(str(wp)))

    try:
        msg = build_message(candidate_paths)
    except Exception:  # noqa: BLE001
        msg = None

    if not msg:
        print("{}")
        return 0

    out = {"injectSteps": [{"systemMessage": {"systemMessage": msg}}]}
    print(json.dumps(out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
