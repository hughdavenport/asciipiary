import random
from collections import defaultdict

import pytest

from asciiviary.canvas import Canvas
from asciiviary.habitats import HABITATS, Habitat
from asciiviary.scene import Scene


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


def test_perches_in_a_group_leave_room_for_a_bird() -> None:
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
