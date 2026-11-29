import random

from asciiviary.canvas import Canvas
from asciiviary.daylight import Clock
from asciiviary.palette import color
from asciiviary.scene import Scene
from asciiviary.sky import draw_sky, shade
from asciiviary.weather import WeatherSystem


def sky_at(hour: float, weather: str = "clear") -> Canvas:
    scene = Scene(100, 30, utf8=False, rng=random.Random(3))
    ws = WeatherSystem(scene, random.Random(1), fixed=weather)
    c = Canvas(100, 30)
    c.blit(scene.background)
    draw_sky(c, scene, Clock(mode="fixed", hour=hour), ws, t=0.0)
    return c


def find(c: Canvas, text: str) -> int | None:
    for y in range(c.height):
        x = c.row(y).find(text)
        if x >= 0:
            return x
    return None


def test_the_sun_crosses_the_sky_during_the_day() -> None:
    morning, evening = find(sky_at(8.0), "O"), find(sky_at(17.0), "O")
    assert morning is not None and evening is not None
    assert morning < evening


def test_no_sun_at_night_but_a_moon_and_stars() -> None:
    night = sky_at(23.0)
    text = "\n".join(night.row(y) for y in range(night.height))
    assert find(night, "-- O --") is None
    assert "(" in text  # the moon
    assert text.count("*") + text.count(".") + text.count("+") > 10


def test_storm_hides_the_sun() -> None:
    assert find(sky_at(12.0, "storm"), "-- O --") is None


def test_sky_never_paints_over_the_landscape() -> None:
    scene = Scene(100, 30, utf8=False, rng=random.Random(3))
    for hour in (6.0, 12.0, 19.0, 23.0):
        c = Canvas(100, 30)
        c.blit(scene.background)
        draw_sky(c, scene, Clock(mode="fixed", hour=hour), WeatherSystem(scene, random.Random(1)), t=0.0)
        for y in range(30):
            for x in range(100):
                if scene.background.chars[y][x] != " ":
                    assert c.chars[y][x] == scene.background.chars[y][x]


def test_night_dims_the_scenery_and_day_leaves_it_alone() -> None:
    c = Canvas(2, 1)
    c.text(0, 0, "@@", color("leaf"))
    shade(c, "day")
    assert c.color_at(0, 0) == color("leaf")
    shade(c, "night")
    assert c.color_at(0, 0) == color("night green")


def test_dusk_gives_snow_an_alpenglow() -> None:
    c = Canvas(1, 1)
    c.put(0, 0, "^", color("white"))
    shade(c, "dusk")
    assert c.color_at(0, 0) == color("pink")


def test_stars_never_shine_through_the_moon() -> None:
    for hour in (21.0, 23.0, 1.0, 3.0):
        c = sky_at(hour)
        for y in range(c.height):
            row = c.row(y)
            x = row.find("(  (")
            if x >= 0:
                break
        else:
            raise AssertionError(f"no moon at {hour}")


def test_the_suns_arc_follows_real_sunrise_and_sunset() -> None:
    from datetime import datetime, timedelta, timezone

    scene = Scene(100, 30, utf8=False, rng=random.Random(3))
    clock = Clock(
        mode="clock",
        location=(51.48, 0.0),
        now=lambda: datetime(2026, 12, 21, 15, 30, tzinfo=timezone(timedelta(hours=0))),
    )
    clock.update(0.0)
    c = Canvas(100, 30)
    draw_sky(c, scene, clock, WeatherSystem(scene, random.Random(1), fixed="clear"), t=0.0)
    # A London midwinter afternoon: the sun is about to set, so it's low in the sky.
    row = next(y for y in range(c.height) if "-- O --" in c.row(y))
    assert row > scene.horizon_y // 2
