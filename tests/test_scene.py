import random
from collections import defaultdict

import pytest

from asciipiary.canvas import Canvas
from asciipiary.habitats import HABITATS, Habitat
from asciipiary.scene import Scene


@pytest.mark.parametrize("utf8", [False, True])
@pytest.mark.parametrize(("w", "h"), [(80, 24), (200, 60), (40, 12), (12, 5)])
def test_scene_builds_at_any_size(w: int, h: int, utf8: bool) -> None:
    scene = Scene(w, h, utf8=utf8, rng=random.Random(1))
    assert scene.background.width == w and scene.background.height == h
    canvas = Canvas(w, h)
    canvas.blit(scene.background)
    scene.draw_animated(canvas, t=3.0)
    for p in scene.perches:
        assert 0 <= p.x < w and 1 <= p.y < h


def test_standard_terminal_has_trees_and_a_wire() -> None:
    scene = Scene(80, 24, utf8=False, rng=random.Random(1))
    kinds = {p.kind for p in scene.perches}
    assert {"tree", "wire"} <= kinds


def test_wide_terminal_has_a_pond() -> None:
    scene = Scene(120, 30, utf8=False, rng=random.Random(1))
    assert any(p.kind == "water" for p in scene.perches)


def test_perches_in_a_group_leave_room_for_a_bee() -> None:
    scene = Scene(160, 40, utf8=False, rng=random.Random(7))
    groups: dict[str, list[tuple[int, int]]] = defaultdict(list)
    for p in scene.perches:
        groups[p.group].append((p.x, p.y))
    for spots in groups.values():
        for i, (x1, y1) in enumerate(spots):
            for x2, y2 in spots[i + 1 :]:
                assert abs(x1 - x2) >= 6 or abs(y1 - y2) >= 3


def test_perches_are_on_something() -> None:
    scene = Scene(100, 30, utf8=False, rng=random.Random(3))
    for p in scene.perches:
        assert scene.background.chars[p.y][p.x] != " ", p


@pytest.mark.parametrize("habitat", HABITATS, ids=lambda h: h.name)
@pytest.mark.parametrize("seed", range(20))
def test_trees_never_grow_in_the_water(habitat: Habitat, seed: int) -> None:
    scene = Scene(100, 30, utf8=False, rng=random.Random(seed), habitat=habitat)
    ground_water = [(x0, x1) for w in scene.waters for y, x0, x1 in w.rows if y >= scene.ground_y - 2]
    for cx in scene.tree_xs:
        # Roots reach two cells either side of the trunk; the bank sits just outside the water.
        for x0, x1 in ground_water:
            assert cx + 2 < x0 - 1 or cx - 2 > x1, (cx, x0, x1)


@pytest.mark.parametrize("utf8", [False, True])
def test_hills_are_filled_in_enough_to_read_as_land(utf8: bool) -> None:
    scene = Scene(120, 36, utf8=utf8, rng=random.Random(2))
    # Count the stipple in the band between the hill tops and the ground, away from trees and water.
    filled = total = 0
    for y in range(scene.horizon_y + 1, scene.ground_y - 2):
        for x in range(scene.width):
            if (x, y) in scene.solid or scene._wet(x, x):
                continue
            total += 1
            filled += scene.background.chars[y][x] in scene.glyphs.hill_fill
    assert filled / total >= 0.25


def bare(w: int = 80, h: int = 24, utf8: bool = False) -> Scene:
    """A scene that's only ground, to build single pieces on."""
    plain = Habitat("bare", lambda s: s.ground(), bees=())
    return Scene(w, h, utf8=utf8, rng=random.Random(5), habitat=plain)


@pytest.mark.parametrize("utf8", [False, True])
def test_flowers_are_somewhere_for_bees_to_land(utf8: bool) -> None:
    scene = bare(utf8=utf8)
    scene.perches.clear()
    scene.flowers(10, 40)
    scene._settle_perches()
    blooms = [p for p in scene.perches if p.kind == "flower"]
    assert len(blooms) >= 3
    for p in blooms:
        assert scene.background.chars[p.y][p.x] in scene.glyphs.bloom
        assert 10 <= p.x < 40 and p.y < scene.ground_y  # on a stem, above the grass
        assert scene.background.chars[p.y + 1][p.x] == scene.glyphs.stem


@pytest.mark.parametrize("utf8", [False, True])
def test_a_hive_is_solid_with_a_landing_spot_on_its_roof(utf8: bool) -> None:
    scene = bare(utf8=utf8)
    scene.perches.clear()
    scene.hive(30)
    scene._settle_perches()
    hives = [p for p in scene.perches if p.kind == "hive"]
    assert len(hives) == 1
    roof = hives[0]
    assert roof.x == 30 and roof.y < scene.ground_y - 2
    assert (30, scene.ground_y - 1) in scene.solid  # the boxes go right down to the grass
    for y in range(roof.y, scene.ground_y):
        assert scene.background.chars[y][30] != " "


def test_a_hive_keeps_out_of_the_water() -> None:
    scene = bare(120, 30)
    scene.perches.clear()
    scene.pond(20, 40)
    scene.hive(30)
    assert not any(p.kind == "hive" for p in scene.perches)
