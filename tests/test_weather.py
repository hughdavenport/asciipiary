import random

import pytest

from asciiviary.canvas import Canvas
from asciiviary.scene import Scene
from asciiviary.weather import KINDS, Weather, WeatherSystem, by_name
from asciiviary.world import LEAVING, PERCHED, World

from .conftest import make_species, run


def scene() -> Scene:
    return Scene(100, 30, utf8=False, rng=random.Random(3))


def system(name: str | None = None, seed: int = 1) -> WeatherSystem:
    return WeatherSystem(scene(), random.Random(seed), fixed=name)


def rendered(ws: WeatherSystem) -> str:
    c = Canvas(ws.scene.width, ws.scene.height)
    c.blit(ws.scene.background)
    ws.draw_back(c, t=0.0)
    ws.draw_front(c, t=0.0)
    return "\n".join(c.row(y) for y in range(c.height))


def test_the_kinds_of_weather_and_their_neighbours_are_real() -> None:
    names = {w.name for w in KINDS}
    assert names == {"clear", "cloudy", "windy", "rain", "storm", "snow", "fog"}
    for w in KINDS:
        assert set(w.neighbours) <= names
        assert w.neighbours
        assert by_name(w.name) is w


def test_fixed_weather_never_changes() -> None:
    ws = system("rain")
    for _ in range(3000):
        ws.update(1.0)
    assert ws.current.name == "rain"


def test_random_weather_wanders_but_only_to_neighbours() -> None:
    ws = system(None)
    seen = [ws.current]
    for _ in range(6000):
        ws.update(1.0)
        if ws.current is not seen[-1]:
            seen.append(ws.current)
    assert len(seen) > 3
    for a, b in zip(seen, seen[1:], strict=False):
        assert b.name in a.neighbours, (a.name, b.name)


def test_random_weather_suits_the_habitat() -> None:
    meadow = WeatherSystem(scene(), random.Random(1))
    assert "snow" not in {w.name for w in meadow.likely}


def test_set_fixes_the_weather_and_auto_lets_it_go() -> None:
    ws = system(None)
    ws.set("fog")
    assert ws.fixed and ws.current.name == "fog"
    ws.auto()
    assert not ws.fixed


def test_next_kind_cycles_and_fixes() -> None:
    ws = system("clear")
    names = []
    for _ in range(len(KINDS)):
        ws.next_kind()
        names.append(ws.current.name)
    assert ws.fixed
    assert sorted(names) == sorted(w.name for w in KINDS)


@pytest.mark.parametrize(("name", "chars"), [("rain", "|\\/"), ("storm", "|\\/"), ("snow", "*.")])
def test_precipitation_falls(name: str, chars: str) -> None:
    ws = system(name)
    for _ in range(40):
        ws.update(0.1)
    sky = rendered(ws)
    assert sum(sky.count(ch) for ch in chars) > 20


def test_clear_skies_have_no_rain_and_few_clouds() -> None:
    clear, cloudy = system("clear"), system("cloudy")
    for _ in range(300):
        clear.update(0.1)
        cloudy.update(0.1)
    assert not clear.drops
    assert len(cloudy.clouds) > len(clear.clouds)


def test_fog_hangs_over_the_landscape() -> None:
    fog = system("fog")
    fog.update(0.1)
    c = Canvas(100, 30)
    fog.draw_front(c, t=0.0)
    assert sum(c.row(y).count(":") + c.row(y).count("~") for y in range(30)) > 50


def test_wind_pushes_flying_birds_downwind() -> None:
    xs = {}
    for name in ("clear", "windy"):
        world = World(scene(), rng=random.Random(4), autospawn=False, weather=name)
        bird = world.spawn(make_species(perches_on=frozenset()))[0]
        bird.x, bird.y, bird.target = 50.0, 10.0, (50.0, 10.0 - 1000)  # flying straight up
        world.update(1.0)
        xs[name] = bird.x
    assert by_name("windy") is not None and by_name("windy").wind > 0  # type: ignore[union-attr]
    assert xs["windy"] > xs["clear"]


def test_lightning_flashes_and_the_thunder_scatters_everyone() -> None:
    world = World(scene(), rng=random.Random(4), autospawn=False, weather="clear")
    birds = [world.spawn(make_species(timid=False))[0] for _ in range(3)]
    run(world, 10)
    assert all(b.state == PERCHED for b in birds)
    world.weather.set("storm")
    world.weather.strike()
    assert world.weather.flashing
    run(world, 2)
    assert all(b.state == LEAVING for b in birds)
    assert any("BOOM" in c.text for c in world.calls)


def arrivals_in(weather: str) -> int:
    """How many times birds turn up over five minutes of this weather."""
    world = World(scene(), rng=random.Random(8), autospawn=True, weather=weather, max_birds=1000)
    original = world.spawn_random
    count = 0

    def counting() -> None:
        nonlocal count
        count += 1
        original()

    world.spawn_random = counting  # type: ignore[method-assign]
    run(world, 300, dt=0.5)
    return count


def test_bad_weather_means_fewer_visitors() -> None:
    assert arrivals_in("storm") < arrivals_in("clear") * 0.6


@pytest.mark.parametrize("name", ["clear", "cloudy", "rain", "storm", "snow", "fog"])
@pytest.mark.parametrize("phase", ["day", "dusk", "night"])
def test_clouds_stand_out_against_the_sky(name: str, phase: str) -> None:
    """Their colour must differ clearly from the sky's, once the light's been applied."""
    from asciiviary.palette import PALETTE
    from asciiviary.sky import shade, sky_colour

    ws = system(name)
    ws._fill_clouds(anywhere=True)
    c = Canvas(100, 30)
    ws.draw_back(c, t=0.0)
    shade(c, phase)
    cells = [(x, y) for y in range(30) for x in range(100) if c.chars[y][x] in "().-_~`"]
    assert cells

    def luminance(palette_name: str) -> float:
        n = PALETTE[palette_name][2]
        if n >= 232:
            return (n - 232) / 23
        r, g, b = ((n - 16) // 36, ((n - 16) // 6) % 6, (n - 16) % 6)
        return (0.3 * r + 0.59 * g + 0.11 * b) / 5

    from asciiviary.palette import NAMES

    sky = luminance(sky_colour(phase, ws, 0.3))
    for x, y in cells:
        assert abs(luminance(NAMES[c.color_at(x, y)]) - sky) > 0.15, (name, phase, NAMES[c.color_at(x, y)])


def test_weather_is_a_dataclass_you_can_add_to() -> None:
    w = Weather("hail", clouds=2.0, neighbours=("storm",))
    assert w.name == "hail" and w.rain == 0.0


def test_upwind_rain_isnt_lost_before_it_reaches_the_screen() -> None:
    from asciiviary.weather import Drop

    tall = Scene(100, 60, utf8=False, rng=random.Random(3))
    ws = WeatherSystem(tall, random.Random(1), fixed="storm")
    w = ws.current
    vy = 16.0
    drop = Drop(x=-w.wind * tall.height / vy, y=0.0, vx=w.wind, vy=vy, snow=False)  # the furthest upwind start
    ws.drops = [drop]
    while drop.x < 0:
        ws.update(0.05)
        assert drop in ws.drops, (drop.x, drop.y)


def test_switching_charset_keeps_the_clouds_and_the_snow() -> None:
    # Pressing u mid-snowfall shouldn't stop the snow, or blow the clouds somewhere else.
    ws = system("snow")
    for _ in range(40):
        ws.update(0.25)
    clouds = [(c.x, c.y) for c in ws.clouds]
    drops = [(d.x, d.y) for d in ws.drops]
    assert clouds and drops
    ws.set_scene(Scene(100, 30, utf8=True, rng=random.Random(3)))
    assert [(c.x, c.y) for c in ws.clouds] == clouds
    assert [(d.x, d.y) for d in ws.drops] == drops


def test_a_smaller_scene_keeps_only_the_weather_that_fits() -> None:
    ws = system("snow")
    for _ in range(40):
        ws.update(0.25)
    small = Scene(40, 12, utf8=False, rng=random.Random(3))
    ws.set_scene(small)
    top = max(1, small.horizon_y // 3)
    assert ws.clouds
    assert all(c.x < small.width + 2 and c.y <= top for c in ws.clouds)
    assert all(
        d.y < small.height and abs(d.x - small.width / 2) < small.width / 2 + ws._drift(d) for d in ws.drops
    )
