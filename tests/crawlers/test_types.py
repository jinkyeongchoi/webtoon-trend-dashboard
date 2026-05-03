from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from crawlers._types import (
    ContentType,
    CrawlResult,
    MetaInfo,
    NewRelease,
    PromotionItem,
    PromotionType,
    TopRankingItem,
)

_VALID_URL = "https://example.com/series/x"
_VALID_THUMB = "https://example.com/thumb.jpg"


def test_new_release_minimal():
    item = NewRelease(
        title_ko=None,
        title_en="Bloom of Time",
        author=None,
        genres=["romance"],
        url="https://tapas.io/series/bloom",
        thumbnail_url=_VALID_THUMB,
        published_at=datetime(2026, 4, 29, tzinfo=timezone.utc),
    )
    assert item.title_en == "Bloom of Time"
    assert item.title_ko is None


def test_new_release_requires_at_least_one_title():
    with pytest.raises(ValidationError):
        NewRelease(
            title_ko=None,
            title_en=None,
            author=None,
            genres=[],
            url=_VALID_URL,
            thumbnail_url=_VALID_THUMB,
            published_at=datetime.now(timezone.utc),
        )


def test_top_ranking_item_with_prev_rank():
    item = TopRankingItem(
        rank=1,
        prev_rank=4,
        title_ko=None,
        title_en="Bloom",
        author=None,
        genres=[],
        url=_VALID_URL,
        thumbnail_url=_VALID_THUMB,
    )
    assert item.rank_change == 3  # prev_rank - rank


def test_top_ranking_item_new_entry():
    item = TopRankingItem(
        rank=3,
        prev_rank=None,
        title_ko=None,
        title_en="New Series",
        author=None,
        genres=[],
        url=_VALID_URL,
        thumbnail_url=_VALID_THUMB,
    )
    assert item.is_new is True


def test_promotion_type_enum():
    assert PromotionType.DISCOUNT.value == "discount"
    assert PromotionType.FREE.value == "free"


def test_content_type_enum():
    assert ContentType.WEBCOMIC.value == "webcomic"
    assert ContentType.WEBNOVEL.value == "webnovel"


def test_meta_info_default_success_true():
    meta = MetaInfo(
        week="2026-W18",
        platform="tapas",
        content_type=ContentType.WEBCOMIC,
        crawled_at=datetime.now(timezone.utc),
        item_counts={"new_releases": 5, "top_rankings": 10, "promotions": 2},
    )
    assert meta.success is True
    assert meta.errors == []


def test_crawl_result_aggregates_all_sections():
    now = datetime.now(timezone.utc)
    result = CrawlResult(
        meta=MetaInfo(
            week="2026-W18",
            platform="tapas",
            content_type=ContentType.WEBCOMIC,
            crawled_at=now,
            item_counts={"new_releases": 0, "top_rankings": 0, "promotions": 0},
        ),
        new_releases=[],
        top_rankings=[],
        promotions=[],
    )
    assert result.meta.success is True
