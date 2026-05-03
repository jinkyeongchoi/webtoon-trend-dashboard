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


from crawlers._types import TopRankingItem


def parse_top_rankings(
    html: str, *, prev_rankings: list[dict] | None
) -> list[TopRankingItem]:
    """Parse Tapas ranking page. prev_rankings (a list of {rank, url, ...}) used to
    compute prev_rank for the change indicator."""
    soup = BeautifulSoup(html, "lxml")
    prev_url_to_rank = {row["url"]: row["rank"] for row in (prev_rankings or [])}

    items: list[TopRankingItem] = []
    for li in soup.select(".ranking-list .ranking-item"):
        rank_attr = li.get("data-rank")
        link_el = li.select_one("a.ranking-link")
        title_el = li.select_one(".ranking-title")
        thumb_el = li.select_one("img.ranking-thumb")
        rating_el = li.select_one(".ranking-rating")
        if not (rank_attr and link_el and title_el and thumb_el and link_el.get("href")):
            continue
        url = urljoin(_BASE_URL, link_el["href"])
        rating = float(rating_el.get_text(strip=True)) if rating_el else None
        items.append(
            TopRankingItem(
                rank=int(rank_attr),
                prev_rank=prev_url_to_rank.get(url),
                title_ko=None,
                title_en=title_el.get_text(strip=True),
                author=None,
                genres=[g.get_text(strip=True) for g in li.select(".ranking-genre")],
                url=url,
                thumbnail_url=thumb_el["src"],
                view_count=None,
                rating=rating,
            )
        )
    return items
