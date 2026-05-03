"""Tapas (tapas.io) crawler."""

from __future__ import annotations

from datetime import datetime
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from crawlers._types import NewRelease

_BASE_URL = "https://tapas.io"


def parse_new_releases(html: str) -> list[NewRelease]:
    soup = BeautifulSoup(html, "lxml")
    items: list[NewRelease] = []
    for li in soup.select(".series-list .series-item"):
        link_el = li.select_one("a.series-link")
        if not link_el or not link_el.get("href"):
            continue
        title_el = li.select_one(".series-title")
        thumb_el = li.select_one("img.series-thumb")
        creator_el = li.select_one(".series-creator")
        time_el = li.select_one("time.series-pubdate")
        if not (title_el and thumb_el and time_el):
            continue
        author_text = (creator_el.get_text(strip=True) if creator_el else "") or None
        if author_text and author_text.lower().startswith("by "):
            author_text = author_text[3:].strip()
        items.append(
            NewRelease(
                title_ko=None,
                title_en=title_el.get_text(strip=True),
                author=author_text,
                genres=[g.get_text(strip=True) for g in li.select(".series-genre")],
                url=urljoin(_BASE_URL, link_el["href"]),
                thumbnail_url=thumb_el["src"],
                published_at=datetime.fromisoformat(
                    time_el["datetime"].replace("Z", "+00:00")
                ),
            )
        )
    return items
