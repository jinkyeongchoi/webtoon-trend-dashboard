"""Load all platform JSON data for a given ISO week into a single dict."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

# Order = display order in dashboard (left to right)
PLATFORMS: tuple[str, ...] = (
    "ridi",
    "tapas",
    "tappytoon",
    "lezhin_us",
    "naver_series",
)
CONTENT_TYPES: tuple[str, ...] = ("webcomic", "webnovel")
SECTIONS: tuple[str, ...] = ("new_releases", "top_rankings", "promotions")


def _load_json(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def load_week(data_root: Path, week: str) -> dict[str, Any]:
    """Return a nested dict suitable for the Jinja2 template:

    {
      "week": "2026-W18",
      "platforms": {
        "tapas": {
          "available": True,
          "webcomic": {"meta": ..., "new_releases": [...], "top_rankings": [...], "promotions": [...]},
          "webnovel": {...},
        },
        "ridi": {"available": False},
        ...
      }
    }
    """
    out: dict[str, Any] = {"week": week, "platforms": {}}
    week_root = data_root / week
    for platform in PLATFORMS:
        p_dir = week_root / platform
        if not p_dir.exists():
            out["platforms"][platform] = {"available": False}
            continue
        platform_data: dict[str, Any] = {"available": True}
        for ctype in CONTENT_TYPES:
            ct_dir = p_dir / ctype
            if not ct_dir.exists():
                platform_data[ctype] = None
                continue
            ct_data: dict[str, Any] = {}
            for section in SECTIONS:
                section_data = _load_json(ct_dir / f"{section}.json")
                ct_data[section] = (section_data or {}).get("items", [])
            ct_data["meta"] = _load_json(ct_dir / "meta.json") or {}
            platform_data[ctype] = ct_data
        out["platforms"][platform] = platform_data
    return out
