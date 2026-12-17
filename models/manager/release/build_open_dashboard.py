"""Deterministic, zero-fabrication generator for the R-20 Open Release Dashboard.

Reads only verified on-disk sources (`roadmap-status.json`, `mof.json`,
`team/bench/LEADERBOARD.md`, and `release_gate.py`) and writes a self-contained
HTML snapshot (`models/manager/release/open_dashboard.html`) with strict
separation between synthetic pilot numbers and production real-world telemetry.
"""

from __future__ import annotations

import html
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from models.manager.release.release_gate import (
    DEFAULT_MANIFEST,
    DEFAULT_STATUS,
    REPO_ROOT,
    evaluate_release_readiness,
)

DEFAULT_LEADERBOARD = REPO_ROOT / "team" / "bench" / "LEADERBOARD.md"
DEFAULT_OUTPUT = REPO_ROOT / "models" / "manager" / "release" / "open_dashboard.html"


def parse_leaderboard_rows(markdown_text: str) -> list[dict[str, str]]:
    """Extract markdown table rows from `team/bench/LEADERBOARD.md`."""
    rows: list[dict[str, str]] = []
    in_table = False
    for raw_line in markdown_text.splitlines():
        line = raw_line.strip()
        if line.startswith("| Model |"):
            in_table = True
            continue
        if in_table:
            if not line.startswith("|"):
                break
            if re.match(r"^\|\s*:?---", line):
                continue
            cells = [c.strip().strip("`") for c in line.strip("|").split("|")]
            if len(cells) >= 5:
                rows.append(
                    {
                        "model": cells[0],
                        "cases": cells[1],
                        "accuracy": cells[2],
                        "mae": cells[3],
                        "promptfoo": cells[4],
                    }
                )
    return rows


def render_open_dashboard_html(
    *,
    manifest_path: Path = DEFAULT_MANIFEST,
    status_path: Path = DEFAULT_STATUS,
    leaderboard_path: Path = DEFAULT_LEADERBOARD,
    repo_root: Path = REPO_ROOT,
    generated_at: str | None = None,
) -> str:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    roadmap = json.loads(status_path.read_text(encoding="utf-8"))
    readiness = evaluate_release_readiness(
        manifest,
        roadmap_status=roadmap,
        repo_root=repo_root,
        inspect_artifacts=True,
    )
    lb_rows = (
        parse_leaderboard_rows(leaderboard_path.read_text(encoding="utf-8"))
        if leaderboard_path.exists()
        else []
    )
    items = roadmap.get("items", [])
    passed_count = sum(1 for item in items if item.get("passes") is True)
    total_count = len(items)
    ts = generated_at or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    def esc(val: Any) -> str:
        return html.escape(str(val), quote=True)

    roadmap_rows_html = "\n".join(
        f"<tr><td><code>{esc(it.get('id', ''))}</code></td>"
        f"<td>{esc(it.get('title', it.get('name', '')))}</td>"
        f"<td><span class='badge {'ok' if it.get('passes') is True else 'pending'}'>"
        f"{'PASSED' if it.get('passes') is True else 'OPEN'}</span></td></tr>"
        for it in items
    )

    lb_rows_html = "\n".join(
        f"<tr><td><code>{esc(r['model'])}</code></td>"
        f"<td>{esc(r['cases'])}</td>"
        f"<td>{esc(r['accuracy'])}</td>"
        f"<td>{esc(r['promptfoo'])}</td></tr>"
        for r in lb_rows
    )

    components_ok = readiness.get("components_ok", [])
    blockers = readiness.get("blockers", [])
    blockers_html = (
        "\n".join(f"<li><code>{esc(b)}</code></li>" for b in blockers)
        if blockers
        else "<li>None — ready for Class III release.</li>"
    )
    ok_html = "\n".join(f"<li><code>{esc(c)}</code></li>" for c in components_ok)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Anicca Manager — R-20 Open Release Dashboard</title>
  <style>
    :root {{ --bg:#0d1117; --card:#161b22; --ink:#e6edf3; --muted:#8b949e; --ok:#2ea043; --warn:#d29922; --border:#30363d; }}
    body {{ margin:0; font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif; background:var(--bg); color:var(--ink); line-height:1.55; }}
    main {{ max-width:980px; margin:0 auto; padding:28px 20px 64px; }}
    h1,h2 {{ margin:0 0 12px; }}
    h1 {{ font-size:1.75rem; }}
    h2 {{ font-size:1.15rem; margin-top:28px; border-bottom:1px solid var(--border); padding-bottom:6px; }}
    p.meta {{ color:var(--muted); font-size:0.9rem; margin:4px 0 18px; }}
    .grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(210px,1fr)); gap:12px; margin:16px 0; }}
    .card {{ background:var(--card); border:1px solid var(--border); border-radius:10px; padding:14px 16px; }}
    .metric {{ font-size:1.5rem; font-weight:700; margin-top:4px; }}
    .label {{ color:var(--muted); font-size:0.82rem; text-transform:uppercase; letter-spacing:0.04em; }}
    .notice {{ background:#1f1d14; border:1px solid var(--warn); border-radius:8px; padding:12px 14px; font-size:0.92rem; margin:14px 0; }}
    table {{ width:100%; border-collapse:collapse; margin-top:10px; font-size:0.9rem; }}
    th,td {{ text-align:left; padding:8px 10px; border-bottom:1px solid var(--border); }}
    th {{ color:var(--muted); font-weight:600; }}
    code {{ font-family:ui-monospace,SFMono-Regular,Menlo,monospace; font-size:0.86em; }}
    .badge {{ display:inline-block; padding:2px 8px; border-radius:999px; font-size:0.75rem; font-weight:600; }}
    .badge.ok {{ background:rgba(46,160,67,0.2); color:#3fb950; }}
    .badge.pending {{ background:rgba(210,153,34,0.2); color:#e3b341; }}
    ul {{ margin:8px 0 0 18px; padding:0; }}
    li {{ margin:4px 0; }}
  </style>
</head>
<body>
<main>
  <h1>Anicca Manager — R-20 Open Release Dashboard</h1>
  <p class="meta">Generated from verified repository sources at <code>{esc(ts)}</code> · License: CC-BY-4.0 · Public mirror: <code>https://aniccaai.com/open/</code></p>

  <div class="notice">
    <strong>Strict Synthetic vs. Real Data Separation:</strong> Production real-world telemetry (<code>is_synthetic=false</code>) is isolated from synthetic pilot benchmarks. External AI-detection (Pangram), human blind Multi-User Turing, and live Oogiri audience metrics remain <code>UNMEASURED</code> until live R-10 / R-11 / R-14 collection completes.
  </div>

  <div class="grid">
    <div class="card">
      <div class="label">Roadmap Gates Passed</div>
      <div class="metric">{passed_count} / {total_count}</div>
    </div>
    <div class="card">
      <div class="label">MOF Components Verified</div>
      <div class="metric">{len(components_ok)}</div>
    </div>
    <div class="card">
      <div class="label">Remaining R-20 Blockers</div>
      <div class="metric">{len(blockers)}</div>
    </div>
    <div class="card">
      <div class="label">Real Production Cases (R-10)</div>
      <div class="metric">0 (Pending Deploy)</div>
    </div>
  </div>

  <h2>1. Simulator Leaderboard (Synthetic Pilot, n = 20)</h2>
  <table>
    <thead><tr><th>Model</th><th>Cases</th><th>Action / Pass Acc [95% CI]</th><th>Promptfoo Quality</th></tr></thead>
    <tbody>
      {lb_rows_html}
    </tbody>
  </table>

  <h2>2. Model Openness Framework (Class III) Audit</h2>
  <div class="grid">
    <div class="card">
      <div class="label">Verified Components ({len(components_ok)})</div>
      <ul>{ok_html}</ul>
    </div>
    <div class="card">
      <div class="label">Active Release Blockers ({len(blockers)})</div>
      <ul>{blockers_html}</ul>
    </div>
  </div>

  <h2>3. Roadmap Gate Ledger (R-01 to R-20)</h2>
  <table>
    <thead><tr><th>Gate</th><th>Scope</th><th>Status</th></tr></thead>
    <tbody>
      {roadmap_rows_html}
    </tbody>
  </table>
</main>
</body>
</html>
"""


def build_open_dashboard(
    *,
    output_path: Path = DEFAULT_OUTPUT,
    manifest_path: Path = DEFAULT_MANIFEST,
    status_path: Path = DEFAULT_STATUS,
    leaderboard_path: Path = DEFAULT_LEADERBOARD,
    repo_root: Path = REPO_ROOT,
    generated_at: str | None = None,
) -> Path:
    html_text = render_open_dashboard_html(
        manifest_path=manifest_path,
        status_path=status_path,
        leaderboard_path=leaderboard_path,
        repo_root=repo_root,
        generated_at=generated_at,
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html_text, encoding="utf-8")
    return output_path


if __name__ == "__main__":
    out = build_open_dashboard()
    print(f"Wrote {out}")
