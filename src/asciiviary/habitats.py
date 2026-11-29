"""The scenes. Add one by writing a build function and a Habitat below.

A build function lays out the landscape using the pieces on Scene (hills,
ground, water, trees, rocks, wire, ...). `s.compact` is True on small
terminals: draw a cut-down version instead of cramming everything in.

`birds` lists who visits, in the order of the 1-9,0 keys, with how common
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
    birds: tuple[tuple[str, float], ...]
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


def bush(s: "Scene") -> None:
    w = s.width
    s.hills(color_name="green", height=0.2)
    s.ground(chars=s.glyphs.litter, color_name="brown")
    for x in range(s.rng.randint(4, 10), w - 4, 14 if s.compact else 17):
        s.fern(x + s.rng.randint(-2, 2))
    count = max(1, w // 26 if s.compact else w // 20)
    s.trees(0, w, count=count, scale=1.15, overlap=True)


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


def alpine(s: "Scene") -> None:
    w = s.width
    s.mountains()
    s.ground(chars=s.glyphs.tussock, color_name="gold")
    if not s.compact:
        s.tarn(int(w * 0.55), int(w * 0.55) + max(10, w // 8))
    for _ in range(1 if s.compact else s.rng.randint(3, 4)):
        s.rock(s.rng.randint(4, w - 5), width=s.rng.randint(7, 13), height=s.rng.randint(2, 4))
    s.trees(0, w // 3, count=1, shape="cone", scale=0.8)


HABITATS: list[Habitat] = [
    Habitat(
        "meadow",
        meadow,
        birds=(
            ("sparrow", 3.0),
            ("fantail", 1.5),
            ("tui", 1.5),
            ("kereru", 1.0),
            ("duck", 1.5),
            ("starling", 0.8),
            ("pukeko", 0.5),
            ("harrier", 0.25),
            ("morepork", 1.0),
            ("pekapeka", 1.2),
            ("little owl", 1.0),
        ),
        weather={"clear": 3, "cloudy": 2, "windy": 1, "rain": 1, "storm": 0.3, "fog": 0.5},
    ),
    Habitat(
        "coast",
        coast,
        birds=(
            ("red-billed gull", 3.0),
            ("black-backed gull", 1.5),
            ("oystercatcher", 1.5),
            ("shag", 1.5),
            ("gannet", 1.0),
            ("kingfisher", 0.5),
            ("sparrow", 0.6),
            ("harrier", 0.15),
            ("korora", 2.0),
            ("titi", 1.5),
            ("oi", 1.2),
        ),
        weather={"clear": 2, "cloudy": 2, "windy": 2.5, "rain": 1, "storm": 0.6, "fog": 0.7},
    ),
    Habitat(
        "bush",
        bush,
        birds=(
            ("tui", 2.0),
            ("bellbird", 2.0),
            ("kereru", 1.5),
            ("fantail", 2.0),
            ("tomtit", 1.5),
            ("kaka", 0.8),
            ("morepork", 1.5),
            ("kiwi", 1.5),
            ("kakapo", 0.8),
            ("pekapeka", 1.2),
        ),
        weather={"clear": 2, "cloudy": 2, "rain": 2, "fog": 1.2, "storm": 0.3, "windy": 0.5},
    ),
    Habitat(
        "wetland",
        wetland,
        birds=(
            ("duck", 3.0),
            ("black swan", 1.5),
            ("pukeko", 1.5),
            ("heron", 1.0),
            ("kingfisher", 1.0),
            ("fantail", 1.0),
            ("harrier", 0.3),
            ("bittern", 1.0),
            ("pekapeka", 1.0),
            ("pateke", 1.2),
            ("puweto", 1.0),
        ),
        weather={"clear": 2, "cloudy": 2, "rain": 1.5, "fog": 1.5, "windy": 1, "storm": 0.3},
    ),
    Habitat(
        "alpine",
        alpine,
        birds=(
            ("kea", 2.5),
            ("rock wren", 1.5),
            ("pipit", 1.5),
            ("black-backed gull", 0.5),
            ("falcon", 0.3),
            ("harrier", 0.2),
            ("kakapo", 0.6),
            ("roroa", 1.0),
        ),
        weather={"clear": 2, "cloudy": 1.5, "snow": 2.5, "windy": 2, "fog": 1, "storm": 0.4},
    ),
]

_BY_NAME = {h.name: h for h in HABITATS}


def by_name(name: str) -> Habitat | None:
    return _BY_NAME.get(name)
