"""Tapas (tapas.io) crawler."""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from crawlers._base import BasePlatformCrawler
from crawlers._types import (
    ContentType,
    NewRelease,
    PromotionItem,
    PromotionScope,
    PromotionType,
    TopRankingItem,
)
from crawlers._utils import iso_week_label, previous_iso_week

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


_PROMO_KEYWORDS = {
    PromotionType.CASHBACK: ["cashback", "캐시백", "포인트 적립"],
    PromotionType.DISCOUNT: ["discount", "% off", "할인"],
    PromotionType.FREE: ["free", "무료", "1화 무료", "first chapter"],
    PromotionType.CURATED: ["featured", "curated", "기획전", "특집", "collection"],
    PromotionType.SUBSCRIPTION: ["membership", "subscription", "premium", "멤버십"],
}


def classify_promo_type(title: str, description: str) -> PromotionType:
    text = f"{title} {description}".lower()
    for ptype, keywords in _PROMO_KEYWORDS.items():
        if any(k.lower() in text for k in keywords):
            return ptype
    return PromotionType.OTHER


_SCOPE_MAP = {
    "comic": PromotionScope.COMIC,
    "comics": PromotionScope.COMIC,
    "novel": PromotionScope.NOVEL,
    "novels": PromotionScope.NOVEL,
    "all": PromotionScope.ALL,
    "전체": PromotionScope.ALL,
    "코믹": PromotionScope.COMIC,
    "소설": PromotionScope.NOVEL,
}


def _parse_period(text: str) -> tuple[datetime | None, datetime | None]:
    m = re.search(r"(\d{4}-\d{2}-\d{2})\s*[~\-–]\s*(\d{4}-\d{2}-\d{2})", text)
    if not m:
        return None, None
    return datetime.fromisoformat(m.group(1)), datetime.fromisoformat(m.group(2))


_COUNT_RE = re.compile(r"(\d+)\s*(series|works|개|작품)", re.IGNORECASE)


def parse_promotions(html: str) -> list[PromotionItem]:
    soup = BeautifulSoup(html, "lxml")
    items: list[PromotionItem] = []
    for card in soup.select(".promo-list .promo-card"):
        link_el = card.select_one("a.promo-link")
        title_el = card.select_one(".promo-title")
        if not (link_el and title_el and link_el.get("href")):
            continue
        desc_el = card.select_one(".promo-desc")
        period_el = card.select_one(".promo-period")
        banner_el = card.select_one("img.promo-banner")
        scope_el = card.select_one(".promo-scope")
        count_el = card.select_one(".promo-count")

        title = title_el.get_text(strip=True)
        description = desc_el.get_text(strip=True) if desc_el else None
        period_start, period_end = (
            _parse_period(period_el.get_text(" ", strip=True)) if period_el else (None, None)
        )
        scope_raw = scope_el.get_text(strip=True).lower() if scope_el else "all"
        scope = _SCOPE_MAP.get(scope_raw, PromotionScope.ALL)
        count = 0
        if count_el:
            cm = _COUNT_RE.search(count_el.get_text(strip=True))
            if cm:
                count = int(cm.group(1))

        items.append(
            PromotionItem(
                title=title,
                description=description,
                period_start=period_start,
                period_end=period_end,
                url=urljoin(_BASE_URL, link_el["href"]),
                banner_url=banner_el["src"] if banner_el else None,
                scope=scope,
                promo_type=classify_promo_type(title, description or ""),
                included_works_count=count,
            )
        )
    return items


class TapasCrawler(BasePlatformCrawler):
    platform = "tapas"

    URLS = {
        ContentType.WEBCOMIC: {
            "new_releases": f"{_BASE_URL}/comics?browse=NEW",
            "top_rankings": f"{_BASE_URL}/comics?browse=POPULAR",
            "promotions": f"{_BASE_URL}/events",
        },
        ContentType.WEBNOVEL: {
            "new_releases": f"{_BASE_URL}/novels?browse=NEW",
            "top_rankings": f"{_BASE_URL}/novels?browse=POPULAR",
            "promotions": f"{_BASE_URL}/events",
        },
    }

    def __init__(
        self,
        context,  # noqa: ANN001 — playwright BrowserContext, typed in BasePlatformCrawler
        content_type: ContentType,
        *,
        prev_data_root: Path | None = None,
    ) -> None:
        super().__init__(context, content_type)
        self._prev_data_root = prev_data_root

    async def _fetch_html(self, url: str) -> str:
        page = await self.context.new_page()
        try:
            await page.goto(url, wait_until="networkidle", timeout=30_000)
            return await page.content()
        finally:
            await page.close()

    async def fetch_new_releases(self):
        html = await self._fetch_html(self.URLS[self.content_type]["new_releases"])
        return parse_new_releases(html)

    async def fetch_top_rankings(self):
        html = await self._fetch_html(self.URLS[self.content_type]["top_rankings"])
        prev_rankings = self._load_prev_rankings()
        return parse_top_rankings(html, prev_rankings=prev_rankings)

    async def fetch_promotions(self):
        html = await self._fetch_html(self.URLS[self.content_type]["promotions"])
        return parse_promotions(html)

    def _load_prev_rankings(self) -> list[dict] | None:
        if not self._prev_data_root:
            return None
        this_week = iso_week_label(datetime.now(UTC).date())
        prev_week = previous_iso_week(this_week)
        path = (
            self._prev_data_root
            / prev_week
            / self.platform
            / self.content_type.value
            / "top_rankings.json"
        )
        if not path.exists():
            return None
        return json.loads(path.read_text(encoding="utf-8"))["items"]
