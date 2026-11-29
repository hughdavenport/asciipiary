from datetime import datetime

import pytest

from asciiviary.daylight import Clock, phase_of


@pytest.mark.parametrize(
    ("hour", "phase"),
    [
        (3.0, "night"),
        (5.5, "dawn"),
        (6.9, "dawn"),
        (7.0, "day"),
        (12.0, "day"),
        (18.5, "dusk"),
        (21.0, "night"),
    ],
)
def test_phase_of_hour(hour: float, phase: str) -> None:
    assert phase_of(hour) == phase


def test_cycle_mode_runs_a_whole_day_in_day_length_seconds() -> None:
    clock = Clock(mode="cycle", hour=23.0, day_length=240.0)
    clock.update(10.0)  # 10s of a 240s day is one hour
    assert clock.hour == pytest.approx(0.0)
    clock.update(60.0)
    assert clock.hour == pytest.approx(6.0)


def test_fixed_mode_stands_still() -> None:
    clock = Clock.from_option("night")
    assert clock.phase == "night"
    clock.update(10_000.0)
    assert clock.phase == "night"


def test_clock_mode_follows_real_time() -> None:
    clock = Clock(mode="clock", now=lambda: datetime(2026, 11, 30, 19, 30))
    clock.update(0.1)
    assert clock.hour == pytest.approx(19.5)
    assert clock.phase == "dusk"


def test_from_option() -> None:
    assert Clock.from_option("cycle", day_length=60.0).mode == "cycle"
    assert Clock.from_option("cycle", day_length=60.0).day_length == 60.0
    assert Clock.from_option("clock").mode == "clock"
    for phase in ("dawn", "day", "dusk", "night"):
        clock = Clock.from_option(phase)
        assert (clock.mode, clock.phase) == ("fixed", phase)
    with pytest.raises(ValueError):
        Clock.from_option("teatime")


def test_skip_jumps_to_the_start_of_the_next_part_of_the_day() -> None:
    clock = Clock(mode="cycle", hour=12.0)
    seen = []
    for _ in range(5):
        clock.skip()
        seen.append(clock.phase)
    assert seen == ["dusk", "night", "dawn", "day", "dusk"]


def test_skip_works_when_fixed_and_leaves_real_time_for_the_cycle() -> None:
    fixed = Clock.from_option("day")
    fixed.skip()
    assert (fixed.mode, fixed.phase) == ("fixed", "dusk")
    real = Clock(mode="clock", now=lambda: datetime(2026, 1, 1, 12, 0))
    real.update(0.1)
    real.skip()
    assert (real.mode, real.phase) == ("cycle", "dusk")


def test_label_shows_the_time_and_phase() -> None:
    assert Clock(mode="fixed", hour=6.25).label() == "06:15 dawn"
