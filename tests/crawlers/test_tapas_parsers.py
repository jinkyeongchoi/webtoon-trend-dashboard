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
