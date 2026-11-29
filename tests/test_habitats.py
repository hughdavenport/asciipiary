import random

import pytest

from asciiviary.canvas import Canvas
from asciiviary.habitats import HABITATS, by_name
from asciiviary.scene import Scene
from asciiviary.species import CATALOGUE
from asciiviary.species import by_name as species_by_name
from asciiviary.world import World

SIZES = [(220, 60), (100, 30), (80, 24), (60, 18), (40, 12), (24, 8), (12, 5), (1, 1)]


def test_habitat_names_are_unique_and_looked_up() -> None:
    names = [h.name for h in HABITATS]
    assert len(names) == len(set(names))
    for h in HABITATS:
        assert by_name(h.name) is h
    assert by_name("moon") is None
    assert {"meadow", "coast", "bush", "wetland", "alpine"} <= set(names)


def test_habitats_only_name_real_birds_and_at_most_ten() -> None:
    for h in HABITATS:
        assert 1 <= len(h.birds) <= 10, h.name
        for name, weight in h.birds:
            assert species_by_name(name) is not None, (h.name, name)
            assert weight > 0


def test_every_species_lives_somewhere() -> None:
    homes = {name for h in HABITATS for name, _ in h.birds}
    assert {s.name for s in CATALOGUE} <= homes


@pytest.mark.parametrize("habitat", HABITATS, ids=lambda h: h.name)
@pytest.mark.parametrize(("w", "h"), SIZES)
@pytest.mark.parametrize("utf8", [False, True])
def test_every_habitat_builds_at_every_size(habitat: object, w: int, h: int, utf8: bool) -> None:
    scene = Scene(w, h, utf8=utf8, rng=random.Random(1), habitat=habitat)  # type: ignore[arg-type]
    canvas = Canvas(w, h)
    canvas.blit(scene.background)
    scene.draw_animated(canvas, t=3.0)
    for p in scene.perches:
        assert 0 <= p.x < w and 1 <= p.y < h
        assert scene.background.chars[p.y][p.x] != " ", (habitat, p)


@pytest.mark.parametrize("habitat", HABITATS, ids=lambda h: h.name)
@pytest.mark.parametrize("seed", range(5))
def test_full_size_habitat_has_somewhere_for_each_resident(habitat: object, seed: int) -> None:
    scene = Scene(110, 32, utf8=False, rng=random.Random(seed), habitat=habitat)  # type: ignore[arg-type]
    kinds = {p.kind for p in scene.perches}
    for name, _ in scene.habitat.birds:
        species = species_by_name(name)
        assert species is not None
        if species.perches_on:
            assert species.perches_on & kinds, (scene.habitat.name, name, kinds)


@pytest.mark.parametrize("habitat", HABITATS, ids=lambda h: h.name)
@pytest.mark.parametrize(("w", "h"), [(40, 12), (30, 10)])
def test_small_screens_get_a_compact_scene_with_places_to_land(habitat: object, w: int, h: int) -> None:
    scene = Scene(w, h, utf8=False, rng=random.Random(4), habitat=habitat)  # type: ignore[arg-type]
    assert scene.compact
    assert len(scene.perches) >= 2, scene.habitat.name


@pytest.mark.parametrize("habitat", HABITATS, ids=lambda h: h.name)
@pytest.mark.parametrize("seed", range(10))
def test_trees_and_rocks_drawn_in_water_are_not_washed_away(habitat: object, seed: int) -> None:
    """Animated water only repaints water, never what was drawn over it."""
    scene = Scene(110, 32, utf8=True, rng=random.Random(seed), habitat=habitat)  # type: ignore[arg-type]
    canvas = Canvas(scene.width, scene.height)
    canvas.blit(scene.background)
    scene.draw_animated(canvas, t=7.3)
    water_glyphs = set(scene.glyphs.water) | set(scene.glyphs.sea) | {" "}
    for y in range(scene.height):
        for x in range(scene.width):
            if scene.background.chars[y][x] not in water_glyphs:
                assert canvas.chars[y][x] == scene.background.chars[y][x] or (
                    scene.background.chars[y][x] in scene.glyphs.foam
                ), (x, y)


def test_big_birds_are_not_sent_to_scenes_too_small_for_them() -> None:
    scene = Scene(30, 10, utf8=False, rng=random.Random(2))
    world = World(scene, rng=random.Random(2), autospawn=False)
    for _ in range(300):
        world.spawn_random()
        for b in world.birds:
            assert world.fits(b.species), b.species.name
        world.clear()


@pytest.mark.parametrize("habitat", HABITATS, ids=lambda h: h.name)
@pytest.mark.parametrize(("w", "h"), [(110, 32), (50, 15)])
def test_ascii_and_utf8_layouts_have_the_same_perches(habitat: object, w: int, h: int) -> None:
    """So switching charsets with `u` leaves every bird where it is."""
    spots = [
        [(p.x, p.y, p.kind) for p in Scene(w, h, utf8=u, rng=random.Random(9), habitat=habitat).perches]  # type: ignore[arg-type]
        for u in (False, True)
    ]
    assert spots[0] == spots[1]
