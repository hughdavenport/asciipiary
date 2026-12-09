"""The scenes. Add one by writing a build function and a Habitat below.

A build function lays out the landscape using the pieces on Scene (hills,
ground, water, trees, rocks, wire, ...). `s.compact` is True on small
terminals: draw a cut-down version instead of cramming everything in.

`bees` lists who visits, in the order of the 1-9,0 keys, with how common
each is. `weather` is how likely each kind of weather is here.
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .scene import Scene


@dataclass(frozen=True)
class Habitat:
    name: str
    build: "Callable[[Scene], None]"
    bees: tuple[tuple[str, float], ...]
    weather: dict[str, float] = field(default_factory=dict)


def meadow(s: "Scene") -> None:
    w = s.width
    s.hills()
    s.ground()
    land_from = 0
    if not s.compact:
        x0 = s.rng.randint(1, max(1, w // 6))
        x1 = x0 + max(12, min(30, w // 5))
        s.pond(x0, x1)
        land_from = x1 + 4
    span = max(16, int(w * (0.6 if s.compact else 0.45)))
    start = s.rng.randint(w // 4, max(w // 4, w - span - 3)) if not s.compact else max(2, w - span - 2)
    s.wire(start, min(w - 2, start + span))
    s.trees(land_from, w, count=1 if s.compact else None)
    # The apiary: a row of hives, in the gaps between the trees.
    hives = 1 if s.compact else s.rng.randint(2, 3)
    x = land_from + 4 + s.rng.randint(0, 6)
    while hives and x < w - 4:
        if s.hive(x):
            hives -= 1
            x += 10
        else:
            x += 1
    s.flowers(land_from, w)


def coast(s: "Scene") -> None:
    w = s.width
    shore = int(w * (0.4 if s.compact else 0.45))
    s.hills(color_name="green", height=0.07, fill="sand")
    s.ground(chars=s.glyphs.sand, color_name="sand", every=6)
    s.sea(shore)
    # Rocks in the shallows and on the beach.
    for i in range(1 if s.compact else s.rng.randint(2, 3)):
        cx = s.rng.randint(shore + 4, max(shore + 5, w - 8)) if i else shore + s.rng.randint(2, 6)
        s.rock(cx, width=s.rng.randint(7, 11), height=s.rng.randint(2, 3))
    if not s.compact:
        s.rock(s.rng.randint(4, max(5, shore // 3)), width=8, height=2)
    # Pōhutukawa: round, with red flowers.
    s.trees(0, shore - 6, count=1 if s.compact else None, flowers="red")
    # Flowers in the dunes.
    s.flowers(0, shore - 2, colors=("gold", "pink", "white"))


def bush(s: "Scene") -> None:
    w = s.width
    s.hills(color_name="green", height=0.2)
    s.ground(chars=s.glyphs.litter, color_name="brown")
    for x in range(s.rng.randint(4, 10), w - 4, 14 if s.compact else 17):
        s.fern(x + s.rng.randint(-2, 2))
    count = max(1, w // 26 if s.compact else w // 20)
    # Mānuka and rewarewa in flower.
    s.trees(0, w, count=count, scale=1.15, overlap=True, flowers="white")
    s.flowers(0, w, colors=("white", "pink"))


def wetland(s: "Scene") -> None:
    w = s.width
    s.hills(height=0.05)
    s.ground()
    x0, x1 = int(w * 0.12), int(w * 0.88)
    rows = 2 if s.compact else 3
    s.lake(x0, x1, rows)
    s.reeds(x0 - 3, x0 + 4)
    s.reeds(x1 - 4, x1 + 3)
    # Old fence posts poking out of the water.
    for x in range(x0 + 10, x1 - 6, s.rng.randint(13, 19)):
        s.post(x, height=rows + s.rng.randint(1, 2))
    if not s.compact:
        s.wire(int(w * 0.5), min(w - 2, int(w * 0.95)))
        s.trees(0, x0 + 2, count=1)
    # Flax flowers on the banks.
    s.flowers(0, x0 - 4, colors=("red", "orange"))
    s.flowers(x1 + 4, w, colors=("red", "orange"))


def alpine(s: "Scene") -> None:
    w = s.width
    s.mountains()
    s.ground(chars=s.glyphs.tussock, color_name="gold")
    if not s.compact:
        s.tarn(int(w * 0.55), int(w * 0.55) + max(10, w // 8))
    for _ in range(1 if s.compact else s.rng.randint(3, 4)):
        s.rock(s.rng.randint(4, w - 5), width=s.rng.randint(7, 13), height=s.rng.randint(2, 4))
    s.trees(0, w // 3, count=1, shape="cone", scale=0.8)
    # Mountain daisies and buttercups.
    s.flowers(0, w, colors=("white", "gold"))


HABITATS: list[Habitat] = [
    Habitat(
        "meadow",
        meadow,
        bees=(
            ("honeybee", 4.0),
            ("bumblebee", 1.5),
            ("drone", 0.8),
            ("leafcutter", 0.8),
            ("hoverfly", 1.2),
            ("swarm", 0.4),
            ("queen", 0.2),
            ("monarch", 0.8),
            ("cicada", 0.8),
            ("german wasp", 0.3),
            ("moth", 1.5),
            ("huhu", 0.8),
            ("tree weta", 1.0),
        ),
        weather={"clear": 3, "cloudy": 2, "windy": 1, "rain": 1, "storm": 0.3, "fog": 0.5},
    ),
    Habitat(
        "coast",
        coast,
        bees=(
            ("honeybee", 2.0),
            ("native bee", 2.0),
            ("masked bee", 1.2),
            ("bumblebee", 1.0),
            ("hoverfly", 1.0),
            ("monarch", 1.0),
            ("cicada", 0.8),
            ("paper wasp", 0.4),
            ("moth", 1.5),
            ("tree weta", 1.0),
        ),
        weather={"clear": 2, "cloudy": 2, "windy": 2.5, "rain": 1, "storm": 0.6, "fog": 0.7},
    ),
    Habitat(
        "bush",
        bush,
        bees=(
            ("honeybee", 1.5),
            ("masked bee", 1.5),
            ("native bee", 1.0),
            ("bumblebee", 0.8),
            ("hoverfly", 1.0),
            ("cicada", 2.0),
            ("red admiral", 1.2),
            ("german wasp", 0.6),
            ("puriri moth", 1.2),
            ("huhu", 1.2),
            ("tree weta", 1.2),
            ("moth", 1.0),
        ),
        weather={"clear": 2, "cloudy": 2, "rain": 2, "fog": 1.2, "storm": 0.3, "windy": 0.5},
    ),
    Habitat(
        "wetland",
        wetland,
        bees=(
            ("honeybee", 1.5),
            ("bumblebee", 1.2),
            ("hoverfly", 1.5),
            ("masked bee", 1.0),
            ("red admiral", 0.8),
            ("dragonfly", 0.5),
            ("paper wasp", 0.3),
            ("moth", 1.5),
            ("mosquito", 2.0),
        ),
        weather={"clear": 2, "cloudy": 2, "rain": 1.5, "fog": 1.5, "windy": 1, "storm": 0.3},
    ),
    Habitat(
        "alpine",
        alpine,
        bees=(
            ("bumblebee", 2.5),
            ("native bee", 1.5),
            ("hoverfly", 1.2),
            ("honeybee", 0.5),
            ("ringlet", 1.2),
            ("german wasp", 0.2),
            ("stone weta", 1.5),
            ("moth", 1.0),
        ),
        weather={"clear": 2, "cloudy": 1.5, "snow": 2.5, "windy": 2, "fog": 1, "storm": 0.4},
    ),
]

_BY_NAME = {h.name: h for h in HABITATS}


def by_name(name: str) -> Habitat | None:
    return _BY_NAME.get(name)
