#!/usr/bin/env python3
"""End-to-end validation suite for agy-game-studio-plugin."""

from __future__ import annotations

import base64
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = PLUGIN_ROOT / "scripts"
STUDIO_CLI = SCRIPTS_DIR / "studio_cli.py"
RENDER_DASHBOARD = SCRIPTS_DIR / "render_dashboard.py"
HOOK_SESSION = SCRIPTS_DIR / "hook_session_start.py"
HOOK_GATE = SCRIPTS_DIR / "hook_stage_gate.py"

EXPECTED_AGENTS = {
    "studio-director",
    "market-researcher",
    "game-designer",
    "art-director",
    "storyboard-artist",
    "asset-artist",
    "audio-designer",
    "lead-architect",
    "gameplay-dev",
    "qa-playtester",
    "release-manager",
    "live-ops-analyst",
}

EXPECTED_SKILLS = {
    "game-studio",
    "studio-inception",
    "studio-creative",
    "studio-development",
    "studio-production",
}

# 1x1 valid transparent PNG
TINY_PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
)


def parse_frontmatter(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise AssertionError(f"{path} missing opening YAML frontmatter")
    end = text.index("\n---\n", 4)
    block = text[4:end]
    result: dict[str, str] = {}
    for line in block.splitlines():
        if ":" in line and not line.startswith(" "):
            k, v = line.split(":", 1)
            result[k.strip()] = v.strip().strip('"')
    return result


def run_hook(script: Path, payload: dict) -> dict:
    proc = subprocess.run(
        [sys.executable, str(script)],
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        check=True,
    )
    return json.loads(proc.stdout)


class PluginStructureTest(unittest.TestCase):
    def test_manifests_and_rules(self) -> None:
        manifest = json.loads((PLUGIN_ROOT / "plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["name"], "agy-game-studio-plugin")
        self.assertTrue(manifest.get("description"))

        hooks = json.loads((PLUGIN_ROOT / "hooks.json").read_text(encoding="utf-8"))
        self.assertIn("game-studio-session-start", hooks)
        self.assertIn("game-studio-stage-gate", hooks)

        rules = PLUGIN_ROOT / "rules" / "AGENTS.md"
        self.assertTrue(rules.is_file())
        self.assertLess(rules.stat().st_size, 24000)

    def test_all_12_agents(self) -> None:
        agent_files = list((PLUGIN_ROOT / "agents").glob("*.md"))
        found = {f.stem for f in agent_files}
        self.assertEqual(found, EXPECTED_AGENTS)
        for f in agent_files:
            fm = parse_frontmatter(f)
            self.assertEqual(fm.get("name"), f.stem)
            self.assertTrue(fm.get("description"), f"{f.name} missing description")
            self.assertIn(fm.get("subagent"), {"true", "false"})

    def test_all_5_skills(self) -> None:
        skill_dirs = [d for d in (PLUGIN_ROOT / "skills").iterdir() if d.is_dir()]
        found = {d.name for d in skill_dirs}
        self.assertEqual(found, EXPECTED_SKILLS)
        for d in skill_dirs:
            skill_md = d / "SKILL.md"
            self.assertTrue(skill_md.is_file())
            self.assertLess(skill_md.stat().st_size, 24000)
            fm = parse_frontmatter(skill_md)
            self.assertEqual(fm.get("name"), d.name)
            self.assertTrue(fm.get("description"))


class PipelineAndHooksTest(unittest.TestCase):
    def test_full_stage_gated_lifecycle(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            hub = root / "studio-hub"
            external_repo = root / "external-roguelike"
            outside_file = root / "unrelated" / "notes.md"

            # 0. Hooks stay completely silent outside studio/game directories
            self.assertEqual(run_hook(HOOK_SESSION, {"cwd": str(root)}), {})
            self.assertEqual(
                run_hook(
                    HOOK_GATE,
                    {
                        "cwd": str(root),
                        "toolCall": {"name": "write_to_file", "args": {"TargetFile": str(outside_file)}},
                    },
                ),
                {},
            )

            # 1. Init hub + create new game + register external game pointer
            subprocess.run(
                [sys.executable, str(STUDIO_CLI), "init-hub", "--path", str(hub), "--name", "Test Studio", "--no-git"],
                check=True,
                capture_output=True,
            )
            subprocess.run(
                [
                    sys.executable,
                    str(STUDIO_CLI),
                    "new-game",
                    "--hub",
                    str(hub),
                    "--slug",
                    "neon-drifter",
                    "--title",
                    "Neon Drifter",
                    "--pitch",
                    "Synthwave drift arcade racer",
                    "--no-git",
                ],
                check=True,
                capture_output=True,
            )
            external_repo.mkdir()
            subprocess.run(
                [
                    sys.executable,
                    str(STUDIO_CLI),
                    "register-game",
                    "--hub",
                    str(hub),
                    "--repo",
                    str(external_repo),
                    "--slug",
                    "dungeon-deck",
                    "--title",
                    "Dungeon Deck",
                ],
                check=True,
                capture_output=True,
            )

            game = hub / "games" / "neon-drifter"

            # SessionStart hook injects context in Hub and in Game Repo
            hub_start = run_hook(HOOK_SESSION, {"cwd": str(hub)})
            self.assertIn("Test Studio", hub_start["injectSteps"][0]["systemMessage"]["systemMessage"])
            game_start = run_hook(HOOK_SESSION, {"cwd": str(game)})
            self.assertIn("Neon Drifter", game_start["injectSteps"][0]["systemMessage"]["systemMessage"])

            # 2. PreToolUse denies 02-creative/ before Gate 1 approval
            deny_creative = run_hook(
                HOOK_GATE,
                {
                    "cwd": str(game),
                    "toolCall": {
                        "name": "write_to_file",
                        "args": {"TargetFile": str(game / "02-creative" / "style-bible.md")},
                    },
                },
            )
            self.assertEqual(deny_creative.get("decision"), "deny")

            # Populate Stage 1 artifacts and approve Gate 1
            (game / "01-inception" / "market-research.md").write_text("# Research\n", encoding="utf-8")
            (game / "01-inception" / "gdd.md").write_text("# GDD\n", encoding="utf-8")
            (game / "01-inception" / "asset-brief.json").write_text(
                json.dumps({"schema_version": "1.0", "assets": [{"asset_id": "player_car", "type": "image"}]}),
                encoding="utf-8",
            )
            (game / "01-inception" / "tech-target.json").write_text(
                json.dumps({"schema_version": "1.0", "engine": "html5-canvas"}),
                encoding="utf-8",
            )
            subprocess.run(
                [sys.executable, str(STUDIO_CLI), "approve-gate", "--game", str(game), "--stage", "01-inception"],
                check=True,
                capture_output=True,
            )
            subprocess.run(
                [sys.executable, str(STUDIO_CLI), "promote", "--game", str(game), "--hub", str(hub)],
                check=True,
                capture_output=True,
            )

            # Now 02-creative/ is allowed, while 03-development/ is still denied
            allow_creative = run_hook(
                HOOK_GATE,
                {
                    "cwd": str(game),
                    "toolCall": {
                        "name": "write_to_file",
                        "args": {"TargetFile": str(game / "02-creative" / "style-bible.md")},
                    },
                },
            )
            self.assertEqual(allow_creative, {})

            deny_dev = run_hook(
                HOOK_GATE,
                {
                    "cwd": str(game),
                    "toolCall": {
                        "name": "write_to_file",
                        "args": {"TargetFile": str(game / "03-development" / "src" / "main.ts")},
                    },
                },
            )
            self.assertEqual(deny_dev.get("decision"), "deny")

            # Populate Creative artifacts + approved asset + manifest.json
            (game / "02-creative" / "style-bible.md").write_text("# Style Bible\n", encoding="utf-8")
            (game / "02-creative" / "storyboards" / "storyboard.md").write_text("# Storyboard\n", encoding="utf-8")
            (game / "02-creative" / "storyboards" / "frame-01-title.png").write_bytes(TINY_PNG)
            (game / "02-creative" / "assets" / "drafts" / "player_car.png").write_bytes(TINY_PNG)
            (game / "02-creative" / "assets" / "approved" / "player_car.png").write_bytes(TINY_PNG)
            (game / "02-creative" / "manifest.json").write_text(
                json.dumps(
                    {
                        "schema_version": "1.0",
                        "game_slug": "neon-drifter",
                        "locked": False,
                        "assets": [
                            {
                                "asset_id": "player_car",
                                "kind": "sprite",
                                "path": "02-creative/assets/approved/player_car.png",
                                "status": "approved",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )

            # Render both HTML dashboards and verify embedded content
            studio_html = root / "studio.html"
            assets_html = root / "assets.html"
            subprocess.run(
                [sys.executable, str(RENDER_DASHBOARD), "studio", "--hub", str(hub), "--out", str(studio_html)],
                check=True,
                capture_output=True,
            )
            subprocess.run(
                [sys.executable, str(RENDER_DASHBOARD), "assets", "--game", str(game), "--out", str(assets_html)],
                check=True,
                capture_output=True,
            )
            self.assertIn("Neon Drifter", studio_html.read_text(encoding="utf-8"))
            self.assertIn("Dungeon Deck", studio_html.read_text(encoding="utf-8"))
            self.assertIn("data:image/png;base64,", assets_html.read_text(encoding="utf-8"))

            # Approve Gate 2 -> locks manifest and unlocks 03-development/
            subprocess.run(
                [sys.executable, str(STUDIO_CLI), "approve-gate", "--game", str(game), "--stage", "02-creative"],
                check=True,
                capture_output=True,
            )
            subprocess.run(
                [sys.executable, str(STUDIO_CLI), "promote", "--game", str(game), "--hub", str(hub)],
                check=True,
                capture_output=True,
            )
            allow_dev = run_hook(
                HOOK_GATE,
                {
                    "cwd": str(game),
                    "toolCall": {
                        "name": "write_to_file",
                        "args": {"TargetFile": str(game / "03-development" / "src" / "main.ts")},
                    },
                },
            )
            self.assertEqual(allow_dev, {})

            # Gate 3 must reject open P1 bug
            (game / "03-development" / "tech-spec.md").write_text("# Tech Spec\n", encoding="utf-8")
            (game / "03-development" / "qa-report.md").write_text("# QA Report\n", encoding="utf-8")
            (game / "03-development" / "bugs.json").write_text(
                json.dumps({"bugs": [{"id": "BUG-001", "severity": "P1", "title": "Crash", "status": "open"}]}),
                encoding="utf-8",
            )
            fail_g3 = subprocess.run(
                [sys.executable, str(STUDIO_CLI), "approve-gate", "--game", str(game), "--stage", "03-development"],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(fail_g3.returncode, 0)

            # Fix bug -> Gate 3 succeeds -> releases unlocked -> new-ticket works
            (game / "03-development" / "bugs.json").write_text(
                json.dumps({"bugs": [{"id": "BUG-001", "severity": "P1", "title": "Crash", "status": "verified_fixed"}]}),
                encoding="utf-8",
            )
            subprocess.run(
                [sys.executable, str(STUDIO_CLI), "approve-gate", "--game", str(game), "--stage", "03-development"],
                check=True,
                capture_output=True,
            )
            subprocess.run(
                [sys.executable, str(STUDIO_CLI), "promote", "--game", str(game), "--hub", str(hub)],
                check=True,
                capture_output=True,
            )
            allow_rel = run_hook(
                HOOK_GATE,
                {
                    "cwd": str(game),
                    "toolCall": {
                        "name": "write_to_file",
                        "args": {"TargetFile": str(game / "04-production" / "releases" / "v0.1.0" / "release-notes.md")},
                    },
                },
            )
            self.assertEqual(allow_rel, {})

            subprocess.run(
                [
                    sys.executable,
                    str(STUDIO_CLI),
                    "new-ticket",
                    "--game",
                    str(game),
                    "--title",
                    "Nerf level 2 boss",
                    "--type",
                    "balance",
                    "--severity",
                    "P2",
                    "--target-stage",
                    "03-development",
                ],
                check=True,
                capture_output=True,
            )
            self.assertTrue((game / "04-production" / "tickets" / "TKT-001.json").is_file())


if __name__ == "__main__":
    unittest.main()
