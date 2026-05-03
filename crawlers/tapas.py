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

_CONTENT_TYPE_TO_CATEGORY = {
    ContentType.WEBCOMIC: "COMIC",
    ContentType.WEBNOVEL: "NOVEL",
}


def _iter_series_articles(soup: BeautifulSoup, *, category: str):
    """Yield (article, inner_div, anchor) tuples for cards matching the given category.

    Real Tapas listing cards are wrapped in <article> with structure:
        <article>
          <a href="/series/{id}">
            <div category="COMIC|NOVEL" title="..."> ... <img class="size-full object-cover"> ... </div>
          </a>
        </article>
    Featured/hero cards (occasionally present) lack the [title] attribute and are skipped.
    """
    for article in soup.select("article"):
        anchor = article.select_one('a[href^="/series/"]')
        if not anchor:
            continue
        inner = anchor.select_one("div[title][category]")
        if not inner:
            continue
        if inner.get("category") != category:
            continue
        yield article, inner, anchor


def _first_cover_src(article) -> str | None:
    """Pick the first cover image url for a card.

    Tapas wraps the cover in <picture>; the <img> with class 'size-full object-cover' is the
    plain raster fallback (PNG/JPG). srcset entries on <source> are typically WebP.
    """
    img = article.select_one("img.size-full.object-cover")
    if img and img.get("src"):
        return img["src"]
    # Fallback: any image inside the anchor
    img = article.select_one('a[href^="/series/"] img')
    return img.get("src") if img else None


def parse_new_releases(
    html: str,
    *,
    category: str,
    fallback_published_at: datetime,
) -> list[NewRelease]:
    """Parse the Tapas "New" listing page.

    Tapas listing cards do not surface author, genres, or a publish timestamp on the card —
    those are detail-page only. We therefore use `fallback_published_at` (typically the crawl
    time) as a placeholder so the schema's required field is satisfied. Author/genres are left
    null/empty.
    """
    soup = BeautifulSoup(html, "lxml")
    items: list[NewRelease] = []
    for article, inner, anchor in _iter_series_articles(soup, category=category):
        title = inner.get("title")
        if not title:
            continue
        cover = _first_cover_src(article)
        if not cover:
            continue
        items.append(
            NewRelease(
                title_ko=None,
                title_en=title,
                author=None,
                genres=[],
                url=urljoin(_BASE_URL, anchor["href"]),
                thumbnail_url=cover,
                published_at=fallback_published_at,
            )
        )
    return items


def parse_top_rankings(
    html: str,
    *,
    category: str,
    prev_rankings: list[dict] | None,
) -> list[TopRankingItem]:
    """Parse the Tapas "Popular" ranking page.

    Rank is derived from the article's index in the filtered list (1-based). Tapas shows view
    counts (e.g., "709.6K") in the card UI as a span with class 'inline-flex items-center h-16
    px-4 ... text-s-white' but they're soft-rounded strings, so we don't parse them as a numeric
    view_count (would lose precision). Rating is not present on the card, so it stays None.

    `prev_rankings` is a list of dicts with at least {rank, url}; used to compute prev_rank for
    the rank-change indicator.
    """
    soup = BeautifulSoup(html, "lxml")
    prev_url_to_rank = {row["url"]: row["rank"] for row in (prev_rankings or [])}

    items: list[TopRankingItem] = []
    rank = 0
    for article, inner, anchor in _iter_series_articles(soup, category=category):
        title = inner.get("title")
        if not title:
            continue
        cover = _first_cover_src(article)
        if not cover:
            continue
        rank += 1
        url = urljoin(_BASE_URL, anchor["href"])
        items.append(
            TopRankingItem(
                rank=rank,
                prev_rank=prev_url_to_rank.get(url),
                title_ko=None,
                title_en=title,
                author=None,
                genres=[],
                url=url,
                thumbnail_url=cover,
                view_count=None,
                rating=None,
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


# Tapas events page only shows date ranges in MM/DD–MM/DD format (e.g., "05/02–05/04");
# we anchor them to the current UTC year.
_PROMO_DATE_RE = re.compile(r"(\d{2})/(\d{2})\s*[~\-–]\s*(\d{2})/(\d{2})")


def _parse_event_period(text: str, *, ref_year: int) -> tuple[datetime | None, datetime | None]:
    m = _PROMO_DATE_RE.search(text)
    if not m:
        return None, None
    sm, sd, em, ed = (int(x) for x in m.groups())
    try:
        start = datetime(ref_year, sm, sd, tzinfo=UTC)
        end = datetime(ref_year, em, ed, tzinfo=UTC)
    except ValueError:
        return None, None
    # If the end month wraps around the year boundary (e.g., Dec→Jan), bump end year
    if end < start:
        end = end.replace(year=ref_year + 1)
    return start, end


def parse_promotions(
    html: str,
    *,
    events_page_url: str = f"{_BASE_URL}/events",
    ref_year: int | None = None,
) -> list[PromotionItem]:
    """Parse the Tapas /events page.

    Tapas events render as visual-only cards (banner image + small date-range text). They are NOT
    real anchor tags — clicks are wired up via JS, so there is no per-event URL we can extract
    without scraping a private API. We therefore use the events listing URL as the canonical link
    for every event and the date range as the title (Tapas does not surface event names in HTML).

    Cards are identified by `[data-testid="cardview-container"]` with a child
    `img[data-testid="cardview-image"]` (the banner) and a
    `[data-testid="cardview-bottom-description"]` element holding the date range.
    """
    soup = BeautifulSoup(html, "lxml")
    if ref_year is None:
        ref_year = datetime.now(UTC).year

    items: list[PromotionItem] = []
    for card in soup.select('[data-testid="cardview-container"]'):
        banner = card.select_one('img[data-testid="cardview-image"]')
        desc_el = card.select_one('[data-testid="cardview-bottom-description"]')
        if not banner or not banner.get("src"):
            continue
        period_text = desc_el.get_text(strip=True) if desc_el else ""
        period_start, period_end = _parse_event_period(period_text, ref_year=ref_year)
        title = period_text or "Tapas Event"
        items.append(
            PromotionItem(
                title=title,
                description=None,
                period_start=period_start,
                period_end=period_end,
                url=events_page_url,
                banner_url=banner["src"],
                scope=PromotionScope.ALL,
                promo_type=classify_promo_type(title, ""),
                included_works_count=0,
            )
        )
    return items


class TapasCrawler(BasePlatformCrawler):
    platform = "tapas"

    # Tapas's `/comics?browse=NEW` and `/comics?browse=POPULAR` query strings are ignored by the
    # current Next.js app — both redirect to the Daily ongoing tab. The actual NEW and POPULAR
    # listings live under `/menu/1/subtab/4` and `/menu/1/subtab/3`, with `?category=COMIC|NOVEL`
    # selecting content type. (Verified live 2026-05-02.)
    URLS = {
        ContentType.WEBCOMIC: {
            "new_releases": f"{_BASE_URL}/menu/1/subtab/4?category=COMIC",
            "top_rankings": f"{_BASE_URL}/menu/1/subtab/3?category=COMIC",
            "promotions": f"{_BASE_URL}/events",
        },
        ContentType.WEBNOVEL: {
            "new_releases": f"{_BASE_URL}/menu/1/subtab/4?category=NOVEL",
            "top_rankings": f"{_BASE_URL}/menu/1/subtab/3?category=NOVEL",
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

    async def _fetch_html(self, url: str, *, require_series_anchor: bool = True) -> str:
        """Fetch a Tapas page through Playwright.

        Tapas is a Next.js SPA: the initial HTML payload only contains the navigation shell;
        series cards are rendered client-side after hydration. We therefore wait for the first
        `a[href^="/series/"]` to appear (or skip the wait for the events page, which has no
        series anchors). After hydration we scroll the viewport a few times to coax lazy-loaded
        cards out of the IntersectionObserver.
        """
        page = await self.context.new_page()
        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=30_000)
            if require_series_anchor:
                try:
                    await page.wait_for_selector('a[href^="/series/"]', timeout=20_000)
                except Exception:  # noqa: BLE001 — failure handled by parser returning []
                    pass
            else:
                # Events page has no series anchors; just give the SPA a moment to hydrate.
                await page.wait_for_timeout(2000)
            # Scroll to trigger lazy image/list rendering.
            for _ in range(4):
                await page.evaluate("window.scrollBy(0, document.body.scrollHeight)")
                await page.wait_for_timeout(800)
            return await page.content()
        finally:
            await page.close()

    async def fetch_new_releases(self):
        html = await self._fetch_html(self.URLS[self.content_type]["new_releases"])
        return parse_new_releases(
            html,
            category=_CONTENT_TYPE_TO_CATEGORY[self.content_type],
            fallback_published_at=datetime.now(UTC),
        )

    async def fetch_top_rankings(self):
        html = await self._fetch_html(self.URLS[self.content_type]["top_rankings"])
        prev_rankings = self._load_prev_rankings()
        return parse_top_rankings(
            html,
            category=_CONTENT_TYPE_TO_CATEGORY[self.content_type],
            prev_rankings=prev_rankings,
        )

    async def fetch_promotions(self):
        html = await self._fetch_html(
            self.URLS[self.content_type]["promotions"],
            require_series_anchor=False,
        )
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
