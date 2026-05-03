from builder.helpers import dash_if_empty, format_genres, format_period, promo_type_color


def test_dash_if_empty_for_none():
    assert dash_if_empty(None) == "—"


def test_dash_if_empty_for_empty_string():
    assert dash_if_empty("") == "—"


def test_dash_if_empty_for_value():
    assert dash_if_empty("Romance") == "Romance"


def test_format_genres_empty_returns_dash():
    assert format_genres([]) == "—"


def test_format_genres_joins_list():
    assert format_genres(["Romance", "Fantasy"]) == "Romance · Fantasy"


def test_format_period_full():
    assert format_period("2026-05-02T00:00:00Z", "2026-05-04T00:00:00Z") == "5/2 ~ 5/4"


def test_format_period_returns_dash_when_missing():
    assert format_period(None, None) == "—"


def test_promo_type_color_known():
    assert promo_type_color("discount").startswith("#")


def test_promo_type_color_other_uses_neutral():
    c = promo_type_color("other")
    assert c.startswith("#")
