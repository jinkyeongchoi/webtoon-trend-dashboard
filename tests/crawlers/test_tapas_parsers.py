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
