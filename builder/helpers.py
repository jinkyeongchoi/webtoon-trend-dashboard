"""Display helpers for the dashboard template."""

from __future__ import annotations

from datetime import datetime

DASH = "—"

_PROMO_COLORS = {
    "discount": "#ff8a65",
    "free": "#4facfe",
    "cashback": "#fbbf24",
    "curated": "#a78bfa",
    "subscription": "#4ade80",
    "other": "#94a3b8",
}


def dash_if_empty(value) -> str:
    """Return DASH for None / empty string, else stringified value."""
    if value is None or value == "":
        return DASH
    return str(value)


def format_genres(genres: list[str]) -> str:
    """Join genres with separator, or DASH if empty."""
    if not genres:
        return DASH
    return " · ".join(genres)


def format_period(start: str | None, end: str | None) -> str:
    """Format ISO datetimes as 'M/D ~ M/D' or DASH if both missing."""
    if not start and not end:
        return DASH

    def fmt(s: str | None) -> str:
        if not s:
            return "?"
        # Pydantic emits e.g. "2026-05-02T00:00:00Z" with Z suffix
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        return f"{dt.month}/{dt.day}"

    return f"{fmt(start)} ~ {fmt(end)}"


def promo_type_color(promo_type: str) -> str:
    """Return hex color for the promo type accent stripe."""
    return _PROMO_COLORS.get(promo_type, _PROMO_COLORS["other"])
