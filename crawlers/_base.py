"""Base interface every platform crawler must implement."""

from __future__ import annotations

import json
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from pathlib import Path

from playwright.async_api import BrowserContext

from crawlers._types import (
    ContentType,
    CrawlResult,
    MetaInfo,
    NewRelease,
    PromotionItem,
    TopRankingItem,
)
from crawlers._utils import iso_week_label


class BasePlatformCrawler(ABC):
    """Each platform implements this. fetch+parse for each section, then save JSON."""

    platform: str  # subclasses set, e.g., "tapas"

    def __init__(self, context: BrowserContext, content_type: ContentType) -> None:
        self.context = context
        self.content_type = content_type

    @abstractmethod
    async def fetch_new_releases(self) -> list[NewRelease]: ...

    @abstractmethod
    async def fetch_top_rankings(self) -> list[TopRankingItem]: ...

    @abstractmethod
    async def fetch_promotions(self) -> list[PromotionItem]: ...

    async def crawl(self) -> CrawlResult:
        crawled_at = datetime.now(timezone.utc)
        errors: list[str] = []
        new_releases: list[NewRelease] = []
        top_rankings: list[TopRankingItem] = []
        promotions: list[PromotionItem] = []

        for label, runner, target in (
            ("new_releases", self.fetch_new_releases, lambda v: new_releases.extend(v)),
            ("top_rankings", self.fetch_top_rankings, lambda v: top_rankings.extend(v)),
            ("promotions", self.fetch_promotions, lambda v: promotions.extend(v)),
        ):
            try:
                target(await runner())
            except Exception as e:  # noqa: BLE001
                errors.append(f"{label}: {type(e).__name__}: {e}")

        meta = MetaInfo(
            week=iso_week_label(crawled_at.date()),
            platform=self.platform,
            content_type=self.content_type,
            crawled_at=crawled_at,
            success=not errors,
            errors=errors,
            item_counts={
                "new_releases": len(new_releases),
                "top_rankings": len(top_rankings),
                "promotions": len(promotions),
            },
        )
        return CrawlResult(
            meta=meta,
            new_releases=new_releases,
            top_rankings=top_rankings,
            promotions=promotions,
        )

    def write_json(self, result: CrawlResult, root: Path) -> Path:
        """Save result to data/{week}/{platform}/{content_type}/*.json. Returns the dir."""
        out_dir = root / result.meta.week / result.meta.platform / result.meta.content_type.value
        out_dir.mkdir(parents=True, exist_ok=True)
        for name, payload in (
            ("meta.json", result.meta.model_dump(mode="json")),
            (
                "new_releases.json",
                {
                    "week": result.meta.week,
                    "platform": result.meta.platform,
                    "content_type": result.meta.content_type.value,
                    "items": [m.model_dump(mode="json") for m in result.new_releases],
                },
            ),
            (
                "top_rankings.json",
                {
                    "week": result.meta.week,
                    "platform": result.meta.platform,
                    "content_type": result.meta.content_type.value,
                    "items": [m.model_dump(mode="json") for m in result.top_rankings],
                },
            ),
            (
                "promotions.json",
                {
                    "week": result.meta.week,
                    "platform": result.meta.platform,
                    "content_type": result.meta.content_type.value,
                    "items": [m.model_dump(mode="json") for m in result.promotions],
                },
            ),
        ):
            (out_dir / name).write_text(
                json.dumps(payload, ensure_ascii=False, indent=2, default=str),
                encoding="utf-8",
            )
        return out_dir
