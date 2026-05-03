from builder.render import render_dashboard


def _minimal_week_data(week="2026-W18"):
    return {
        "week": week,
        "platforms": {
            "ridi": {"available": False},
            "tapas": {
                "available": True,
                "webcomic": {
                    "meta": {
                        "item_counts": {"new_releases": 1, "top_rankings": 1, "promotions": 0}
                    },
                    "new_releases": [
                        {
                            "title_ko": None,
                            "title_en": "Sample Comic",
                            "author": None,
                            "genres": [],
                            "url": "https://tapas.io/series/1",
                            "thumbnail_url": "https://example.com/t.jpg",
                            "published_at": "2026-05-03T00:00:00Z",
                        }
                    ],
                    "top_rankings": [
                        {
                            "rank": 1,
                            "prev_rank": None,
                            "title_ko": None,
                            "title_en": "Top Comic",
                            "author": None,
                            "genres": [],
                            "url": "https://tapas.io/series/2",
                            "thumbnail_url": "https://example.com/t.jpg",
                            "view_count": None,
                            "rating": None,
                        }
                    ],
                    "promotions": [],
                },
                "webnovel": {
                    "meta": {
                        "item_counts": {"new_releases": 0, "top_rankings": 0, "promotions": 0}
                    },
                    "new_releases": [],
                    "top_rankings": [],
                    "promotions": [],
                },
            },
            "tappytoon": {"available": False},
            "lezhin_us": {"available": False},
            "naver_series": {"available": False},
        },
    }


def test_render_returns_html_with_doctype():
    html = render_dashboard(_minimal_week_data())
    assert html.startswith("<!DOCTYPE html>")


def test_render_includes_week_label():
    html = render_dashboard(_minimal_week_data("2026-W18"))
    assert "2026-W18" in html


def test_render_shows_unavailable_for_missing_platforms():
    html = render_dashboard(_minimal_week_data())
    assert "준비 중" in html


def test_render_includes_real_titles():
    html = render_dashboard(_minimal_week_data())
    assert "Sample Comic" in html
    assert "Top Comic" in html


def test_render_shows_dash_for_empty_genres():
    html = render_dashboard(_minimal_week_data())
    assert "장르 —" in html


def test_render_shows_no_promotions_message_when_empty():
    html = render_dashboard(_minimal_week_data())
    assert "프로모션 정보 없음" in html
