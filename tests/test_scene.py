import random
from collections import defaultdict

import pytest

from aviary.canvas import Canvas
from aviary.scene import Scene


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


@pytest.mark.parametrize("seed", range(40))
def test_trees_never_grow_in_the_pond(seed: int) -> None:
    scene = Scene(100, 30, utf8=False, rng=random.Random(seed))
    assert scene.pond is not None
    x0, x1 = scene.pond
    for cx in scene.tree_xs:
        # Roots reach two cells either side of the trunk; the bank sits just outside the water.
        assert cx + 2 < x0 - 1 or cx - 2 > x1, (cx, scene.pond)
