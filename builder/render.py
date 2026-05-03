"""Render the dashboard HTML from week-aggregated data."""

from __future__ import annotations

from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from builder.helpers import dash_if_empty, format_genres, format_period, promo_type_color

PLATFORM_DISPLAY_NAMES = {
    "ridi": "리디",
    "tapas": "타파스",
    "tappytoon": "태피툰",
    "lezhin_us": "레진 US",
    "naver_series": "네이버시리즈",
}

_TEMPLATE_DIR = Path(__file__).parent / "templates"


def _make_env() -> Environment:
    env = Environment(
        loader=FileSystemLoader(_TEMPLATE_DIR),
        autoescape=select_autoescape(["html"]),
        trim_blocks=True,
        lstrip_blocks=True,
    )
    env.globals["dash_if_empty"] = dash_if_empty
    env.globals["format_genres"] = format_genres
    env.globals["format_period"] = format_period
    env.globals["promo_type_color"] = promo_type_color
    env.globals["platform_display_names"] = PLATFORM_DISPLAY_NAMES
    return env


def render_dashboard(week_data: dict) -> str:
    env = _make_env()
    template = env.get_template("dashboard.html")
    return template.render(**week_data)
