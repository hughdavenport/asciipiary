import random

import pytest

from aviary.scene import Scene
from aviary.species import Species
from aviary.world import World


def make_species(**overrides: object) -> Species:
    """A plain, predictable bird for behaviour tests."""
    fields: dict[str, object] = dict(
        name="testbird",
        key="z",
        color="brown",
        fly=[["\\o>"], ["/o>"]],
        perch=[["(o>"]],
        calls=("tweet",),
        perches_on=frozenset({"tree", "wire"}),
        speed=20.0,
        stay=(100.0, 100.0),
        chattiness=0.0,
    )
    fields.update(overrides)
    return Species(**fields)  # type: ignore[arg-type]


@pytest.fixture
def rng() -> random.Random:
    return random.Random(1234)


@pytest.fixture
def scene(rng: random.Random) -> Scene:
    return Scene(100, 30, utf8=False, rng=rng)


@pytest.fixture
def world(scene: Scene, rng: random.Random) -> World:
    return World(scene, rng=rng, autospawn=False)


def run(world: World, seconds: float, dt: float = 0.1) -> None:
    for _ in range(round(seconds / dt)):
        world.update(dt)
