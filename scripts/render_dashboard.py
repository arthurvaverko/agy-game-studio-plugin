#!/usr/bin/env python3
"""Interactive HTML Dashboard & Visual Asset Review Board renderer.

Zero external dependencies. Produces self-contained HTML artifacts that render
cleanly inside Antigravity or any browser:
  1. `studio` mode: Studio Floor Kanban across all games in a Studio Hub.
  2. `assets` mode: Visual Storyboard & Draft/Approved Asset Review Board for a
     single game, with embedded images and interactive Approve/Revise checklist
     that generates a copy-ready review message for Antigravity chat.
"""

from __future__ import annotations

import argparse
import base64
import html
import json
import mimetypes
from pathlib import Path
import sys
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import studio_cli  # noqa: E402

STAGE_META = [
    ("01-inception", "01 · Inception", "Research, GDD & Asset Brief", "#38bdf8"),
    ("02-creative", "02 · Creative", "Style Bible, Storyboards & Assets", "#c084fc"),
    ("03-development", "03 · Development", "Architecture, Code & Playtest QA", "#34d399"),
    ("04-production", "04 · Production", "Releases, Telemetry & Live Ops", "#fbbf24"),
]

BASE_CSS = """
:root {
  --bg: #0b0f19;
  --surface: #121826;
  --surface-2: #192235;
  --border: #263149;
  --text: #e6edf7;
  --muted: #93a4c3;
  --ok: #22c55e;
  --warn: #f59e0b;
  --danger: #ef4444;
  --accent: #60a5fa;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  font-family: Inter, ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
  background: radial-gradient(circle at top right, #162038 0%, var(--bg) 55%);
  color: var(--text);
  line-height: 1.45;
  min-height: 100vh;
}
.wrap { max-width: 1380px; margin: 0 auto; padding: 28px 24px 64px; }
header {
  display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end;
  gap: 16px; padding-bottom: 20px; border-bottom: 1px solid var(--border); margin-bottom: 24px;
}
h1 { margin: 0; font-size: 1.65rem; letter-spacing: -0.02em; }
.subtitle { color: var(--muted); font-size: 0.92rem; margin-top: 4px; }
.kpi-strip { display: flex; flex-wrap: wrap; gap: 10px; }
.kpi {
  background: var(--surface); border: 1px solid var(--border); border-radius: 10px;
  padding: 10px 14px; min-width: 112px;
}
.kpi .val { font-size: 1.25rem; font-weight: 700; }
.kpi .lbl { font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.06em; color: var(--muted); }
.board { display: grid; grid-template-columns: repeat(4, minmax(250px, 1fr)); gap: 16px; }
@media (max-width: 1080px) { .board { grid-template-columns: repeat(2, minmax(240px, 1fr)); } }
@media (max-width: 640px) { .board { grid-template-columns: 1fr; } }
.col {
  background: rgba(18, 24, 38, 0.85); border: 1px solid var(--border); border-radius: 14px;
  padding: 14px; display: flex; flex-direction: column; gap: 12px;
}
.col-head { display: flex; justify-content: space-between; align-items: center; padding-bottom: 10px; border-bottom: 1px solid var(--border); }
.col-title { font-weight: 700; font-size: 0.95rem; display: flex; align-items: center; gap: 8px; }
.dot { width: 9px; height: 9px; border-radius: 999px; display: inline-block; }
.col-sub { font-size: 0.76rem; color: var(--muted); margin-top: 2px; }
.count-pill {
  background: var(--surface-2); border: 1px solid var(--border); border-radius: 999px;
  padding: 2px 9px; font-size: 0.76rem; font-weight: 600; color: var(--muted);
}
.card {
  background: var(--surface-2); border: 1px solid var(--border); border-radius: 12px;
  padding: 14px; display: flex; flex-direction: column; gap: 10px;
  transition: border-color 0.15s ease, transform 0.15s ease;
}
.card:hover { border-color: #3d5278; transform: translateY(-1px); }
.card-title { font-weight: 700; font-size: 1rem; display: flex; justify-content: space-between; gap: 8px; }
.card-pitch { color: var(--muted); font-size: 0.84rem; }
.badges { display: flex; flex-wrap: wrap; gap: 6px; }
.badge {
  font-size: 0.72rem; font-weight: 600; padding: 3px 8px; border-radius: 999px;
  border: 1px solid var(--border); background: var(--surface); color: var(--muted);
}
.badge.approved { color: #86efac; border-color: rgba(34, 197, 94, 0.4); background: rgba(34, 197, 94, 0.12); }
.badge.ready_for_review { color: #fde68a; border-color: rgba(245, 158, 11, 0.45); background: rgba(245, 158, 11, 0.14); }
.badge.changes_requested { color: #fca5a5; border-color: rgba(239, 68, 68, 0.45); background: rgba(239, 68, 68, 0.14); }
.meta-row { display: flex; justify-content: space-between; font-size: 0.76rem; color: var(--muted); border-top: 1px solid var(--border); padding-top: 8px; }
.empty { color: var(--muted); font-size: 0.84rem; font-style: italic; padding: 14px 4px; text-align: center; }

.section-title { font-size: 1.15rem; margin: 28px 0 12px; display: flex; align-items: center; gap: 10px; }
.gallery { display: grid; grid-template-columns: repeat(auto-fill, minmax(270px, 1fr)); gap: 16px; }
.asset-card {
  background: var(--surface); border: 1px solid var(--border); border-radius: 12px; overflow: hidden;
  display: flex; flex-direction: column;
}
.asset-card.status-approve { border-color: var(--ok); box-shadow: 0 0 0 1px rgba(34,197,94,0.35); }
.asset-card.status-revise { border-color: var(--danger); box-shadow: 0 0 0 1px rgba(239,68,68,0.35); }
.thumb {
  height: 190px; display: flex; align-items: center; justify-content: center; padding: 10px;
  background-color: #161d2f;
  background-image: linear-gradient(45deg, #1d263b 25%, transparent 25%),
    linear-gradient(-45deg, #1d263b 25%, transparent 25%),
    linear-gradient(45deg, transparent 75%, #1d263b 75%),
    linear-gradient(-45deg, transparent 75%, #1d263b 75%);
  background-size: 20px 20px;
  background-position: 0 0, 0 10px, 10px -10px, -10px 0;
}
.thumb img { max-width: 100%; max-height: 100%; object-fit: contain; image-rendering: auto; border-radius: 4px; }
.asset-body { padding: 12px; display: flex; flex-direction: column; gap: 8px; flex: 1; }
.asset-name { font-weight: 700; font-size: 0.9rem; word-break: break-word; }
.asset-sub { font-size: 0.76rem; color: var(--muted); }
.review-actions { display: flex; gap: 8px; margin-top: auto; }
button {
  cursor: pointer; border-radius: 8px; border: 1px solid var(--border);
  background: var(--surface-2); color: var(--text); font-size: 0.8rem; font-weight: 600;
  padding: 6px 10px; transition: all 0.12s ease;
}
button:hover { border-color: var(--accent); }
button.btn-approve.active { background: rgba(34, 197, 94, 0.22); border-color: var(--ok); color: #bbf7d0; }
button.btn-revise.active { background: rgba(239, 68, 68, 0.22); border-color: var(--danger); color: #fecaca; }
.note-input {
  width: 100%; background: #0e1422; color: var(--text); border: 1px solid var(--border);
  border-radius: 8px; padding: 6px 8px; font-size: 0.8rem; display: none;
}
.asset-card.status-revise .note-input { display: block; }
.review-dock {
  position: sticky; bottom: 16px; margin-top: 28px;
  background: rgba(18, 24, 38, 0.96); backdrop-filter: blur(8px);
  border: 1px solid #354769; border-radius: 14px; padding: 14px 18px;
  display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px;
}
.btn-primary {
  background: linear-gradient(135deg, #3b82f6, #8b5cf6); border: none; color: #fff; padding: 9px 16px;
}
pre.summary-box {
  background: #0c1220; border: 1px solid var(--border); border-radius: 10px; padding: 12px;
  font-size: 0.8rem; color: #cbd5e1; white-space: pre-wrap; display: none; margin-top: 12px;
}
"""


def esc(val: Any) -> str:
    return html.escape(str(val if val is not None else ""))


def file_to_data_uri(path: Path) -> str:
    mime, _ = mimetypes.guess_type(str(path))
    mime = mime or "application/octet-stream"
    raw = path.read_bytes()
    b64 = base64.b64encode(raw).decode("ascii")
    return f"data:{mime};base64,{b64}"


def render_studio_html(hub_dir: Path) -> str:
    studio = studio_cli.read_json(hub_dir / "studio.json")
    games: list[dict[str, Any]] = []
    for entry in studio.get("games", []):
        repo_dir = studio_cli.resolve_repo_path(hub_dir, entry["repo_path"])
        if (repo_dir / "game.json").is_file():
            games.append(studio_cli.inspect_game(repo_dir))

    by_stage: dict[str, list[dict[str, Any]]] = {slug: [] for slug, _, _, _ in STAGE_META}
    for g in games:
        st = g.get("current_stage", "01-inception")
        by_stage.setdefault(st, []).append(g)

    total_approved = sum(g["counts"]["approved_assets"] for g in games)
    total_drafts = sum(g["counts"]["draft_assets"] for g in games)
    total_bugs = sum(g["counts"]["open_p0_p1_bugs"] for g in games)
    total_tickets = sum(g["counts"]["open_tickets"] for g in games)

    cols_html: list[str] = []
    for stage_key, stage_label, stage_desc, color in STAGE_META:
        cards = by_stage.get(stage_key, [])
        cards_markup: list[str] = []
        for g in cards:
            c = g["counts"]
            gates = g["gates"]
            gate_badges = "".join(
                f'<span class="badge {esc(gates[k])}">G{idx}: {esc(gates[k].replace("_", " "))}</span>'
                for idx, k in enumerate(["01-inception", "02-creative", "03-development"], start=1)
            )
            cards_markup.append(
                f"""
                <div class="card">
                  <div class="card-title">
                    <span>{esc(g['title'])}</span>
                    <span class="badge">{esc(g.get('engine') or 'custom')}</span>
                  </div>
                  <div class="card-pitch">{esc(g.get('pitch') or 'No pitch set yet.')}</div>
                  <div class="badges">{gate_badges}</div>
                  <div class="meta-row">
                    <span>🎨 {c['approved_assets']} ok / {c['draft_assets']} draft</span>
                    <span>🐞 {c['open_p0_p1_bugs']} · 🎫 {c['open_tickets']}</span>
                  </div>
                </div>
                """
            )
        body = "".join(cards_markup) if cards_markup else '<div class="empty">No games in this stage</div>'
        cols_html.append(
            f"""
            <section class="col">
              <div class="col-head">
                <div>
                  <div class="col-title"><span class="dot" style="background:{color}"></span>{esc(stage_label)}</div>
                  <div class="col-sub">{esc(stage_desc)}</div>
                </div>
                <span class="count-pill">{len(cards)}</span>
              </div>
              {body}
            </section>
            """
        )

    studio_name = studio.get("studio_name", "Antigravity Game Studio")
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{esc(studio_name)} — Studio Floor</title>
  <style>{BASE_CSS}</style>
</head>
<body>
  <div class="wrap">
    <header>
      <div>
        <h1>🎮 {esc(studio_name)}</h1>
        <div class="subtitle">Studio Floor Pipeline · Hub: <code>{esc(hub_dir)}</code></div>
      </div>
      <div class="kpi-strip">
        <div class="kpi"><div class="val">{len(games)}</div><div class="lbl">Active Games</div></div>
        <div class="kpi"><div class="val">{total_approved}</div><div class="lbl">Approved Art</div></div>
        <div class="kpi"><div class="val">{total_drafts}</div><div class="lbl">Pending Drafts</div></div>
        <div class="kpi"><div class="val">{total_bugs}</div><div class="lbl">Open P0/P1</div></div>
        <div class="kpi"><div class="val">{total_tickets}</div><div class="lbl">Live Tickets</div></div>
      </div>
    </header>
    <main class="board">
      {"".join(cols_html)}
    </main>
  </div>
</body>
</html>
"""


def render_assets_html(game_dir: Path) -> str:
    info = studio_cli.inspect_game(game_dir)
    img_exts = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg"}

    def list_images(rel: str) -> list[Path]:
        d = game_dir / rel
        if not d.exists():
            return []
        return sorted([f for f in d.iterdir() if f.is_file() and f.suffix.lower() in img_exts])

    moodboards = list_images("02-creative/moodboard")
    storyboards = list_images("02-creative/storyboards")
    drafts = list_images("02-creative/assets/drafts")
    approved = list_images("02-creative/assets/approved")

    def build_gallery(items: list[Path], section_tag: str, reviewable: bool) -> str:
        if not items:
            return '<div class="empty">No visual files in this folder yet.</div>'
        cards: list[str] = []
        for f in items:
            item_id = f"{section_tag}/{f.stem}"
            uri = file_to_data_uri(f)
            size_kb = max(1, round(f.stat().st_size / 1024))
            controls = ""
            if reviewable:
                controls = f"""
                <div class="review-actions">
                  <button type="button" class="btn-approve" onclick="setDecision(this, '{esc(item_id)}', 'approve')">✓ Approve</button>
                  <button type="button" class="btn-revise" onclick="setDecision(this, '{esc(item_id)}', 'revise')">✎ Revise</button>
                </div>
                <input class="note-input" type="text" placeholder="Revision feedback for artist..." oninput="setNote('{esc(item_id)}', this.value)" />
                """
            cards.append(
                f"""
                <article class="asset-card" data-id="{esc(item_id)}">
                  <div class="thumb"><img src="{uri}" alt="{esc(f.name)}" /></div>
                  <div class="asset-body">
                    <div class="asset-name">{esc(f.name)}</div>
                    <div class="asset-sub">{esc(section_tag)} · {size_kb} KB</div>
                    {controls}
                  </div>
                </article>
                """
            )
        return f'<div class="gallery">{"".join(cards)}</div>'

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{esc(info['title'])} — Creative Review Board</title>
  <style>{BASE_CSS}</style>
</head>
<body>
  <div class="wrap">
    <header>
      <div>
        <h1>🎨 {esc(info['title'])} — Creative Review Board</h1>
        <div class="subtitle">Stage: <strong>{esc(info['current_stage'])}</strong> · Gate 2 (Creative Lock): <span class="badge {esc(info['gates']['02-creative'])}">{esc(info['gates']['02-creative'])}</span></div>
      </div>
      <div class="kpi-strip">
        <div class="kpi"><div class="val">{len(moodboards)}</div><div class="lbl">Moodboards</div></div>
        <div class="kpi"><div class="val">{len(storyboards)}</div><div class="lbl">Storyboards</div></div>
        <div class="kpi"><div class="val">{len(drafts)}</div><div class="lbl">Draft Assets</div></div>
        <div class="kpi"><div class="val">{len(approved)}</div><div class="lbl">Approved</div></div>
      </div>
    </header>

    <h2 class="section-title">1. Art Director Moodboard Anchors</h2>
    {build_gallery(moodboards, "moodboard", reviewable=False)}

    <h2 class="section-title">2. Storyboard Key Frames (Reviewable)</h2>
    {build_gallery(storyboards, "storyboard", reviewable=True)}

    <h2 class="section-title">3. Asset Drafts Awaiting Sign-Off (Reviewable)</h2>
    {build_gallery(drafts, "draft", reviewable=True)}

    <h2 class="section-title">4. Approved Production Assets</h2>
    {build_gallery(approved, "approved", reviewable=False)}

    <div class="review-dock">
      <div>
        <strong id="review-count">0 items reviewed</strong>
        <span class="subtitle" style="margin-left:8px;">Mark storyboards/drafts above, then copy your sign-off back to Antigravity.</span>
      </div>
      <div style="display:flex; gap:8px;">
        <button type="button" onclick="approveAll()">Approve All Reviewable</button>
        <button type="button" class="btn-primary" onclick="exportSummary()">Copy Review Summary</button>
      </div>
    </div>
    <pre id="summary-box" class="summary-box"></pre>
  </div>

  <script>
    const decisions = {{}};
    const notes = {{}};
    function setDecision(btn, id, state) {{
      decisions[id] = state;
      const card = btn.closest('.asset-card');
      card.classList.remove('status-approve', 'status-revise');
      card.classList.add(state === 'approve' ? 'status-approve' : 'status-revise');
      card.querySelectorAll('button').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      updateCount();
    }}
    function setNote(id, val) {{ notes[id] = val; }}
    function updateCount() {{
      const n = Object.keys(decisions).length;
      document.getElementById('review-count').textContent = n + ' item' + (n === 1 ? '' : 's') + ' reviewed';
    }}
    function approveAll() {{
      document.querySelectorAll('.asset-card .btn-approve').forEach(btn => btn.click());
    }}
    function exportSummary() {{
      const approved = [];
      const revise = [];
      for (const [id, st] of Object.entries(decisions)) {{
        if (st === 'approve') approved.push(id);
        else revise.push(id + (notes[id] ? ': ' + notes[id] : ''));
      }}
      const lines = [
        'Creative Review for {esc(info["slug"])}:',
        'Approved (' + approved.length + '): ' + (approved.join(', ') || 'none'),
        'Revisions Requested (' + revise.length + '):'
      ];
      if (revise.length) revise.forEach(r => lines.push('  - ' + r));
      else lines.push('  - none');
      const text = lines.join('\\n');
      const box = document.getElementById('summary-box');
      box.textContent = text;
      box.style.display = 'block';
      if (navigator.clipboard) navigator.clipboard.writeText(text).catch(() => {{}});
    }}
  </script>
</body>
</html>
"""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Render Antigravity Game Studio HTML dashboards")
    sub = parser.add_subparsers(dest="mode", required=True)

    p_studio = sub.add_parser("studio", help="Render Studio Floor Kanban HTML")
    p_studio.add_argument("--hub", required=True, help="Studio Hub directory")
    p_studio.add_argument("--out", required=True, help="Output .html file path")

    p_assets = sub.add_parser("assets", help="Render Creative Asset & Storyboard Review HTML")
    p_assets.add_argument("--game", required=True, help="Game repo directory")
    p_assets.add_argument("--out", required=True, help="Output .html file path")

    args = parser.parse_args(argv)
    out_path = Path(args.out).expanduser().resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    if args.mode == "studio":
        html_doc = render_studio_html(Path(args.hub).expanduser().resolve())
    else:
        html_doc = render_assets_html(Path(args.game).expanduser().resolve())

    out_path.write_text(html_doc, encoding="utf-8")
    print(f"Rendered {args.mode} dashboard -> {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
