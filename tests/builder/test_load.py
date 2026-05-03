import json
from pathlib import Path

import pytest

from builder.load import PLATFORMS, load_week


@pytest.fixture
def fake_data_root(tmp_path: Path) -> Path:
    """Build a minimal data tree mirroring Plan 1's output."""
    week = "2026-W18"
    base = tmp_path / week
    for platform in ("tapas",):
        for ctype in ("webcomic", "webnovel"):
            d = base / platform / ctype
            d.mkdir(parents=True)
            (d / "meta.json").write_text(
                json.dumps(
                    {
                        "week": week,
                        "platform": platform,
                        "content_type": ctype,
                        "crawled_at": "2026-05-03T00:00:00Z",
                        "success": True,
                        "errors": [],
                        "item_counts": {"new_releases": 1, "top_rankings": 1, "promotions": 0},
                    }
                )
            )
            (d / "new_releases.json").write_text(
                json.dumps(
                    {
                        "week": week,
                        "platform": platform,
                        "content_type": ctype,
                        "items": [
                            {
                                "title_ko": None,
                                "title_en": "Sample",
                                "author": None,
                                "genres": [],
                                "url": "https://example.com/x",
                                "thumbnail_url": "https://example.com/thumb.jpg",
                                "published_at": "2026-05-03T00:00:00Z",
                            }
                        ],
                    }
                )
            )
            (d / "top_rankings.json").write_text(
                json.dumps(
                    {
                        "week": week,
                        "platform": platform,
                        "content_type": ctype,
                        "items": [
                            {
                                "rank": 1,
                                "prev_rank": None,
                                "title_ko": None,
                                "title_en": "Top1",
                                "author": None,
                                "genres": [],
                                "url": "https://example.com/t1",
                                "thumbnail_url": "https://example.com/thumb.jpg",
                                "view_count": None,
                                "rating": None,
                            }
                        ],
                    }
                )
            )
            (d / "promotions.json").write_text(
                json.dumps(
                    {
                        "week": week,
                        "platform": platform,
                        "content_type": ctype,
                        "items": [],
                    }
                )
            )
    return tmp_path


def test_load_week_returns_dict_keyed_by_platform(fake_data_root: Path):
    week_data = load_week(fake_data_root, "2026-W18")
    assert "tapas" in week_data["platforms"]
    assert week_data["week"] == "2026-W18"


def test_load_week_includes_both_content_types(fake_data_root: Path):
    week_data = load_week(fake_data_root, "2026-W18")
    tapas = week_data["platforms"]["tapas"]
    assert "webcomic" in tapas
    assert "webnovel" in tapas


def test_load_week_each_section_present(fake_data_root: Path):
    week_data = load_week(fake_data_root, "2026-W18")
    wc = week_data["platforms"]["tapas"]["webcomic"]
    assert "new_releases" in wc
    assert "top_rankings" in wc
    assert "promotions" in wc
    assert "meta" in wc


def test_load_week_marks_missing_platform_unavailable(tmp_path: Path):
    """Platforms with no data folder should appear with available=False."""
    # Empty data root — no platforms at all
    week_data = load_week(tmp_path, "2026-W18")
    # All known platforms present in the result, with available flag
    for p in PLATFORMS:
        assert p in week_data["platforms"]
        assert week_data["platforms"][p]["available"] is False
