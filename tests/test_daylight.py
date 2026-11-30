from datetime import UTC, datetime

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


def test_with_a_location_the_day_follows_real_sunrise_and_sunset() -> None:
    from datetime import timedelta, timezone

    bst = timezone(timedelta(hours=1))
    london = (51.48, 0.0)
    at = {"t": datetime(2026, 6, 21, 21, 0, tzinfo=bst)}
    clock = Clock(mode="clock", location=london, now=lambda: at["t"])
    clock.update(0.0)
    assert clock.phase == "dusk"  # still light at 9pm in midsummer
    at["t"] = datetime(2026, 6, 21, 4, 30, tzinfo=bst)
    clock.update(0.0)
    assert clock.phase == "dawn"
    at["t"] = datetime(2026, 12, 21, 16, 30, tzinfo=UTC)
    clock.update(0.0)
    assert clock.phase == "dusk"  # and dark early in midwinter
    assert clock.sunrise < clock.sunset


def test_without_a_location_sunrise_and_sunset_are_the_usual_hours() -> None:
    clock = Clock(mode="fixed", hour=12.0)
    assert (clock.sunrise, clock.sunset) == (6.0, 19.0)


def test_skip_follows_the_real_day_too() -> None:
    from datetime import timedelta, timezone

    clock = Clock(
        mode="clock",
        location=(51.48, 0.0),
        now=lambda: datetime(2026, 6, 21, 12, 0, tzinfo=timezone(timedelta(hours=1))),
    )
    clock.update(0.0)
    clock.skip()
    assert clock.mode == "cycle" and clock.phase == "dusk"
    assert clock.hour == pytest.approx(clock.sunset - 0.75, abs=0.01)


def test_time_can_run_at_any_multiple_of_real_time() -> None:
    clock = Clock(mode="cycle", hour=12.0)
    clock.set_rate(3.0)
    clock.update(60.0)  # a real minute
    assert clock.hour == pytest.approx(12.05)  # three minutes later
    assert clock.rate == pytest.approx(3.0)


def test_the_default_cycle_is_a_ten_minute_day() -> None:
    assert Clock.from_option("cycle").rate == pytest.approx(144.0)


def test_speeding_up_real_time_carries_on_from_now() -> None:
    clock = Clock(mode="clock", now=lambda: datetime(2026, 1, 1, 15, 30))
    clock.update(0.0)
    clock.set_rate(3.0)
    assert clock.mode == "cycle" and clock.hour == pytest.approx(15.5)
    clock.update(600.0)  # ten real minutes, thirty clock minutes
    assert clock.hour == pytest.approx(16.0)


def test_the_moon_follows_the_date_and_the_cycle_moves_it_on_a_day_a_day() -> None:
    from datetime import timedelta, timezone

    nz = timezone(timedelta(hours=13))
    clock = Clock(
        mode="cycle", hour=23.0, day_length=240.0, now=lambda: datetime(2025, 11, 5, 23, 0, tzinfo=nz)
    )
    first = clock.moon()
    assert first.phase == "full"
    for _ in range(7 * 240):  # a week of ten-second-hours... seven whole days
        clock.update(1.0)
    later = clock.moon()
    assert later.age == pytest.approx((first.age + 7) % 29.530588853, abs=0.05)
    assert later.phase == "last quarter"


def test_real_time_shows_tonights_moon() -> None:
    from datetime import UTC

    clock = Clock(mode="clock", now=lambda: datetime(2026, 5, 31, 9, 0, tzinfo=UTC))
    clock.update(0.0)
    assert clock.moon().blue


def test_iceland_at_midsummer_has_a_day() -> None:
    from datetime import UTC

    def phase(hour: int, minute: int = 0) -> str:
        clock = Clock(
            mode="clock", location=(64.15, -21.94), now=lambda: datetime(2026, 6, 21, hour, minute, tzinfo=UTC)
        )
        clock.update(0.0)
        return clock.phase

    assert phase(12) == "day"
    assert phase(23, 45) == "dusk"
    assert phase(1, 30) == "night"


def test_a_location_far_from_your_own_timezone_still_has_days_and_nights() -> None:
    from datetime import timedelta, timezone

    nz = timezone(timedelta(hours=12))
    london = (51.48, 0.0)
    # Midnight in NZ is midday in London.
    midday = Clock(mode="clock", location=london, now=lambda: datetime(2026, 6, 21, 0, 0, tzinfo=nz))
    midday.update(0.0)
    assert midday.phase == "day"
    midnight = Clock(mode="clock", location=london, now=lambda: datetime(2026, 6, 21, 12, 0, tzinfo=nz))
    midnight.update(0.0)
    assert midnight.phase == "night"


def test_t_reaches_dawn_even_when_dawn_starts_before_midnight() -> None:
    from asciiviary.daylight import starts_for

    clock = Clock(mode="cycle", hour=22.5)
    clock.sun = (0.5, 21.5)
    clock.starts = starts_for(0.5, 21.5)
    seen = []
    for _ in range(4):
        clock.skip()
        seen.append(clock.phase)
    assert seen == ["dawn", "day", "dusk", "night"]


def test_midnight_sun_and_polar_night() -> None:
    from datetime import UTC

    svalbard = (78.2, 15.6)
    summer = Clock(mode="clock", location=svalbard, now=lambda: datetime(2026, 6, 21, 23, 0, tzinfo=UTC))
    summer.update(0.0)
    assert summer.phase == "day"
    winter = Clock(mode="clock", location=svalbard, now=lambda: datetime(2026, 12, 21, 12, 0, tzinfo=UTC))
    winter.update(0.0)
    assert winter.phase == "night"
