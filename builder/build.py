"""Orchestrate full build: load data → render template → write static site."""

from __future__ import annotations

import shutil
from pathlib import Path

from builder.load import load_week
from builder.render import render_dashboard

_STATIC_DIR = Path(__file__).parent / "static"


def build(data_root: Path, out_dir: Path, week: str) -> Path:
    """Build the dashboard for one week. Returns the index.html path."""
    week_data = load_week(data_root, week)
    html = render_dashboard(week_data)

    out_dir.mkdir(parents=True, exist_ok=True)
    index = out_dir / "index.html"
    index.write_text(html, encoding="utf-8")

    # Copy static assets
    target_static = out_dir / "static"
    if target_static.exists():
        shutil.rmtree(target_static)
    shutil.copytree(_STATIC_DIR, target_static)

    # robots.txt to discourage indexing
    (out_dir / "robots.txt").write_text("User-agent: *\nDisallow: /\n", encoding="utf-8")

    return index
