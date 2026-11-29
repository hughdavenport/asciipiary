"""The bird catalogue. Add a bird by adding a Species to CATALOGUE.

Sprites are lists of strings, drawn facing RIGHT (they get mirrored to face
left). Spaces are transparent. Every frame in an animation must be the same
size. The bottom row of a perched sprite sits just above the perch.

In call text, "~" becomes a music note when running with --utf8.
"""

from dataclasses import dataclass, field

from .sprites import Sprite

# Where birds can land. The scene provides perches of these kinds.
TREE, WIRE, WATER, GROUND = "tree", "wire", "water", "ground"


@dataclass(frozen=True)
class Species:
    name: str
    key: str  # keyboard shortcut that spawns one (or one flock)
    color: str  # a name from palette.PALETTE
    fly: list[Sprite]  # flight animation frames
    perch: list[Sprite]  # frame 0 is the resting pose; others are shown now and then (blinks, etc.)
    calls: tuple[str, ...]  # what it says
    perches_on: frozenset[str]  # perch kinds it will land on; empty means it never lands
    speed: float = 14.0  # cells per second
    stay: tuple[float, float] = (8.0, 25.0)  # seconds it sits on a perch (min, max)
    chattiness: float = 0.08  # chance per second of making a call
    flock: tuple[int, int] = (1, 1)  # how many arrive together (min, max)
    hop_chance: float = 0.0  # chance it hops to another perch instead of leaving
    timid: bool = True  # flees when a predator is about
    predator: bool = False  # scares timid birds while it's on screen
    bossiness: int = 0  # landing near less bossy birds of another species chases them off
    weight: float = 1.0  # how often it turns up by itself
    fly_utf8: list[Sprite] | None = field(default=None)  # optional nicer sprites for --utf8
    perch_utf8: list[Sprite] | None = field(default=None)

    def sprites(self, utf8: bool) -> tuple[list[Sprite], list[Sprite]]:
        """(flight frames, perched frames) for the chosen character set."""
        if utf8:
            return self.fly_utf8 or self.fly, self.perch_utf8 or self.perch
        return self.fly, self.perch


CATALOGUE: list[Species] = [
    Species(
        name="sparrow",
        key="s",
        color="brown",
        fly=[[" \\\\ ", "=(o>"], [" __ ", "=(o>"]],
        perch=[["(o>"], ["(->"]],
        fly_utf8=[[" ⌄⌄ ", "≈(•>"], [" ⁀⁀ ", "≈(•>"]],
        perch_utf8=[["(•>"], ["(‐>"]],
        calls=("~chirp~", "chip!", "~cheep~"),
        perches_on=frozenset({TREE, WIRE, GROUND}),
        speed=16.0,
        chattiness=0.15,
        flock=(1, 3),
        weight=3.0,
    ),
    Species(
        name="fantail",
        key="f",
        color="gold",
        fly=[[" \\\\ ", "{(o>"], [" __ ", "{(o>"]],
        perch=[["{(o>"], ["}(o>"]],
        perch_utf8=[["{(•>"], ["}(•>"]],
        fly_utf8=[[" ⌄⌄ ", "{(•>"], [" ⁀⁀ ", "{(•>"]],
        calls=("~cheet~", "tsk", "~cheet cheet~"),
        perches_on=frozenset({TREE, WIRE}),
        speed=20.0,
        stay=(2.0, 6.0),
        chattiness=0.2,
        hop_chance=0.7,
        weight=1.5,
    ),
    Species(
        name="tui",
        key="t",
        color="blue",
        fly=[["  \\\\ ", "=((o>", "   * "], ["  __ ", "=((o>", "   * "]],
        perch=[["((o>", "  * "], ["((o<", "  * "]],
        fly_utf8=[["  ⌄⌄ ", "≈((●>", "   ✻ "], ["  ⁀⁀ ", "≈((●>", "   ✻ "]],
        perch_utf8=[["((●>", "  ✻ "], ["((●<", "  ✻ "]],
        calls=("*click*", "~wheeoo~", "*cough*", "~bong~", "~tink tink~", "*wheeze*"),
        perches_on=frozenset({TREE}),
        speed=15.0,
        chattiness=0.25,
        hop_chance=0.3,
        timid=False,
        bossiness=3,
        weight=1.5,
    ),
    Species(
        name="kereru",
        key="k",
        color="leaf",
        fly=[["  \\\\\\  ", "==(##o>"], ["  ___  ", "==(##o>"]],
        perch=[[" _(o>", "(##) "], [" _(->", "(##) "]],
        fly_utf8=[["  ⌄⌄⌄  ", "≈≈(▓▓●>"], ["  ⁀⁀⁀  ", "≈≈(▓▓●>"]],
        perch_utf8=[[" ▁(●>", "(▓▓) "], [" ▁(‐>", "(▓▓) "]],
        calls=("*whoosh*", "~oo~", "*whump whump*"),
        perches_on=frozenset({TREE}),
        speed=9.0,
        stay=(15.0, 40.0),
        chattiness=0.04,
        bossiness=1,
        weight=1.0,
    ),
    Species(
        name="duck",
        key="d",
        color="green",
        fly=[["  \\\\  ", "~~(.)>", "  //  "], ["      ", "~~(.)>", "      "]],
        perch=[["__(.)>", "\\___) "], ["__(.)=", "\\___) "]],
        fly_utf8=[["  ⌄⌄  ", "≈≈(•)>", "  ⁀⁀  "], ["      ", "≈≈(•)>", "      "]],
        perch_utf8=[["__(•)>", "╲___) "], ["__(•)=", "╲___) "]],
        calls=("quack", "quack quack", "*splash*"),
        perches_on=frozenset({WATER}),
        speed=13.0,
        stay=(15.0, 45.0),
        chattiness=0.08,
        flock=(1, 3),
        weight=1.5,
    ),
    Species(
        name="starling",
        key="w",
        color="purple",
        fly=[["\\/"], ["~~"]],
        perch=[["o>"], ["o<"]],
        fly_utf8=[["⌄⌄"], ["⁀⁀"]],
        perch_utf8=[["●>"], ["●<"]],
        calls=("~whirr~", "*click*", "~wheeze~"),
        perches_on=frozenset({WIRE, GROUND}),
        speed=22.0,
        stay=(6.0, 18.0),
        chattiness=0.05,
        flock=(6, 14),
        bossiness=1,
        weight=0.8,
    ),
    Species(
        name="harrier",
        key="h",
        color="orange",
        fly=[["\\___   ___/", "    \\o>/   "], ["___     ___", "   \\_o>/   "]],
        perch=[["(o>"]],  # never lands, but every species needs a perched pose
        fly_utf8=[["╲___   ___╱", "    ╲●>╱   "], ["___     ___", "   ╲_●>╱   "]],
        calls=("kee-ah!", "kee-o"),
        perches_on=frozenset(),
        speed=7.0,
        chattiness=0.12,
        timid=False,
        predator=True,
        weight=0.25,
    ),
]

_BY_KEY = {s.key: s for s in CATALOGUE}


def by_key(key: str) -> Species | None:
    return _BY_KEY.get(key)
