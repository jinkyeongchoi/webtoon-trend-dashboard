from pathlib import Path

from crawlers.tapas import parse_new_releases

FIXTURE_DIR = Path(__file__).parent / "fixtures" / "tapas"


def _fixture(name: str) -> str:
    return (FIXTURE_DIR / name).read_text(encoding="utf-8")


def test_parse_new_releases_returns_two_items():
    items = parse_new_releases(_fixture("new_releases.html"))
    assert len(items) == 2


def test_parse_new_releases_first_item_fields():
    items = parse_new_releases(_fixture("new_releases.html"))
    first = items[0]
    assert first.title_en == "Bloom of Time"
    assert first.title_ko is None
    assert first.author == "Jane Doe"
    assert str(first.url) == "https://tapas.io/series/bloom-of-time"
    assert str(first.thumbnail_url) == "https://img.tapas.io/bloom.jpg"
    assert first.genres == ["Romance"]


def test_parse_new_releases_supports_multiple_genres():
    items = parse_new_releases(_fixture("new_releases.html"))
    second = items[1]
    assert second.genres == ["Drama", "Mystery"]


import json

from crawlers.tapas import parse_top_rankings


def test_parse_top_rankings_assigns_ranks_in_order():
    items = parse_top_rankings(_fixture("top_rankings.html"), prev_rankings=None)
    assert [it.rank for it in items] == [1, 2, 3]
    assert items[0].title_en == "Bloom of Time"


def test_parse_top_rankings_extracts_rating_when_present():
    items = parse_top_rankings(_fixture("top_rankings.html"), prev_rankings=None)
    assert items[0].rating == 4.7
    assert items[2].rating is None  # missing on Echo Lane fixture


def test_parse_top_rankings_computes_prev_rank_from_url_match():
    prev = json.loads(_fixture("top_rankings_prev.json"))
    items = parse_top_rankings(_fixture("top_rankings.html"), prev_rankings=prev["items"])
    # Bloom: prev=2 -> rank=1 -> change up 1
    assert items[0].prev_rank == 2
    assert items[0].rank_change == 1
    # Echo: prev=1 -> rank=3 -> change down 2
    assert items[2].prev_rank == 1
    assert items[2].rank_change == -2
    # Crimson: not in prev_rankings -> NEW
    assert items[1].is_new is True


from crawlers._types import PromotionScope, PromotionType
from crawlers.tapas import classify_promo_type, parse_promotions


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
    items = parse_promotions(_fixture("promotions.html"))
    assert len(items) == 2


def test_parse_promotions_first_is_cashback_all_scope():
    items = parse_promotions(_fixture("promotions.html"))
    cb = items[0]
    assert cb.title == "$5 Cashback Campaign"
    assert cb.promo_type == PromotionType.CASHBACK
    assert cb.scope == PromotionScope.ALL
    assert str(cb.url) == "https://tapas.io/event/may-cashback"


def test_parse_promotions_second_is_free_comics_scope():
    items = parse_promotions(_fixture("promotions.html"))
    f = items[1]
    assert f.promo_type == PromotionType.FREE
    assert f.scope == PromotionScope.COMIC
    assert f.included_works_count == 8
