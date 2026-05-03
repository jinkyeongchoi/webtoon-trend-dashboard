"""Crawler shared utilities: ISO week helpers + rate-limited Playwright session."""

from __future__ import annotations

import asyncio
import re
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import date, timedelta

from playwright.async_api import Browser, BrowserContext, Page, async_playwright

_WEEK_RE = re.compile(r"^(\d{4})-W(\d{2})$")
_USER_AGENT = "WebtoonTrendDashboard/1.0 (+personal-research; contact via repo issues)"


def iso_week_label(d: date) -> str:
    """Return the ISO week label (e.g., '2026-W18') for the given date."""
    iso_year, iso_week, _ = d.isocalendar()
    return f"{iso_year}-W{iso_week:02d}"


def previous_iso_week(label: str) -> str:
    """Given '2026-W18', return '2026-W17' (handles year boundary)."""
    m = _WEEK_RE.match(label)
    if not m:
        raise ValueError(f"Invalid ISO week label: {label!r}")
    year, week = int(m.group(1)), int(m.group(2))
    monday = date.fromisocalendar(year, week, 1)
    prev = monday - timedelta(days=7)
    return iso_week_label(prev)


def week_date_range(label: str) -> tuple[date, date]:
    """Given '2026-W18', return (Monday, Sunday) of that week."""
    m = _WEEK_RE.match(label)
    if not m:
        raise ValueError(f"Invalid ISO week label: {label!r}")
    year, week = int(m.group(1)), int(m.group(2))
    monday = date.fromisocalendar(year, week, 1)
    return monday, monday + timedelta(days=6)


@asynccontextmanager
async def playwright_session(
    *, headless: bool = True, throttle_seconds: float = 2.0
) -> AsyncIterator[BrowserContext]:
    """Yield a Playwright Chromium browser context with a fixed UA + per-page rate limit.

    Each `page.goto()` waits at least `throttle_seconds` since the previous goto
    in the same context. Use this to be polite to crawled sites.
    """
    async with async_playwright() as pw:
        browser: Browser = await pw.chromium.launch(headless=headless)
        context = await browser.new_context(
            user_agent=_USER_AGENT,
            viewport={"width": 1280, "height": 900},
            locale="en-US",
        )
        # Single shared timestamp for the whole context; lock makes
        # read-sleep-write atomic so concurrent goto calls don't race.
        last_goto_at = 0.0
        goto_lock = asyncio.Lock()
        loop = asyncio.get_running_loop()

        original_new_page = context.new_page

        async def new_page_with_throttle() -> Page:
            page = await original_new_page()
            original_goto = page.goto

            async def throttled_goto(url: str, **kw):  # type: ignore[no-untyped-def]
                nonlocal last_goto_at
                async with goto_lock:
                    wait = throttle_seconds - (loop.time() - last_goto_at)
                    if wait > 0:
                        await asyncio.sleep(wait)
                    last_goto_at = loop.time()
                return await original_goto(url, **kw)

            page.goto = throttled_goto  # type: ignore[assignment]
            return page

        context.new_page = new_page_with_throttle  # type: ignore[assignment]
        try:
            yield context
        finally:
            await context.close()
            await browser.close()
