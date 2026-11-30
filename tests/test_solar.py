from datetime import date

import pytest

from asciiviary.solar import parse_location, sun_times

LONDON = (51.48, 0.0)
SYDNEY = (-33.87, 151.21)


def test_london_midsummer() -> None:
    rise, set_ = sun_times(date(2026, 6, 21), *LONDON, utc_offset=1.0)  # BST
    assert rise == pytest.approx(4 + 43 / 60, abs=0.15)
    assert set_ == pytest.approx(21 + 21 / 60, abs=0.15)


def test_sydney_midwinter() -> None:
    rise, set_ = sun_times(date(2026, 6, 21), *SYDNEY, utc_offset=10.0)  # AEST
    assert rise == pytest.approx(7 + 0 / 60, abs=0.15)
    assert set_ == pytest.approx(16 + 54 / 60, abs=0.15)


def test_polar_night_and_midnight_sun() -> None:
    assert sun_times(date(2026, 12, 21), 78.2, 15.6, utc_offset=1.0) == (12.0, 12.0)  # no sunrise
    assert sun_times(date(2026, 6, 21), 78.2, 15.6, utc_offset=2.0) == (0.0, 24.0)  # no sunset


@pytest.mark.parametrize(
    ("text", "expected"),
    [("51.48,0", (51.48, 0.0)), (" -33.87 , 151.21 ", (-33.87, 151.21)), ("0,-180", (0.0, -180.0))],
)
def test_parse_location(text: str, expected: tuple[float, float]) -> None:
    assert parse_location(text) == expected


@pytest.mark.parametrize("text", ["", "51.48", "91,0", "0,181", "a,b", "1,2,3", "nan,0", "inf,0"])
def test_parse_location_rejects_nonsense(text: str) -> None:
    with pytest.raises(ValueError):
        parse_location(text)


def test_a_sunset_after_midnight_stays_after_sunrise() -> None:
    # Reykjavik at midsummer: the sun sets just after midnight.
    rise, set_ = sun_times(date(2026, 6, 21), 64.15, -21.94, utc_offset=0.0)
    assert 2.5 < rise < 3.5
    assert set_ > 24  # unwrapped, so it's still later than sunrise
    assert set_ - rise == pytest.approx(21.2, abs=0.3)
