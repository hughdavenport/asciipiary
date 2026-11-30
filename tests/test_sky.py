import random

import pytest

from asciiviary.canvas import Canvas
from asciiviary.daylight import Clock
from asciiviary.moon import PHASES, Moon
from asciiviary.palette import color
from asciiviary.scene import RIDGE_GLYPHS, Scene
from asciiviary.sky import draw_sky, shade
from asciiviary.species import NIGHT
from asciiviary.weather import WeatherSystem


def sky_at(hour: float, weather: str = "clear") -> Canvas:
    scene = Scene(100, 30, utf8=False, rng=random.Random(3))
    ws = WeatherSystem(scene, random.Random(1), fixed=weather)
    c = Canvas(100, 30)
    c.blit(scene.background)
    draw_sky(c, scene, Clock(mode="fixed", hour=hour), ws, t=0.0, moon=Moon.showing("full"))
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
    assert moon_cells(night)  # the moon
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


def moon_cells(c: Canvas) -> list[tuple[int, int]]:
    """The moon's lit cells: in ASCII, blank cells on a moonlit background."""
    lit = {color("moon light"), color("moon blue")}
    return [(x, y) for y in range(c.height) for x in range(c.width) if c.bg_at(x, y) in lit]


def test_stars_never_shine_through_the_moon() -> None:
    for hour in (21.0, 23.0, 1.0, 3.0):
        c = sky_at(hour)
        cells = moon_cells(c)
        assert cells, hour
        xs, ys = [x for x, _ in cells], [y for _, y in cells]
        for y in range(min(ys) - 1, max(ys) + 2):
            for x in range(min(xs) - 1, max(xs) + 2):
                assert c.chars[y][x] not in ".*+", (hour, x, y)


def night_sky(moon: Moon, south: bool = True) -> Canvas:
    scene = Scene(100, 30, utf8=False, rng=random.Random(3))
    c = Canvas(100, 30)
    c.blit(scene.background)
    ws = WeatherSystem(scene, random.Random(1), fixed="clear")
    ws.clouds = []  # a cloudless sky, so nothing hides any of the moon
    draw_sky(c, scene, Clock(mode="fixed", hour=23.0), ws, t=0.0, moon=moon, south=south)
    return c


def test_a_full_moon_is_a_whole_disc_and_a_new_moon_isnt_there() -> None:
    assert len(moon_cells(night_sky(Moon.showing("full")))) == 17
    assert not moon_cells(night_sky(Moon.showing("new")))


def test_a_supermoon_looks_bigger() -> None:
    assert len(moon_cells(night_sky(Moon.showing("supermoon")))) > 17


def test_a_blue_moon_looks_blue() -> None:
    c = night_sky(Moon.showing("blue moon"))
    assert {c.bg_at(x, y) for x, y in moon_cells(c)} == {color("moon blue")}


def test_the_lit_side_depends_on_the_hemisphere() -> None:
    def lit_side(south: bool) -> float:
        full = moon_cells(night_sky(Moon.showing("full"), south))
        crescent = moon_cells(night_sky(Moon.showing("waxing crescent"), south))
        centre = sum(x for x, _ in full) / len(full)
        return sum(x for x, _ in crescent) / len(crescent) - centre

    assert lit_side(south=True) < 0  # waxing: lit on the left down under
    assert lit_side(south=False) > 0  # and on the right up north


def test_the_suns_arc_follows_real_sunrise_and_sunset() -> None:
    from datetime import datetime, timedelta, timezone

    scene = Scene(100, 30, utf8=False, rng=random.Random(3))
    clock = Clock(
        mode="clock",
        location=(51.48, 0.0),
        now=lambda: datetime(2026, 12, 21, 15, 0, tzinfo=timezone(timedelta(hours=0))),
    )
    clock.update(0.0)
    c = Canvas(100, 30)
    draw_sky(c, scene, clock, WeatherSystem(scene, random.Random(1), fixed="clear"), t=0.0)
    # A London midwinter afternoon (sunset 15:54): the sun is low in the sky.
    row = next(y for y in range(c.height) if "-- O --" in c.row(y))
    assert row > scene.horizon_y // 2


def sky_colours(hour: float, weather: str = "clear", habitat: str = "meadow") -> tuple[Canvas, Scene]:
    from asciiviary.habitats import by_name
    from asciiviary.sky import paint_sky

    scene = Scene(100, 30, utf8=False, rng=random.Random(3), habitat=by_name(habitat))
    ws = WeatherSystem(scene, random.Random(1), fixed=weather)
    c = Canvas(100, 30)
    c.blit(scene.background)
    paint_sky(c, scene, Clock(mode="fixed", hour=hour), ws)
    return c, scene


def test_the_skyline_marks_where_land_begins() -> None:
    scene = Scene(100, 30, utf8=False, rng=random.Random(3))
    assert len(scene.skyline) == 100
    for x, top in enumerate(scene.skyline):
        assert 0 < top <= scene.ground_y
        assert scene.background.chars[top][x] != " ", x  # the ridge (or something on it) is there


def test_the_sky_is_blue_by_day_and_dark_at_night() -> None:
    day, scene = sky_colours(12.0)
    night, _ = sky_colours(23.0)
    assert day.bg_at(50, 0) in (color("sky high"), color("sky day"))
    assert night.bg_at(50, 0) == color("sky night")
    # The land keeps the terminal's own background.
    assert day.bg_at(50, scene.ground_y) == 0 and night.bg_at(50, scene.ground_y) == 0


def test_dusk_glows_near_the_horizon() -> None:
    dusk, scene = sky_colours(19.0)
    low = scene.skyline[50] - 1
    assert dusk.bg_at(50, low) == color("sky glow")
    assert dusk.bg_at(50, 0) == color("sky dusk")


def test_overcast_skies_are_grey_and_lightning_lights_them_up() -> None:
    rain, _ = sky_colours(12.0, "rain")
    assert rain.bg_at(50, 0) == color("sky grey")
    from asciiviary.habitats import by_name
    from asciiviary.sky import paint_sky

    scene = Scene(100, 30, utf8=False, rng=random.Random(3), habitat=by_name("meadow"))
    ws = WeatherSystem(scene, random.Random(1), fixed="storm")
    ws.strike()
    c = Canvas(100, 30)
    paint_sky(c, scene, Clock(mode="fixed", hour=23.0), ws)
    assert c.bg_at(50, 0) == color("sky flash")


def test_no_sun_before_sunrise_or_after_sunset() -> None:
    # Without a location, sunrise is 6:00 and sunset 19:00.
    for hour in (5.0, 5.5, 5.95, 19.05, 19.5):
        assert find(sky_at(hour), "O") is None, hour


def test_the_sun_rises_from_behind_the_hills() -> None:
    def sun_row(hour: float) -> int | None:
        c = sky_at(hour)
        return next((y for y in range(c.height) if "-- O --" in c.row(y)), None)

    early, noon = sun_row(7.5), sun_row(12.5)
    assert early is not None and noon is not None
    assert early > noon  # lower in the morning
    assert noon <= 3  # high at midday


def test_a_crescent_has_a_curve_to_it() -> None:
    crescent = moon_cells(night_sky(Moon.showing("waxing crescent")))
    assert len(crescent) >= 3
    assert len({y for _, y in crescent}) >= 3  # spans the moon's height, like a sliver


def test_the_midnight_sun_is_up_at_midnight() -> None:
    from datetime import UTC, datetime

    scene = Scene(100, 30, utf8=False, rng=random.Random(3))
    clock = Clock(mode="clock", location=(78.2, 15.6), now=lambda: datetime(2026, 6, 21, 23, 30, tzinfo=UTC))
    clock.update(0.0)
    c = Canvas(100, 30)
    c.blit(scene.background)
    draw_sky(c, scene, clock, WeatherSystem(scene, random.Random(1), fixed="clear"), t=0.0)
    assert find(c, "O") is not None


def moon_box(c: Canvas, moon: Moon, south: bool) -> list[tuple[int, int]]:
    """Every cell of the moon's disc, dark or lit, found from the full moon in the same spot."""
    full = moon_cells(night_sky(Moon.showing("full"), south))
    xs, ys = [x for x, _ in full], [y for _, y in full]
    return [(x, y) for y in range(min(ys), max(ys) + 1) for x in range(min(xs), max(xs) + 1)]


@pytest.mark.parametrize("phase", ["waxing crescent", "waning crescent"])
@pytest.mark.parametrize("south", [True, False])
def test_no_star_ever_shows_in_the_dark_of_a_crescent(phase: str, south: bool) -> None:
    c = night_sky(Moon.showing(phase), south)
    assert all(c.chars[y][x] not in ".*+" for x, y in moon_box(c, Moon.showing(phase), south))


@pytest.mark.parametrize("phase", ["waxing crescent", "waning crescent"])
@pytest.mark.parametrize("south", [True, False])
def test_you_call_this_a_moon_puts_a_star_in_the_crescent(phase: str, south: bool) -> None:
    moon = Moon.showing(phase)
    scene = Scene(100, 30, utf8=False, rng=random.Random(3))
    c = Canvas(100, 30)
    c.blit(scene.background)
    ws = WeatherSystem(scene, random.Random(1), fixed="clear")
    ws.clouds = []  # a cloudless sky, so nothing hides any of the moon
    draw_sky(c, scene, Clock(mode="fixed", hour=23.0), ws, t=0.0, moon=moon, south=south, star_in_moon=True)
    lit = set(moon_cells(c))
    stars = [(x, y) for x, y in moon_box(c, moon, south) if c.chars[y][x] == "*"]
    assert len(stars) == 1 and stars[0] not in lit
    sx, sy = stars[0]
    assert any((sx + dx, sy) in lit for dx in range(-3, 4))  # cradled by the crescent


def test_no_star_in_a_full_moon_even_so() -> None:
    scene = Scene(100, 30, utf8=False, rng=random.Random(3))
    c = Canvas(100, 30)
    c.blit(scene.background)
    ws = WeatherSystem(scene, random.Random(1), fixed="clear")
    ws.clouds = []  # a cloudless sky, so nothing hides any of the moon
    full = Moon.showing("full")
    draw_sky(c, scene, Clock(mode="fixed", hour=23.0), ws, t=0.0, moon=full, star_in_moon=True)
    assert all(c.chars[y][x] != "*" for x, y in moon_box(c, full, True))


@pytest.mark.parametrize("phase", ["waxing crescent", "first quarter", "waning gibbous"])
def test_the_dark_part_of_the_moon_is_a_black_disc(phase: str) -> None:
    moon = Moon.showing(phase)
    c = night_sky(moon)
    lit = set(moon_cells(c))
    dark = [
        (x, y) for x, y in moon_box(c, moon, True) if (x, y) not in lit and c.bg_at(x, y) == color("moon dark")
    ]
    full = moon_cells(night_sky(Moon.showing("full")))
    assert len(dark) + len(lit) == len(full)  # lit and dark together make the whole disc
    assert all(c.chars[y][x] == " " for x, y in dark)


def joke_sky(moon: Moon, south: bool = True) -> Canvas:
    scene = Scene(100, 30, utf8=False, rng=random.Random(3))
    c = Canvas(100, 30)
    c.blit(scene.background)
    ws = WeatherSystem(scene, random.Random(1), fixed="clear")
    ws.clouds = []  # a cloudless sky, so nothing hides any of the moon
    draw_sky(c, scene, Clock(mode="fixed", hour=23.0), ws, t=0.0, moon=moon, south=south, star_in_moon=True)
    return c


@pytest.mark.parametrize("phase", [p for p in PHASES if p != "full"])
@pytest.mark.parametrize("south", [True, False])
def test_the_joke_star_shows_in_every_phase_but_full(phase: str, south: bool) -> None:
    moon = Moon.showing(phase)
    c = joke_sky(moon, south)
    box = moon_box(c, moon, south)
    stars = [(x, y) for x, y in box if c.chars[y][x] == "*"]
    assert len(stars) == 1, phase
    sx, sy = stars[0]
    assert c.bg_at(sx, sy) == color("moon dark")  # on the dark side


def test_a_new_moon_in_the_joke_is_a_black_disc_with_a_star() -> None:
    new = Moon.showing("new")
    c = joke_sky(new)
    box = moon_box(c, new, True)
    dark = [(x, y) for x, y in box if c.bg_at(x, y) == color("moon dark")]
    assert len(dark) == 17  # the whole disc


def test_clouds_hide_the_sun_behind_them() -> None:
    from asciiviary.weather import CLOUDS, Cloud

    scene = Scene(100, 30, utf8=False, rng=random.Random(3))
    clock = Clock(mode="fixed", hour=12.0)
    ws = WeatherSystem(scene, random.Random(1), fixed="clear")
    ws.clouds = []  # a cloudless sky, so nothing hides any of the moon
    bare = Canvas(100, 30)
    bare.blit(scene.background)
    draw_sky(bare, scene, clock, ws, t=0.0)
    sx = find(bare, "-- O --")
    sy = next(y for y in range(30) if "-- O --" in bare.row(y))
    assert sx is not None
    ws.clouds = [Cloud(x=sx - 2, y=sy - 1, speed=0.0, shape=CLOUDS[0])]  # right over the sun
    c = Canvas(100, 30)
    c.blit(scene.background)
    ws.draw_back(c, t=0.0)
    draw_sky(c, scene, clock, ws, t=0.0)
    for dy, line in enumerate(CLOUDS[0]):
        ink = [i for i, ch in enumerate(line) if ch != " "]
        for x in range(sx - 2 + ink[0], sx - 2 + ink[-1] + 1):
            assert c.chars[sy - 1 + dy][x] in line, (x, sy - 1 + dy)  # only cloud, no sun poking through


def test_the_sky_reaches_down_behind_the_ridge() -> None:
    from asciiviary.sky import paint_sky

    scene = Scene(100, 30, utf8=True, rng=random.Random(3))
    c = Canvas(100, 30)
    paint_sky(c, scene, Clock(mode="fixed", hour=12.0), WeatherSystem(scene, random.Random(1), fixed="clear"))
    ridge = [x for x in range(100) if scene.background.chars[scene.skyline[x]][x] in RIDGE_GLYPHS]
    assert len(ridge) > 50  # mostly bare hilltop, with a few poles and trees in front
    assert all(c.bg_at(x, scene.skyline[x]) != 0 for x in ridge)  # the ridge cell has sky above its block
    assert all(c.bg_at(x, scene.skyline[x] + 1) == 0 for x in range(100))  # below that, land


def test_sky_bands_are_level_across_the_hills() -> None:
    from asciiviary.sky import paint_sky

    scene = Scene(120, 30, utf8=False, rng=random.Random(3))
    c = Canvas(120, 30)
    paint_sky(c, scene, Clock(mode="fixed", hour=19.0), WeatherSystem(scene, random.Random(1), fixed="clear"))
    for y in range(min(scene.skyline)):
        assert len({c.bg_at(x, y) for x in range(120)}) == 1, y


def test_only_a_full_moon_is_drawn_bigger() -> None:
    from asciiviary.sky import MOON_DISC, moon_sprite

    quarter = Moon(age=Moon.showing("last quarter").age, super=True)
    assert len(moon_sprite(quarter, south=True, utf8=False)[0]) == len(MOON_DISC)


def test_the_ascii_moon_is_a_solid_disc_not_letters() -> None:
    c = night_sky(Moon.showing("full"))
    assert all(c.chars[y][x] == " " for x, y in moon_cells(c))


def test_a_half_moon_looks_half_lit() -> None:
    for phase in ("first quarter", "last quarter"):
        lit = len(moon_cells(night_sky(Moon.showing(phase))))
        assert 6 <= lit <= 9, (phase, lit)  # about half of the 17-cell disc


def test_night_shades_backgrounds_too() -> None:
    # A cloud drifting in front of a mountain keeps the rock behind it, so that rock darkens with the rest.
    canvas = Canvas(1, 1)
    canvas.put_bg(0, 0, color("green"))
    shade(canvas, NIGHT)
    assert canvas.bg_at(0, 0) == color("night green")


def test_no_alpenglow_under_cloud() -> None:
    # The pink on the snow at dawn and dusk is the low sun on it; overcast, there's none.
    canvas = Canvas(1, 1)
    canvas.put(0, 0, "█", color("white"))
    shade(canvas, "dusk", sunlit=False)
    assert canvas.color_at(0, 0) == color("white")


def test_a_pole_through_the_ridge_keeps_the_hill_round_it() -> None:
    # Sky goes behind the ridge's own partial block, but a pole standing there is in front of the hill.
    from asciiviary.sky import paint_sky

    for utf8 in (True, False):
        scene = Scene(100, 30, utf8=utf8, rng=random.Random(3))
        x = 50
        scene.background.put(x, scene.skyline[x], scene.glyphs.pole, color("brown"))
        c = Canvas(100, 30)
        c.blit(scene.background)
        paint_sky(
            c, scene, Clock(mode="fixed", hour=12.0), WeatherSystem(scene, random.Random(1), fixed="clear")
        )
        assert c.bg_at(x, scene.skyline[x]) == 0
        assert c.bg_at(x, scene.skyline[x] - 1) != 0
