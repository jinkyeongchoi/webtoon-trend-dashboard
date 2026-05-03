"""Pydantic schemas for crawler outputs."""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, model_validator


class ContentType(str, Enum):
    WEBCOMIC = "webcomic"
    WEBNOVEL = "webnovel"


class PromotionType(str, Enum):
    DISCOUNT = "discount"
    FREE = "free"
    CASHBACK = "cashback"
    CURATED = "curated"
    SUBSCRIPTION = "subscription"
    OTHER = "other"


class PromotionScope(str, Enum):
    COMIC = "comic"
    NOVEL = "novel"
    ALL = "all"


_STRICT = ConfigDict(extra="forbid")


class _TitleMixin(BaseModel):
    model_config = _STRICT

    title_ko: str | None
    title_en: str | None

    @model_validator(mode="after")
    def _at_least_one_title(self) -> _TitleMixin:
        if not self.title_ko and not self.title_en:
            raise ValueError("at least one of title_ko or title_en must be provided")
        return self


class NewRelease(_TitleMixin):
    author: str | None
    genres: list[str] = Field(default_factory=list)
    url: HttpUrl
    thumbnail_url: HttpUrl
    published_at: datetime


class TopRankingItem(_TitleMixin):
    rank: int = Field(ge=1)
    prev_rank: int | None = None
    author: str | None
    genres: list[str] = Field(default_factory=list)
    url: HttpUrl
    thumbnail_url: HttpUrl
    view_count: int | None = None
    rating: float | None = None

    @property
    def rank_change(self) -> int | None:
        """Positive = went up, negative = went down, None = new or unchanged-without-prev."""
        if self.prev_rank is None:
            return None
        return self.prev_rank - self.rank

    @property
    def is_new(self) -> bool:
        return self.prev_rank is None


class PromotionItem(BaseModel):
    model_config = _STRICT

    title: str
    description: str | None = None
    period_start: datetime | None = None
    period_end: datetime | None = None
    url: HttpUrl
    banner_url: HttpUrl | None = None
    scope: PromotionScope = PromotionScope.ALL
    promo_type: PromotionType = PromotionType.OTHER
    included_works_count: int = 0
    included_works_sample: list[str] = Field(default_factory=list)


class MetaInfo(BaseModel):
    model_config = _STRICT

    week: str  # ISO week, e.g., "2026-W18"
    platform: str  # e.g., "tapas"
    content_type: ContentType
    crawled_at: datetime
    success: bool = True
    errors: list[str] = Field(default_factory=list)
    # TODO(future): replace dict[str, int] with typed ItemCounts model and
    # validate that counts match the corresponding list lengths in CrawlResult.
    item_counts: dict[str, int]


class CrawlResult(BaseModel):
    model_config = _STRICT

    meta: MetaInfo
    new_releases: list[NewRelease]
    top_rankings: list[TopRankingItem]
    promotions: list[PromotionItem]
