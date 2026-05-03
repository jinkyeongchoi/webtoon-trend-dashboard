"""Tests for Tapas parsers using real-HTML fixtures."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

from crawlers._types import PromotionScope, PromotionType
from crawlers.tapas import (
    classify_promo_type,
    parse_new_releases,
    parse_promotions,
    parse_top_rankings,
)

FIXTURE_DIR = Path(__file__).parent / "fixtures" / "tapas"
_FIXED_DT = datetime(2026, 5, 2, 12, 0, 0, tzinfo=UTC)


def _fixture(name: str) -> str:
    return (FIXTURE_DIR / name).read_text(encoding="utf-8")


# --- new_releases ----------------------------------------------------------


def test_parse_new_releases_filters_by_comic_category():
    items = parse_new_releases(
        _fixture("new_releases.html"),
        category="COMIC",
        fallback_published_at=_FIXED_DT,
    )
    assert len(items) == 2
    assert items[0].title_en == "The Fake Saintess bears Tainted Robes"
    assert items[1].title_en == "Teach Me!"


def test_parse_new_releases_filters_by_novel_category():
    items = parse_new_releases(
        _fixture("new_releases.html"),
        category="NOVEL",
        fallback_published_at=_FIXED_DT,
    )
    assert len(items) == 1
    assert items[0].title_en == "Sugar Apple Fairy Tale"


def test_parse_new_releases_first_item_fields():
    items = parse_new_releases(
        _fixture("new_releases.html"),
        category="COMIC",
        fallback_published_at=_FIXED_DT,
    )
    first = items[0]
    assert first.title_ko is None
    assert first.author is None
    assert first.genres == []
    assert str(first.url) == "https://tapas.io/series/326783"
    assert str(first.thumbnail_url).startswith("https://story-a.tapas.io/")
    assert first.published_at == _FIXED_DT


# --- top_rankings ----------------------------------------------------------


def test_parse_top_rankings_assigns_ranks_in_order():
    items = parse_top_rankings(
        _fixture("top_rankings.html"),
        category="COMIC",
        prev_rankings=None,
    )
    assert [it.rank for it in items] == [1, 2, 3]
    assert items[0].title_en == "Hoping To Be Your First"
    assert items[1].title_en == "The Archduke's Magical Business Partner"


def test_parse_top_rankings_rating_unavailable_on_card():
    # Tapas listing cards do not surface ratings; should always be None.
    items = parse_top_rankings(
        _fixture("top_rankings.html"),
        category="COMIC",
        prev_rankings=None,
    )
    assert all(it.rating is None for it in items)


def test_parse_top_rankings_computes_prev_rank_from_url_match():
    prev = json.loads(_fixture("top_rankings_prev.json"))
    items = parse_top_rankings(
        _fixture("top_rankings.html"),
        category="COMIC",
        prev_rankings=prev["items"],
    )
    # series/325538 was prev=2, now rank=1 -> moved up 1
    assert items[0].prev_rank == 2
    assert items[0].rank_change == 1
    # series/294158 was prev=1, now rank=3 -> moved down 2
    assert items[2].prev_rank == 1
    assert items[2].rank_change == -2
    # series/294149 not in prev -> NEW
    assert items[1].is_new is True


# --- promotions ------------------------------------------------------------


def test_classify_promo_type_keywords():
    assert classify_promo_type("$5 Cashback Campaign", "") == PromotionType.CASHBACK
    assert classify_promo_type("Spring 50% Discount", "") == PromotionType.DISCOUNT
    assert classify_promo_type("First 3 chapters Free", "") == PromotionType.FREE
    assert classify_promo_type("BL Curated Featured", "") == PromotionType.CURATED
    assert classify_promo_type("Premium Membership", "") == PromotionType.SUBSCRIPTION
    assert classify_promo_type("Random text", "") == PromotionType.OTHER


def test_classify_promo_type_korean_keywords():
    assert classify_promo_type("이번 주 무료", "") == PromotionType.FREE
    assert classify_promo_type("신작 50% 할인", "") == PromotionType.DISCOUNT
    assert classify_promo_type("회귀물 특집", "") == PromotionType.CURATED


def test_parse_promotions_extracts_two_cards():
    items = parse_promotions(_fixture("promotions.html"), ref_year=2026)
    assert len(items) == 2


def test_parse_promotions_uses_events_page_as_url():
    items = parse_promotions(_fixture("promotions.html"), ref_year=2026)
    # Tapas event cards have no per-event URL, so all promotions point to the events list.
    assert all(str(it.url) == "https://tapas.io/events" for it in items)


def test_parse_promotions_extracts_period_from_date_range():
    items = parse_promotions(_fixture("promotions.html"), ref_year=2026)
    first = items[0]
    assert first.period_start == datetime(2026, 5, 2, tzinfo=UTC)
    assert first.period_end == datetime(2026, 5, 4, tzinfo=UTC)
    # title carries the raw date-range string since Tapas does not surface event names.
    assert first.title == "05/02–05/04"
    # default scope when not specified
    assert first.scope == PromotionScope.ALL
    # banner_url comes from the banner image
    assert str(first.banner_url).startswith("https://story-a.tapas.io/")
