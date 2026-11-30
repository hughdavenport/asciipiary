from asciiviary.canvas import Canvas
from asciiviary.scene import Scene
from asciiviary.world import ARRIVING, LEAVING, PERCHED, World

from .conftest import make_species, run

SETTLE = 10  # seconds: long enough to fly in from off screen and land


def perches_of(scene: Scene, kind: str) -> list:  # type: ignore[type-arg]
    return [p for p in scene.perches if p.kind == kind]


def test_spawned_bird_starts_offscreen_and_lands_on_a_perch(world: World) -> None:
    bird = world.spawn(make_species())[0]
    assert bird.state == ARRIVING
    assert bird.x < 0 or bird.x >= world.scene.width
    run(world, 20)
    assert bird.state == PERCHED
    assert bird.perch is not None
    assert bird.perch.kind in {"tree", "wire"}
    assert (round(bird.x), round(bird.y)) == (bird.perch.x, bird.perch.y)


def test_two_birds_never_share_a_perch(world: World) -> None:
    birds = [world.spawn(make_species())[0] for _ in range(10)]
    perches = [b.perch for b in birds]
    assert None not in perches
    assert len({id(p) for p in perches}) == len(perches)


def test_bird_leaves_after_its_stay_and_is_removed(world: World) -> None:
    bird = world.spawn(make_species(stay=(2.0, 2.0)))[0]
    run(world, 20)
    assert bird.state == LEAVING
    run(world, 40)
    assert bird not in world.birds


def test_bird_with_nowhere_to_land_flies_straight_through(world: World) -> None:
    bird = world.spawn(make_species(perches_on=frozenset()))[0]
    assert bird.perch is None
    run(world, 30)
    assert bird not in world.birds


def test_predator_overhead_scares_off_timid_birds(world: World) -> None:
    small = [world.spawn(make_species())[0] for _ in range(3)]
    brave = world.spawn(make_species(name="brave", timid=False))[0]
    run(world, SETTLE)
    assert all(b.state == PERCHED for b in small + [brave])
    world.spawn(make_species(name="hawk", predator=True, timid=False, perches_on=frozenset()))
    run(world, SETTLE)
    assert all(b.state == LEAVING for b in small)
    assert brave.state == PERCHED


def test_bossy_bird_landing_scatters_other_species_on_the_same_tree(world: World) -> None:
    trees = perches_of(world.scene, "tree")
    biggest = max({p.group for p in trees}, key=lambda g: sum(p.group == g for p in trees))
    tree = [p for p in trees if p.group == biggest]
    assert len(tree) >= 4
    wire = perches_of(world.scene, "wire")
    meek_on_tree = [world.spawn(make_species(), perch=p)[0] for p in tree[:2]]
    meek_on_wire = world.spawn(make_species(), perch=wire[0])[0]
    same_kind = world.spawn(make_species(name="bully"), perch=tree[2])[0]
    run(world, SETTLE)
    assert all(b.state == PERCHED for b in meek_on_tree + [meek_on_wire, same_kind])

    world.spawn(make_species(name="bully", bossiness=5), perch=tree[3])
    run(world, SETTLE)
    assert all(b.state == LEAVING for b in meek_on_tree)
    assert meek_on_wire.state == PERCHED
    assert same_kind.state == PERCHED


def test_flock_arrives_together_and_leaves_together(world: World) -> None:
    flock = world.spawn(make_species(flock=(5, 5), stay=(100.0, 100.0)))
    assert len(flock) == 5
    assert len({b.flock_id for b in flock}) == 1
    run(world, SETTLE)
    assert all(b.state == PERCHED for b in flock)
    flock[0].leave()
    world.update(0.1)
    assert all(b.state == LEAVING for b in flock)


def test_startle_sends_everyone_away(world: World) -> None:
    birds = [world.spawn(make_species())[0] for _ in range(4)]
    run(world, SETTLE)
    world.startle()
    assert all(b.state == LEAVING for b in birds)


def test_chorus_makes_every_perched_bird_call(world: World) -> None:
    for _ in range(4):
        world.spawn(make_species(calls=("~la~",)))
    run(world, SETTLE)
    world.calls.clear()
    world.chorus()
    assert len(world.calls) == 4
    assert all(c.text == "~la~" for c in world.calls)


def test_calls_drift_up_and_fade(world: World) -> None:
    world.spawn(make_species(chattiness=1000.0))
    world.update(0.1)
    call = world.calls[0]
    y0 = call.y
    run(world, 0.5)
    assert call.y < y0
    run(world, 10)
    assert call not in world.calls


def test_utf8_calls_use_music_notes(scene: Scene) -> None:
    import random

    world = World(scene, rng=random.Random(5), autospawn=False, utf8=True)
    world.spawn(make_species(calls=("~la~",), chattiness=1000.0))
    world.update(0.1)
    assert world.calls[0].text == "♪la♪"


def test_birds_are_drawn_standing_on_their_perch(world: World) -> None:
    bird = world.spawn(make_species(perch=[["(o>"]]))[0]
    run(world, 20)
    assert bird.perch is not None
    canvas = Canvas(world.scene.width, world.scene.height)
    world.draw(canvas)
    row = canvas.row(bird.perch.y - 1)
    assert "(o>" in row or "<o)" in row


def test_autospawn_keeps_the_sky_busy(scene: Scene) -> None:
    import random

    world = World(scene, rng=random.Random(9), autospawn=True, max_birds=12)
    seen = 0
    for _ in range(600):
        world.update(0.1)
        seen = max(seen, len(world.birds))
    assert seen > 0
    assert seen <= 12 + 12  # one flock may overshoot the cap by its own size


def test_resizing_sends_stranded_birds_away(world: World) -> None:
    import random

    bird = world.spawn(make_species())[0]
    run(world, 20)
    world.set_scene(Scene(30, 10, utf8=False, rng=random.Random(2)))
    assert bird.state == LEAVING
    assert bird.perch is None


def test_new_scene_with_the_same_perches_keeps_birds_where_they_are(world: World) -> None:
    import random

    birds = [world.spawn(make_species())[0] for _ in range(3)]
    run(world, 20)
    twin = Scene(world.scene.width, world.scene.height, utf8=True, rng=random.Random(1234))
    world.set_scene(twin)
    assert all(b.state == PERCHED for b in birds)
    assert all(b.perch in twin.perches and b.perch.occupant is b for b in birds)


def test_flightless_birds_walk_in_along_the_ground(world: World) -> None:
    walker = world.spawn(make_species(flightless=True, perches_on=frozenset({"ground"}), speed=10.0))[0]
    assert walker.perch is not None
    ys = set()
    for _ in range(200):
        world.update(0.1)
        ys.add(round(walker.y, 3))
        if walker.state == PERCHED:
            break
    assert walker.state == PERCHED
    assert ys == {float(walker.perch.y)}
    walker.leave()
    run(world, 1)
    assert walker.y == walker.target[1] == world.scene.ground_y


def test_landing_call_is_said_on_touchdown(world: World) -> None:
    bird = world.spawn(make_species(landing_call="*SPLOOSH*"))[0]
    for _ in range(200):
        world.update(0.1)
        if bird.state == PERCHED:
            break
    assert [c.text for c in world.calls] == ["*SPLOOSH*"]


def test_paint_masks_colour_each_cell(world: World) -> None:
    from asciiviary.palette import color

    bird = world.spawn(make_species(color="leaf", perch=[["(##)"]], perch_paint=[".ww."], chattiness=0.0))[0]
    run(world, 20)
    assert bird.state == PERCHED and bird.perch is not None
    canvas = Canvas(world.scene.width, world.scene.height)
    world.draw(canvas)
    y = bird.perch.y - 1
    x = bird.perch.x - 2
    assert canvas.row(y)[x : x + 4] in ("(##)", ")##(")
    assert [canvas.color_at(x + i, y) for i in range(4)] == [
        color("leaf"),
        color("white"),
        color("white"),
        color("leaf"),
    ]


def test_random_birds_come_from_the_habitat(world: World) -> None:
    residents = {name for name, _ in world.scene.habitat.birds}
    for _ in range(100):
        world.spawn_random()
    assert {b.species.name for b in world.birds} <= residents


def test_only_night_birds_turn_up_at_night() -> None:
    import random

    from asciiviary.habitats import by_name
    from asciiviary.species import by_name as species_by_name

    bush = Scene(110, 32, utf8=False, rng=random.Random(1), habitat=by_name("bush"))
    world = World(bush, rng=random.Random(2), autospawn=False, time="night")
    for _ in range(200):
        world.spawn_random()
    names = {b.species.name for b in world.birds}
    assert names
    assert all("night" in species_by_name(n).active for n in names)  # type: ignore[union-attr]


def test_day_birds_go_to_bed_when_night_falls(world: World) -> None:
    from asciiviary.daylight import Clock

    birds = [world.spawn(make_species())[0] for _ in range(4)]
    run(world, SETTLE)
    assert all(b.state == PERCHED for b in birds)
    world.clock = Clock.from_option("night")
    owl = world.spawn(make_species(name="owl", active=frozenset({"night"})))[0]
    run(world, 40)
    assert all(b.state == LEAVING or b not in world.birds for b in birds)
    assert owl.state == PERCHED


def test_the_dawn_chorus_is_louder_than_the_day() -> None:
    import random

    from asciiviary.daylight import Clock

    counts = {}
    for phase in ("dawn", "day"):
        world = World(Scene(100, 30, utf8=False, rng=random.Random(1)), rng=random.Random(3), autospawn=False)
        world.clock = Clock.from_option(phase)
        for _ in range(4):
            world.spawn(make_species(chattiness=0.2))
        run(world, SETTLE)
        said = 0
        for _ in range(300):
            before = len(world.calls)
            world.update(0.1)
            said += max(0, len(world.calls) - before)
        counts[phase] = said
    assert counts["dawn"] > counts["day"] * 2


def test_walkers_stay_on_the_ground_when_the_terminal_grows(world: World) -> None:
    import random

    walk = dict(flightless=True, perches_on=frozenset({"ground"}), speed=2.0)
    arriving = world.spawn(make_species(**walk))[0]
    leaving = world.spawn(make_species(**walk))[0]
    leaving.leave()
    world.update(0.1)
    bigger = Scene(world.scene.width + 40, world.scene.height + 20, utf8=False, rng=random.Random(5))
    world.set_scene(bigger)
    for bird in (arriving, leaving):
        assert bird.y == bigger.ground_y
        assert bird.target[1] == bigger.ground_y
    run(world, 2)
    assert all(b.y == bigger.ground_y for b in (arriving, leaving) if b in world.birds)


def test_loopers_cross_back_and_forth_before_leaving(world: World) -> None:
    bat = world.spawn(make_species(perches_on=frozenset(), loops=(3, 3), speed=30.0))[0]
    turns, facing, on_screen_time = 0, bat.facing, 0.0
    for _ in range(600):
        world.update(0.1)
        if bat not in world.birds:
            break
        if world.on_screen(bat):
            on_screen_time += 0.1
        if bat.facing != facing:
            turns, facing = turns + 1, bat.facing
    assert bat not in world.birds
    assert turns >= 3


def test_flutterers_jink_about_more_than_steady_fliers(world: World) -> None:
    steady = world.spawn(make_species(perches_on=frozenset()))[0]
    bat = world.spawn(make_species(perches_on=frozenset(), flutter=2.5))[0]
    spread = {}
    for bird in (steady, bat):
        offsets = []
        for i in range(60):
            bird.flap = i * 0.37
            offsets.append(bird.bob())
        spread[bird] = max(offsets) - min(offsets)
    assert spread[bat] > spread[steady] * 2


def test_twilight_favours_whoever_s_time_is_coming() -> None:
    import random

    from asciiviary.daylight import Clock
    from asciiviary.habitats import by_name

    bush = Scene(110, 32, utf8=False, rng=random.Random(1), habitat=by_name("bush"))
    world = World(bush, rng=random.Random(2), autospawn=False)
    base = dict(bush.habitat.birds)
    for phase, rising, fading in (("dusk", "kiwi", "tui"), ("dawn", "tui", "kiwi")):
        world.clock = Clock.from_option(phase)
        weights = {s.name: w for s, w in world.residents()}
        assert weights[rising] > base[rising], phase
        assert weights[fading] < base[fading], phase
    world.clock = Clock.from_option("day")
    weights = {s.name: w for s, w in world.residents()}
    assert weights["tui"] == base["tui"]


def test_the_same_seed_flaps_the_same_wings() -> None:
    import random

    flaps = []
    for _ in range(2):
        scene = Scene(100, 30, utf8=False, rng=random.Random(5))
        world = World(scene, rng=random.Random(77), autospawn=False)
        flaps.append([b.flap for b in world.spawn(make_species(flock=(3, 3)))])
    assert flaps[0] == flaps[1]
