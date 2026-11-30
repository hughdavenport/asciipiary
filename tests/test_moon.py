from datetime import UTC, datetime

import pytest

from asciiviary.moon import PHASES, Moon, moon_at


def at(year: int, month: int, day: int, hour: int) -> Moon:
    return moon_at(datetime(year, month, day, hour, tzinfo=UTC))


def test_known_phases() -> None:
    assert at(2025, 11, 12, 6).phase == "last quarter"
    assert at(2025, 11, 20, 7).phase == "new"
    assert at(2025, 11, 5, 14).phase == "full"
    assert at(2025, 11, 1, 12).phase == "waxing gibbous"
    assert at(2025, 11, 24, 12).phase == "waxing crescent"


def test_the_november_2025_full_moon_was_a_supermoon() -> None:
    moon = at(2025, 11, 5, 14)
    assert moon.super and not moon.blue
    assert moon.name == "supermoon"


def test_31_may_2026_is_a_blue_moon_and_1_may_isnt() -> None:
    assert at(2026, 5, 31, 9).blue
    assert at(2026, 5, 31, 9).name.endswith("blue moon")
    assert not at(2026, 5, 1, 18).blue


def test_a_new_moon_is_dark_and_a_full_one_bright() -> None:
    assert at(2025, 11, 20, 7).lit < 0.05
    assert at(2025, 11, 5, 14).lit > 0.95
    assert at(2025, 11, 12, 6).lit == pytest.approx(0.5, abs=0.1)


def test_waxing_and_waning() -> None:
    assert at(2025, 11, 24, 12).waxing
    assert not at(2025, 11, 12, 6).waxing


@pytest.mark.parametrize("phase", [*PHASES, "supermoon", "blue moon"])
def test_any_phase_can_be_shown_on_demand(phase: str) -> None:
    moon = Moon.showing(phase)
    if phase in PHASES:
        assert moon.phase == phase
    else:
        assert moon.name == phase
