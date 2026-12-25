#!/usr/bin/env python3
"""Antigravity Game Studio CLI helper (zero external dependencies).

Manages Studio Hubs (studio.json), standalone Game Repositories (game.json),
stage-gate validation & approval, manifest verification, and production tickets.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from typing import Any

STAGES = [
    "01-inception",
    "02-creative",
    "03-development",
    "04-production",
]

GATE_NAMES = {
    "01-inception": "Greenlight",
    "02-creative": "Creative Lock",
    "03-development": "Release Candidate",
}

STAGE_REQUIRED_ARTIFACTS = {
    "01-inception": [
        "01-inception/market-research.md",
        "01-inception/gdd.md",
        "01-inception/asset-brief.json",
        "01-inception/tech-target.json",
    ],
    "02-creative": [
        "02-creative/style-bible.md",
        "02-creative/storyboards/storyboard.md",
        "02-creative/manifest.json",
    ],
    "03-development": [
        "03-development/tech-spec.md",
        "03-development/qa-report.md",
        "03-development/bugs.json",
    ],
}

GAME_SUBDIRS = [
    "01-inception",
    "02-creative/moodboard",
    "02-creative/storyboards",
    "02-creative/assets/drafts",
    "02-creative/assets/approved",
    "02-creative/audio/drafts",
    "02-creative/audio/approved",
    "03-development/src",
    "03-development/tests",
    "03-development/dist",
    "04-production/releases",
    "04-production/telemetry",
    "04-production/tickets",
]


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def read_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict):
        raise ValueError(f"Expected JSON object in {path}")
    return data


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, ensure_ascii=False)
        fh.write("\n")


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.strip().lower()).strip("-")
    if not slug:
        raise ValueError("Slug must contain at least one alphanumeric character")
    return slug


def resolve_repo_path(hub_dir: Path, raw_path: str) -> Path:
    p = Path(raw_path).expanduser()
    if p.is_absolute():
        return p.resolve()
    return (hub_dir / p).resolve()


def scaffold_game_tree(game_dir: Path, slug: str, title: str, pitch: str, engine: str) -> None:
    game_dir.mkdir(parents=True, exist_ok=True)
    for rel in GAME_SUBDIRS:
        sub = game_dir / rel
        sub.mkdir(parents=True, exist_ok=True)
        keep = sub / ".gitkeep"
        if not any(sub.iterdir()):
            keep.write_text("", encoding="utf-8")

    now = utc_now()
    game_meta_path = game_dir / "game.json"
    if not game_meta_path.exists():
        write_json(
            game_meta_path,
            {
                "schema_version": "1.0",
                "slug": slug,
                "title": title,
                "pitch": pitch,
                "engine": engine,
                "current_stage": "01-inception",
                "status": "active",
                "created_at": now,
                "updated_at": now,
                "stage_history": [{"stage": "01-inception", "entered_at": now}],
            },
        )

    for stage, gate_name in GATE_NAMES.items():
        gate_path = game_dir / stage / "GATE.json"
        if not gate_path.exists():
            write_json(
                gate_path,
                {
                    "stage": stage,
                    "gate_name": gate_name,
                    "status": "pending",
                    "approved_by": None,
                    "approved_at": None,
                    "notes": "",
                    "required_artifacts": STAGE_REQUIRED_ARTIFACTS[stage],
                },
            )

    gitignore = game_dir / ".gitignore"
    if not gitignore.exists():
        gitignore.write_text(
            "node_modules/\n.DS_Store\nThumbs.db\n*.tmp\n.env\n",
            encoding="utf-8",
        )


def init_git_repo(repo_dir: Path) -> None:
    if (repo_dir / ".git").exists():
        return
    subprocess.run(["git", "init", "-b", "main"], cwd=str(repo_dir), check=True, capture_output=True)


def update_hub_registry(
    hub_dir: Path,
    slug: str,
    title: str,
    repo_path_entry: str,
    current_stage: str,
    remote_url: str = "",
) -> None:
    studio_path = hub_dir / "studio.json"
    if not studio_path.exists():
        raise FileNotFoundError(f"studio.json not found in {hub_dir}. Run init-hub first.")
    studio = read_json(studio_path)
    games = studio.setdefault("games", [])
    now = utc_now()
    for entry in games:
        if entry.get("slug") == slug:
            entry["title"] = title
            entry["repo_path"] = repo_path_entry
            entry["current_stage"] = current_stage
            if remote_url:
                entry["remote_url"] = remote_url
            entry["updated_at"] = now
            write_json(studio_path, studio)
            return

    games.append(
        {
            "slug": slug,
            "title": title,
            "repo_path": repo_path_entry,
            "remote_url": remote_url,
            "current_stage": current_stage,
            "status": "active",
            "updated_at": now,
        }
    )
    write_json(studio_path, studio)


def validate_manifest_data(game_dir: Path) -> tuple[bool, list[str], list[str]]:
    """Returns (is_valid, errors, warnings)."""
    errors: list[str] = []
    warnings: list[str] = []

    manifest_path = game_dir / "02-creative" / "manifest.json"
    if not manifest_path.exists():
        return False, ["Missing 02-creative/manifest.json"], warnings

    try:
        manifest = read_json(manifest_path)
    except Exception as exc:  # noqa: BLE001
        return False, [f"Invalid JSON in 02-creative/manifest.json: {exc}"], warnings

    assets = manifest.get("assets")
    if not isinstance(assets, list) or not assets:
        errors.append("manifest.json must contain a non-empty 'assets' list")
        return False, errors, warnings

    seen_ids: set[str] = set()
    for idx, asset in enumerate(assets):
        if not isinstance(asset, dict):
            errors.append(f"assets[{idx}] must be an object")
            continue
        asset_id = asset.get("asset_id")
        kind = asset.get("kind")
        rel_path = asset.get("path")
        status = asset.get("status")

        if not asset_id or not isinstance(asset_id, str):
            errors.append(f"assets[{idx}] missing string 'asset_id'")
        elif asset_id in seen_ids:
            errors.append(f"Duplicate asset_id '{asset_id}' in manifest.json")
        else:
            seen_ids.add(asset_id)

        if not kind or not isinstance(kind, str):
            errors.append(f"Asset '{asset_id or idx}' missing 'kind'")
        if status != "approved":
            errors.append(f"Asset '{asset_id or idx}' status is '{status}', expected 'approved'")
        if not rel_path or not isinstance(rel_path, str):
            errors.append(f"Asset '{asset_id or idx}' missing 'path'")
        else:
            target = (game_dir / rel_path).resolve()
            if not target.exists():
                errors.append(f"Asset '{asset_id or idx}' file not found: {rel_path}")

    brief_path = game_dir / "01-inception" / "asset-brief.json"
    if brief_path.exists():
        try:
            brief = read_json(brief_path)
            brief_ids = {
                item.get("asset_id")
                for item in brief.get("assets", [])
                if isinstance(item, dict) and item.get("asset_id")
            }
            missing = sorted(brief_ids - seen_ids)
            if missing:
                errors.append(
                    "Manifest is missing assets required by 01-inception/asset-brief.json: "
                    + ", ".join(missing)
                )
            extra = sorted(seen_ids - brief_ids)
            if extra:
                warnings.append(
                    "Manifest includes extra assets not listed in asset-brief.json: "
                    + ", ".join(extra)
                )
        except Exception as exc:  # noqa: BLE001
            warnings.append(f"Could not cross-check asset-brief.json: {exc}")

    return len(errors) == 0, errors, warnings


def open_critical_bugs(game_dir: Path) -> tuple[bool, list[dict[str, Any]], str | None]:
    bugs_path = game_dir / "03-development" / "bugs.json"
    if not bugs_path.exists():
        return False, [], "Missing 03-development/bugs.json"
    try:
        data = read_json(bugs_path)
    except Exception as exc:  # noqa: BLE001
        return False, [], f"Invalid JSON in 03-development/bugs.json: {exc}"

    bugs = data.get("bugs", [])
    if not isinstance(bugs, list):
        return False, [], "bugs.json 'bugs' field must be a list"

    blockers = [
        b
        for b in bugs
        if isinstance(b, dict)
        and str(b.get("severity", "")).upper() in {"P0", "P1"}
        and str(b.get("status", "open")).lower() not in {"verified_fixed", "closed", "wont_fix"}
    ]
    return len(blockers) == 0, blockers, None


def inspect_game(game_dir: Path) -> dict[str, Any]:
    game_meta = read_json(game_dir / "game.json")
    gates: dict[str, str] = {}
    for stage in GATE_NAMES:
        gp = game_dir / stage / "GATE.json"
        if gp.exists():
            try:
                gates[stage] = str(read_json(gp).get("status", "pending"))
            except Exception:  # noqa: BLE001
                gates[stage] = "invalid"
        else:
            gates[stage] = "missing"

    def count_files(rel: str, exts: set[str] | None = None) -> int:
        d = game_dir / rel
        if not d.exists():
            return 0
        total = 0
        for f in d.iterdir():
            if not f.is_file() or f.name.startswith("."):
                continue
            if exts and f.suffix.lower() not in exts:
                continue
            total += 1
        return total

    img_exts = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg"}
    aud_exts = {".wav", ".ogg", ".mp3", ".json"}
    draft_assets = count_files("02-creative/assets/drafts", img_exts)
    approved_assets = count_files("02-creative/assets/approved", img_exts)
    storyboards = count_files("02-creative/storyboards", img_exts)
    approved_audio = count_files("02-creative/audio/approved", aud_exts)

    bugs_ok, blockers, _ = open_critical_bugs(game_dir)
    open_bugs_count = len(blockers) if not bugs_ok else 0

    tickets_dir = game_dir / "04-production" / "tickets"
    open_tickets = 0
    if tickets_dir.exists():
        for tf in tickets_dir.glob("TKT-*.json"):
            try:
                if str(read_json(tf).get("status", "open")).lower() != "closed":
                    open_tickets += 1
            except Exception:  # noqa: BLE001
                pass

    releases_dir = game_dir / "04-production" / "releases"
    releases = sorted([d.name for d in releases_dir.iterdir() if d.is_dir()]) if releases_dir.exists() else []

    return {
        "slug": game_meta.get("slug", game_dir.name),
        "title": game_meta.get("title", game_dir.name),
        "pitch": game_meta.get("pitch", ""),
        "engine": game_meta.get("engine", ""),
        "current_stage": game_meta.get("current_stage", "01-inception"),
        "status": game_meta.get("status", "active"),
        "repo_path": str(game_dir),
        "gates": gates,
        "counts": {
            "storyboards": storyboards,
            "draft_assets": draft_assets,
            "approved_assets": approved_assets,
            "approved_audio": approved_audio,
            "open_p0_p1_bugs": open_bugs_count,
            "open_tickets": open_tickets,
            "releases": len(releases),
        },
        "latest_release": releases[-1] if releases else None,
        "updated_at": game_meta.get("updated_at", ""),
    }


def cmd_init_hub(args: argparse.Namespace) -> int:
    hub_dir = Path(args.path).expanduser().resolve()
    hub_dir.mkdir(parents=True, exist_ok=True)
    (hub_dir / "games").mkdir(exist_ok=True)
    (hub_dir / "dashboards").mkdir(exist_ok=True)

    studio_path = hub_dir / "studio.json"
    if not studio_path.exists():
        write_json(
            studio_path,
            {
                "schema_version": "1.0",
                "studio_name": args.name,
                "created_at": utc_now(),
                "games": [],
            },
        )
    if not args.no_git:
        init_git_repo(hub_dir)

    print(f"Initialized Studio Hub '{args.name}' at {hub_dir}")
    return 0


def cmd_new_game(args: argparse.Namespace) -> int:
    slug = slugify(args.slug)
    title = args.title or slug.replace("-", " ").title()
    if args.hub:
        hub_dir = Path(args.hub).expanduser().resolve()
        game_dir = hub_dir / "games" / slug
        repo_entry = f"games/{slug}"
    elif args.path:
        hub_dir = None
        game_dir = Path(args.path).expanduser().resolve()
        repo_entry = str(game_dir)
    else:
        print("Error: specify either --hub or --path", file=sys.stderr)
        return 2

    scaffold_game_tree(game_dir, slug=slug, title=title, pitch=args.pitch or "", engine=args.engine)
    if not args.no_git:
        init_git_repo(game_dir)

    if hub_dir is not None:
        update_hub_registry(hub_dir, slug=slug, title=title, repo_path_entry=repo_entry, current_stage="01-inception")

    print(f"Created game '{title}' ({slug}) at {game_dir}")
    return 0


def cmd_register_game(args: argparse.Namespace) -> int:
    hub_dir = Path(args.hub).expanduser().resolve()
    repo_dir = Path(args.repo).expanduser().resolve()
    slug = slugify(args.slug or repo_dir.name)
    title = args.title or slug.replace("-", " ").title()

    if not (repo_dir / "game.json").exists():
        scaffold_game_tree(repo_dir, slug=slug, title=title, pitch=args.pitch or "", engine=args.engine)

    game_meta = read_json(repo_dir / "game.json")
    try:
        rel = os.path.relpath(repo_dir, hub_dir)
        repo_entry = rel if not rel.startswith("..") else str(repo_dir)
    except ValueError:
        repo_entry = str(repo_dir)

    update_hub_registry(
        hub_dir,
        slug=slug,
        title=game_meta.get("title", title),
        repo_path_entry=repo_entry,
        current_stage=game_meta.get("current_stage", "01-inception"),
        remote_url=args.remote_url or "",
    )
    print(f"Registered game '{game_meta.get('title', title)}' ({slug}) -> {repo_dir}")
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    if args.game:
        game_dir = Path(args.game).expanduser().resolve()
        info = inspect_game(game_dir)
        if args.json:
            print(json.dumps(info, indent=2))
        else:
            c = info["counts"]
            print(f"{info['title']} ({info['slug']}) — Stage: {info['current_stage']}")
            print(f"  Gates:  G1={info['gates']['01-inception']} | G2={info['gates']['02-creative']} | G3={info['gates']['03-development']}")
            print(
                f"  Assets: {c['storyboards']} storyboards, {c['draft_assets']} drafts, "
                f"{c['approved_assets']} approved sprites, {c['approved_audio']} approved audio"
            )
            print(f"  Health: {c['open_p0_p1_bugs']} open P0/P1 bugs | {c['open_tickets']} open tickets | Release: {info['latest_release'] or 'none'}")
        return 0

    hub_dir = Path(args.hub or ".").expanduser().resolve()
    studio = read_json(hub_dir / "studio.json")
    summary: dict[str, Any] = {"studio_name": studio.get("studio_name", "Game Studio"), "games": []}
    for entry in studio.get("games", []):
        repo_dir = resolve_repo_path(hub_dir, entry["repo_path"])
        if (repo_dir / "game.json").exists():
            summary["games"].append(inspect_game(repo_dir))
        else:
            summary["games"].append(
                {
                    "slug": entry.get("slug", "?"),
                    "title": entry.get("title", "?"),
                    "current_stage": entry.get("current_stage", "unknown"),
                    "status": "missing_repo",
                    "repo_path": str(repo_dir),
                }
            )

    if args.json:
        print(json.dumps(summary, indent=2))
        return 0

    print(f"Studio: {summary['studio_name']} ({len(summary['games'])} games)")
    for g in summary["games"]:
        if g.get("status") == "missing_repo":
            print(f"  - {g['title']} ({g['slug']}): MISSING REPO at {g['repo_path']}")
            continue
        c = g["counts"]
        print(
            f"  - {g['title']} ({g['slug']}) | {g['current_stage']} | "
            f"G1:{g['gates']['01-inception']} G2:{g['gates']['02-creative']} G3:{g['gates']['03-development']} | "
            f"Assets:{c['approved_assets']}ok/{c['draft_assets']}draft | Bugs:{c['open_p0_p1_bugs']} | Tickets:{c['open_tickets']}"
        )
    return 0


def cmd_validate_manifest(args: argparse.Namespace) -> int:
    game_dir = Path(args.game).expanduser().resolve()
    ok, errors, warnings = validate_manifest_data(game_dir)
    for w in warnings:
        print(f"WARNING: {w}")
    for e in errors:
        print(f"ERROR: {e}", file=sys.stderr)
    if ok:
        print(f"OK: 02-creative/manifest.json in {game_dir.name} is valid.")
        return 0
    return 1


def cmd_approve_gate(args: argparse.Namespace) -> int:
    game_dir = Path(args.game).expanduser().resolve()
    stage = args.stage
    if stage not in GATE_NAMES:
        print(f"Error: stage must be one of {', '.join(GATE_NAMES)}", file=sys.stderr)
        return 2

    missing = [rel for rel in STAGE_REQUIRED_ARTIFACTS[stage] if not (game_dir / rel).exists()]
    if missing and not args.force:
        print("Gate approval blocked — missing required artifacts:", file=sys.stderr)
        for m in missing:
            print(f"  - {m}", file=sys.stderr)
        return 1

    if stage == "02-creative" and not args.force:
        ok, errors, _ = validate_manifest_data(game_dir)
        if not ok:
            print("Gate 2 approval blocked — manifest validation failed:", file=sys.stderr)
            for e in errors:
                print(f"  - {e}", file=sys.stderr)
            return 1
        manifest_path = game_dir / "02-creative" / "manifest.json"
        manifest = read_json(manifest_path)
        manifest["locked"] = True
        manifest["locked_at"] = utc_now()
        write_json(manifest_path, manifest)

    if stage == "03-development" and not args.force:
        ok, blockers, err = open_critical_bugs(game_dir)
        if err:
            print(f"Gate 3 approval blocked — {err}", file=sys.stderr)
            return 1
        if not ok:
            print("Gate 3 approval blocked — open P0/P1 bugs remain:", file=sys.stderr)
            for b in blockers:
                print(f"  - {b.get('id')}: [{b.get('severity')}] {b.get('title')}", file=sys.stderr)
            return 1

    gate_path = game_dir / stage / "GATE.json"
    gate = read_json(gate_path) if gate_path.exists() else {"stage": stage, "gate_name": GATE_NAMES[stage]}
    gate["status"] = "approved"
    gate["approved_by"] = args.by
    gate["approved_at"] = utc_now()
    gate["notes"] = args.notes or ""
    write_json(gate_path, gate)
    print(f"Approved {stage} ({GATE_NAMES[stage]}) for {game_dir.name} by {args.by}.")
    return 0


def cmd_promote(args: argparse.Namespace) -> int:
    game_dir = Path(args.game).expanduser().resolve()
    game_path = game_dir / "game.json"
    game = read_json(game_path)
    cur = game.get("current_stage", "01-inception")
    if cur not in STAGES:
        print(f"Error: unknown current_stage '{cur}'", file=sys.stderr)
        return 2
    idx = STAGES.index(cur)
    if idx >= len(STAGES) - 1:
        print(f"{game.get('title')} is already in final stage ({cur}).")
        return 0

    gate_path = game_dir / cur / "GATE.json"
    if not gate_path.exists() or read_json(gate_path).get("status") != "approved":
        print(f"Cannot promote from {cur}: {cur}/GATE.json is not approved.", file=sys.stderr)
        return 1

    nxt = STAGES[idx + 1]
    now = utc_now()
    game["current_stage"] = nxt
    game["updated_at"] = now
    game.setdefault("stage_history", []).append({"stage": nxt, "entered_at": now})
    write_json(game_path, game)

    if args.hub:
        hub_dir = Path(args.hub).expanduser().resolve()
        studio_path = hub_dir / "studio.json"
        if studio_path.exists():
            studio = read_json(studio_path)
            for entry in studio.get("games", []):
                if entry.get("slug") == game.get("slug"):
                    entry["current_stage"] = nxt
                    entry["updated_at"] = now
            write_json(studio_path, studio)

    print(f"Promoted '{game.get('title')}' from {cur} -> {nxt}")
    return 0


def cmd_new_ticket(args: argparse.Namespace) -> int:
    game_dir = Path(args.game).expanduser().resolve()
    tickets_dir = game_dir / "04-production" / "tickets"
    tickets_dir.mkdir(parents=True, exist_ok=True)
    existing = sorted(tickets_dir.glob("TKT-*.json"))
    next_num = 1
    for f in existing:
        m = re.match(r"TKT-(\d+)\.json$", f.name)
        if m:
            next_num = max(next_num, int(m.group(1)) + 1)
    tid = f"TKT-{next_num:03d}"
    payload = {
        "id": tid,
        "title": args.title,
        "type": args.type,
        "severity": args.severity,
        "status": "open",
        "target_stage": args.target_stage,
        "created_at": utc_now(),
        "evidence": args.evidence or "",
        "acceptance_criteria": args.criteria or [],
    }
    target_file = tickets_dir / f"{tid}.json"
    write_json(target_file, payload)
    print(f"Created {tid} at {target_file}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Antigravity Game Studio CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_hub = sub.add_parser("init-hub", help="Initialize a Studio Hub folder")
    p_hub.add_argument("--path", required=True, help="Studio Hub directory path")
    p_hub.add_argument("--name", default="Antigravity Game Studio", help="Studio display name")
    p_hub.add_argument("--no-git", action="store_true", help="Skip git init")
    p_hub.set_defaults(func=cmd_init_hub)

    p_new = sub.add_parser("new-game", help="Scaffold a new Git-backed game repo")
    p_new.add_argument("--hub", help="Studio Hub directory (creates games/<slug> and registers it)")
    p_new.add_argument("--path", help="Standalone game directory path (if not using --hub)")
    p_new.add_argument("--slug", required=True, help="Game slug (e.g. neon-drifter)")
    p_new.add_argument("--title", help="Game display title")
    p_new.add_argument("--pitch", default="", help="One-line game concept")
    p_new.add_argument("--engine", default="html5-canvas", help="Target game engine")
    p_new.add_argument("--no-git", action="store_true", help="Skip git init")
    p_new.set_defaults(func=cmd_new_game)

    p_reg = sub.add_parser("register-game", help="Register an existing game repo in a Studio Hub")
    p_reg.add_argument("--hub", required=True, help="Studio Hub directory")
    p_reg.add_argument("--repo", required=True, help="Path to existing game repository")
    p_reg.add_argument("--slug", help="Override game slug")
    p_reg.add_argument("--title", help="Override game title")
    p_reg.add_argument("--pitch", default="", help="One-line pitch if scaffolding game.json")
    p_reg.add_argument("--engine", default="html5-canvas", help="Target engine if scaffolding game.json")
    p_reg.add_argument("--remote-url", default="", help="Optional Git remote URL")
    p_reg.set_defaults(func=cmd_register_game)

    p_st = sub.add_parser("status", help="Show Studio Hub or single-game status")
    p_st.add_argument("--hub", help="Studio Hub directory")
    p_st.add_argument("--game", help="Single game repo directory")
    p_st.add_argument("--json", action="store_true", help="Emit JSON output")
    p_st.set_defaults(func=cmd_status)

    p_val = sub.add_parser("validate-manifest", help="Validate 02-creative/manifest.json")
    p_val.add_argument("--game", required=True, help="Game repo directory")
    p_val.set_defaults(func=cmd_validate_manifest)

    p_app = sub.add_parser("approve-gate", help="Approve a stage gate after Studio Head sign-off")
    p_app.add_argument("--game", required=True, help="Game repo directory")
    p_app.add_argument("--stage", required=True, choices=list(GATE_NAMES.keys()))
    p_app.add_argument("--by", default="Studio Head", help="Approver label")
    p_app.add_argument("--notes", default="", help="Approval notes")
    p_app.add_argument("--force", action="store_true", help="Skip artifact precondition checks")
    p_app.set_defaults(func=cmd_approve_gate)

    p_pro = sub.add_parser("promote", help="Promote game to the next pipeline stage")
    p_pro.add_argument("--game", required=True, help="Game repo directory")
    p_pro.add_argument("--hub", help="Optional Studio Hub directory to sync studio.json")
    p_pro.set_defaults(func=cmd_promote)

    p_tkt = sub.add_parser("new-ticket", help="Create a production loop-back ticket")
    p_tkt.add_argument("--game", required=True, help="Game repo directory")
    p_tkt.add_argument("--title", required=True, help="Ticket summary")
    p_tkt.add_argument("--type", required=True, choices=["bug", "balance", "art_revision", "content_update"])
    p_tkt.add_argument("--severity", default="P2", choices=["P0", "P1", "P2", "P3"])
    p_tkt.add_argument("--target-stage", required=True, choices=["02-creative", "03-development"])
    p_tkt.add_argument("--evidence", default="", help="Relative path to telemetry digest or report")
    p_tkt.add_argument("--criteria", action="append", default=[], help="Acceptance criterion (repeatable)")
    p_tkt.set_defaults(func=cmd_new_ticket)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
