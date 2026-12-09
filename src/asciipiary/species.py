"""The bee catalogue: bees, and the other insects about the flowers. Add one
by adding a Species to CATALOGUE, then list it in a habitat (habitats.py) so
it turns up somewhere.

Sprites are lists of strings, drawn facing RIGHT (they get mirrored to face
left). Spaces are transparent. Every frame in an animation must be the same
size, and UTF-8 versions must match the ASCII size. The bottom row of a
perched sprite sits just above the perch.

Paint masks colour a sprite cell by cell: same shape as the frames, one
letter per cell from palette.PAINT (w white, G leaf green, r red, ...). A
space or "." uses the species' main colour. One mask covers every frame of
the animation, so keep the coloured parts in the same place across frames.

In call text, "~" becomes a music note when running with --utf8.
"""

import unicodedata
from dataclasses import dataclass

from .sprites import Sprite

# Where bees can land. The scene provides perches of these kinds.
# (WIRE covers power lines and fence posts; FLOWER is a bloom on a stem; HIVE is a hive's roof.)
TREE, WIRE, WATER, GROUND, ROCK = "tree", "wire", "water", "ground", "rock"
FLOWER, HIVE = "flower", "hive"

# Times of day (see daylight.py).
DAWN, DAY, DUSK, NIGHT = "dawn", "day", "dusk", "night"
DAYTIME = frozenset({DAWN, DAY, DUSK})
NIGHTTIME = frozenset({DUSK, NIGHT, DAWN})


@dataclass(frozen=True)
class Species:
    name: str
    color: str  # main colour: a name from palette.PALETTE
    fly: list[Sprite]  # flight (or walking) animation frames
    perch: list[Sprite]  # frame 0 is the resting pose; others are shown now and then (blinks, etc.)
    calls: tuple[str, ...]  # what it says
    perches_on: frozenset[str]  # perch kinds it will land on; empty means it never lands
    fly_paint: list[str] | None = None  # paint masks (see above)
    perch_paint: list[str] | None = None
    fly_utf8: list[Sprite] | None = None  # optional nicer sprites for --utf8 (same sizes)
    perch_utf8: list[Sprite] | None = None
    speed: float = 14.0  # cells per second
    stay: tuple[float, float] = (8.0, 25.0)  # seconds it sits on a perch (min, max)
    chattiness: float = 0.08  # chance per second of making a call
    flock: tuple[int, int] = (1, 1)  # how many arrive together (min, max)
    hop_chance: float = 0.0  # chance it hops to another perch instead of leaving
    timid: bool = True  # flees when a predator is about
    predator: bool = False  # scares timid bees while it's on screen
    bossiness: int = 0  # landing near less bossy bees of another species chases them off
    active: frozenset[str] = DAYTIME  # times of day it's about
    flightless: bool = False  # walks in along the ground instead of flying
    landing_call: str | None = None  # said on landing, e.g. a splash
    maori: str | None = None  # its Māori name, with macrons (they're dropped in ASCII mode)
    english: str | None = None  # its English name
    loops: tuple[int, int] = (0, 0)  # bees that never land: extra passes back and forth before leaving
    flutter: float = 0.6  # how much it rises and falls in flight
    recruits: float = 0.0  # chance that landing at a hive it dances, and hivemates head out (events.py)

    def label(self, utf8: bool) -> str:
        """How it's named on screen: "pī (honeybee)", or "pi (honeybee)" in ASCII."""
        main = self.maori or self.english or self.name
        text = f"{main} ({self.english})" if self.maori and self.english and self.english != main else main
        return text if utf8 else plain(text)

    def sprites(self, utf8: bool) -> tuple[list[Sprite], list[Sprite]]:
        """(flight frames, perched frames) for the chosen character set."""
        if utf8:
            return self.fly_utf8 or self.fly, self.perch_utf8 or self.perch
        return self.fly, self.perch


def plain(text: str) -> str:
    """Drop accents and macrons: "wētā" -> "weta"."""
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))


# ---- shapes shared by several insects ------------------------------------------

# A bee: stinger on the left, head on the right, wings over the back. Perched,
# the wings fold flat and now and then give a buzz.
BEE_FLY = [[" ^^ ", "<##o"], [" ~~ ", "<##o"]]
BEE_FLY_U = [[" ⌃⌃ ", "<▒▒●"], [" ∼∼ ", "<▒▒●"]]
BEE_PERCH = [[" .. ", "<##o"], [" ^^ ", "<##o"]]
BEE_PERCH_U = [[" ·· ", "<▒▒●"], [" ⌃⌃ ", "<▒▒●"]]

# A small native bee.
LITTLE_FLY = [[" ^ ", "<%o"], [" ~ ", "<%o"]]
LITTLE_FLY_U = [[" ⌃ ", "<▒●"], [" ∼ ", "<▒●"]]
LITTLE_PERCH = [[" . ", "<%o"], [" ^ ", "<%o"]]
LITTLE_PERCH_U = [[" · ", "<▒●"], [" ⌃ ", "<▒●"]]

# A wasp: nipped in at the waist.
WASP_FLY = [["  ^^ ", "<==-o"], ["  ~~ ", "<==-o"]]
WASP_FLY_U = [["  ⌃⌃ ", "<══─●"], ["  ∼∼ ", "<══─●"]]

# A butterfly, wings open and shut. Perched, it sits with them up, opening them to the sun now and then.
BUTTERFLY_FLY = [["\\ /", "(o)", "/ \\"], [" | ", "(o)", " | "]]
BUTTERFLY_FLY_U = [["╲ ╱", "(●)", "╱ ╲"], [" │ ", "(●)", " │ "]]
BUTTERFLY_PERCH = [[" | ", "(o)"], ["\\ /", "(o)"]]
BUTTERFLY_PERCH_U = [[" │ ", "(●)"], ["╲ ╱", "(●)"]]

# A wētā: big spiky back legs, long feelers, walking.
WETA_WALK = [["  /\\   ", "<(###)~", " ^ ^ ^ "], ["  /\\   ", "<(###)~", "  ^ ^ ^"]]
WETA_WALK_U = [["  ╱╲   ", "<(▓▓▓)∼", " ʌ ʌ ʌ "], ["  ╱╲   ", "<(▓▓▓)∼", "  ʌ ʌ ʌ"]]
WETA_SIT = [WETA_WALK[0], ["  /\\   ", "<(###)-", " ^ ^ ^ "]]  # feelers twitching
WETA_SIT_U = [WETA_WALK_U[0], ["  ╱╲   ", "<(▓▓▓)‐", " ʌ ʌ ʌ "]]

BLOOMS = frozenset({FLOWER, TREE})  # flowers, and trees in flower


CATALOGUE: list[Species] = [
    # ---- the hive ----
    Species(
        name="honeybee",
        maori="pī",
        english="honeybee",
        color="gold",
        fly=BEE_FLY,
        fly_utf8=BEE_FLY_U,
        fly_paint=[" ww ", "KyKK"],
        perch=BEE_PERCH,
        perch_utf8=BEE_PERCH_U,
        perch_paint=[" ww ", "KyKK"],
        calls=("~bzzz~", "*buzz*", "~hmmm~", "*gathers pollen*"),
        perches_on=frozenset({FLOWER, TREE, HIVE, WATER}),
        speed=11.0,
        stay=(3.0, 10.0),
        chattiness=0.12,
        flock=(1, 3),
        hop_chance=0.7,  # flower to flower to flower
        recruits=0.5,
        flutter=0.9,
    ),
    Species(
        name="swarm",  # a queen and half her hive, looking for a new home
        english="honeybee swarm",
        color="gold",
        fly=[["~o"], ["-o"]],
        fly_utf8=[["∼●"], ["-●"]],
        fly_paint=["wK"],
        perch=[[".o"], ["o."]],
        perch_utf8=[["·●"], ["●·"]],
        perch_paint=["yK"],
        calls=("~BZZZZZ~", "~hmmmmm~"),
        perches_on=frozenset({TREE, WIRE}),
        speed=8.0,
        stay=(10.0, 30.0),
        chattiness=0.08,
        flock=(8, 14),
        active=frozenset({DAY}),
        flutter=1.4,
    ),
    Species(
        name="drone",  # a male honeybee: big eyes, no sting, no chores
        english="drone",
        color="gold",
        fly=[[" ^^^ ", "<###O"], [" ~~~ ", "<###O"]],
        fly_utf8=[[" ⌃⌃⌃ ", "<▒▒▒●"], [" ∼∼∼ ", "<▒▒▒●"]],
        fly_paint=[" www ", "nyKyK"],
        perch=[[" ... ", "<###O"], [" ^^^ ", "<###O"]],
        perch_utf8=[[" ··· ", "<▒▒▒●"], [" ⌃⌃⌃ ", "<▒▒▒●"]],
        perch_paint=[" www ", "nyKyK"],
        calls=("~drone~", "~vvvvv~", "*does nothing*"),
        perches_on=frozenset({HIVE, FLOWER}),
        speed=9.0,
        stay=(10.0, 30.0),
        chattiness=0.08,
        flock=(1, 2),
        recruits=0.0,  # drones don't forage, so there's nothing to dance about
    ),
    Species(
        name="queen",
        english="queen bee",
        color="gold",
        fly=[["  ^^  ", "<####o"], ["  ~~  ", "<####o"]],
        fly_utf8=[["  ⌃⌃  ", "<▓▓▓▓●"], ["  ∼∼  ", "<▓▓▓▓●"]],
        fly_paint=["  ww  ", "KoyoyK"],
        perch=[["  ..  ", "<####o"], ["  ^^  ", "<####o"]],
        perch_utf8=[["  ··  ", "<▓▓▓▓●"], ["  ⌃⌃  ", "<▓▓▓▓●"]],
        perch_paint=["  ww  ", "KoyoyK"],
        calls=("~toot toot~", "~quack quack~", "~tooooot~"),  # queens really do pipe like this
        perches_on=frozenset({HIVE}),
        speed=8.0,
        stay=(15.0, 40.0),
        chattiness=0.15,
        timid=False,
        bossiness=4,
        active=frozenset({DAY}),
    ),
    # ---- other bees ----
    Species(
        name="bumblebee",
        english="bumblebee",
        color="gold",
        fly=[["  ^^  ", "<(%%)o"], ["  ~~  ", "<(%%)o"]],
        fly_utf8=[["  ⌃⌃  ", "<(▒▒)●"], ["  ∼∼  ", "<(▒▒)●"]],
        fly_paint=["  ww  ", "wyKyKK"],
        perch=[["  ..  ", "<(%%)o"], ["  ^^  ", "<(%%)o"]],
        perch_utf8=[["  ··  ", "<(▒▒)●"], ["  ⌃⌃  ", "<(▒▒)●"]],
        perch_paint=["  ww  ", "wyKyKK"],
        calls=("~BRRRMMM~", "*bumbles*", "~bzzoom~", "*bonks a flower*"),
        perches_on=BLOOMS,
        speed=7.0,
        stay=(4.0, 12.0),
        chattiness=0.12,
        hop_chance=0.6,
        timid=False,
        bossiness=2,
        flutter=1.2,
    ),
    Species(
        name="native bee",  # Leioproctus: digs its nest in sandy banks
        maori="ngaro huruhuru",
        english="native bee",
        color="dark",
        fly=LITTLE_FLY,
        fly_utf8=LITTLE_FLY_U,
        fly_paint=[" w ", "KnK"],
        perch=LITTLE_PERCH,
        perch_utf8=LITTLE_PERCH_U,
        perch_paint=[" w ", "KnK"],
        calls=("~zzz~", "*digs*", "~bz~"),
        perches_on=frozenset({FLOWER, TREE, GROUND}),
        speed=12.0,
        stay=(3.0, 8.0),
        chattiness=0.08,
        flock=(1, 3),
        hop_chance=0.6,
    ),
    Species(
        name="masked bee",  # Hylaeus: tiny, black, with a yellow face
        english="masked bee",
        color="dark",
        fly=[[" ^ ", "<=o"], [" ~ ", "<=o"]],
        fly_utf8=[[" ⌃ ", "<═●"], [" ∼ ", "<═●"]],
        fly_paint=[" w ", "KKy"],
        perch=[[" . ", "<=o"], [" ^ ", "<=o"]],
        perch_utf8=[[" · ", "<═●"], [" ⌃ ", "<═●"]],
        perch_paint=[" w ", "KKy"],
        calls=("~zz~", "*sip*"),
        perches_on=BLOOMS,
        speed=12.0,
        stay=(3.0, 8.0),
        chattiness=0.06,
        hop_chance=0.6,
    ),
    Species(
        name="leafcutter",  # off home with a neat round piece of leaf
        english="leafcutter bee",
        color="dark",
        fly=[[" ^^ ", "<##o", "  @ "], [" ~~ ", "<##o", "  @ "]],
        fly_utf8=[[" ⌃⌃ ", "<▓▓●", "  ♣ "], [" ∼∼ ", "<▓▓●", "  ♣ "]],
        fly_paint=[" ww ", "KkKK", "  G "],
        perch=BEE_PERCH,
        perch_utf8=BEE_PERCH_U,
        perch_paint=[" ww ", "KkKK"],
        calls=("*snip snip*", "~bzz~", "*cuts a circle*"),
        perches_on=BLOOMS,
        speed=11.0,
        stay=(4.0, 10.0),
        chattiness=0.1,
        hop_chance=0.4,
    ),
    # ---- not bees, but they'd like you to think so ----
    Species(
        name="hoverfly",
        english="hoverfly",
        color="gold",
        fly=[[" ^^ ", "=##O"], [" ~~ ", "=##O"]],
        fly_utf8=[[" ⌃⌃ ", "≈▒▒●"], [" ∼∼ ", "≈▒▒●"]],
        fly_paint=[" ww ", "KyKn"],
        perch=[[" .. ", "=##O"], [" ^^ ", "=##O"]],
        perch_utf8=[[" ·· ", "≈▒▒●"], [" ⌃⌃ ", "≈▒▒●"]],
        perch_paint=[" ww ", "KyKn"],
        calls=("*hovers*", "~zzip~", "*hangs in the air*"),
        perches_on=frozenset({FLOWER}),
        speed=16.0,
        stay=(1.0, 4.0),
        chattiness=0.1,
        hop_chance=0.8,
        flutter=1.6,
    ),
    Species(
        name="cicada",
        maori="kihikihi",
        english="cicada",
        color="olive",
        fly=[["  ^^ ", "<==#)"], ["  ~~ ", "<==#)"]],
        fly_utf8=[["  ⌃⌃ ", "<══▓)"], ["  ∼∼ ", "<══▓)"]],
        fly_paint=["  ww ", "kkkGK"],
        perch=[["  __ ", "<==#)"], ["  ^^ ", "<==#)"]],
        perch_utf8=[["  __ ", "<══▓)"], ["  ⌃⌃ ", "<══▓)"]],
        perch_paint=["  kk ", "kkkGK"],
        calls=("*CHIRRRR*", "*click click click*", "~zee-zee-zee~", "*CHIRR-CHIRR*"),
        perches_on=frozenset({TREE}),
        speed=15.0,
        stay=(15.0, 40.0),
        chattiness=0.35,
        timid=False,
        active=frozenset({DAY}),
    ),
    # ---- butterflies ----
    Species(
        name="monarch",
        english="monarch",
        color="orange",
        fly=BUTTERFLY_FLY,
        fly_utf8=BUTTERFLY_FLY_U,
        fly_paint=["o o", "oKo", "o o"],
        perch=BUTTERFLY_PERCH,
        perch_utf8=BUTTERFLY_PERCH_U,
        perch_paint=["o o", "oKo"],
        calls=("*flutter*", "*glides*"),
        perches_on=BLOOMS,
        speed=6.0,
        stay=(5.0, 15.0),
        chattiness=0.04,
        hop_chance=0.4,
        active=frozenset({DAY}),
        flutter=2.0,
    ),
    Species(
        name="red admiral",
        maori="kahukura",
        english="red admiral",
        color="dark",
        fly=BUTTERFLY_FLY,
        fly_utf8=BUTTERFLY_FLY_U,
        fly_paint=["r r", "rKr", "w w"],
        perch=BUTTERFLY_PERCH,
        perch_utf8=BUTTERFLY_PERCH_U,
        perch_paint=["r r", "rKr"],
        calls=("*flutter*", "*basks*"),
        perches_on=BLOOMS,
        speed=7.0,
        stay=(5.0, 15.0),
        chattiness=0.04,
        hop_chance=0.4,
        active=frozenset({DAY}),
        flutter=2.0,
    ),
    Species(
        name="ringlet",  # found only high in the Southern Alps
        english="black mountain ringlet",
        color="dark",
        fly=BUTTERFLY_FLY,
        fly_utf8=BUTTERFLY_FLY_U,
        fly_paint=["o o", "KKK", "K K"],
        perch=BUTTERFLY_PERCH,
        perch_utf8=BUTTERFLY_PERCH_U,
        perch_paint=["o o", "KKK"],
        calls=("*flutter*", "*suns itself on the scree*"),
        perches_on=frozenset({FLOWER, ROCK}),
        speed=7.0,
        stay=(5.0, 15.0),
        chattiness=0.04,
        hop_chance=0.4,
        active=frozenset({DAY}),
        flutter=2.0,
    ),
    # ---- what bees are afraid of ----
    Species(
        name="german wasp",
        english="German wasp",
        color="gold",
        fly=WASP_FLY,
        fly_utf8=WASP_FLY_U,
        fly_paint=["  ww ", "KyKKy"],
        perch=[["<==-o"]],  # never lands, but every species needs a perched pose
        calls=("*zzt*", "~ZZZZ~", "*eyes up the hive*"),
        perches_on=frozenset(),
        speed=13.0,
        chattiness=0.12,
        timid=False,
        predator=True,
        active=frozenset({DAY}),
        loops=(0, 1),
    ),
    Species(
        name="paper wasp",
        english="Asian paper wasp",
        color="orange",
        fly=[["  ^^ ", "<==-o", "  ,, "], ["  ~~ ", "<==-o", "  '' "]],
        fly_utf8=[["  ⌃⌃ ", "<══─●", "  ,, "], ["  ∼∼ ", "<══─●", "  '' "]],
        fly_paint=["  ww ", "KoKKy", "  oo "],
        perch=[["<==-o"]],
        calls=("*zzt*", "*dangles its legs*"),
        perches_on=frozenset(),
        speed=8.0,
        chattiness=0.1,
        timid=False,
        predator=True,
        active=frozenset({DAY}),
    ),
    Species(
        name="dragonfly",  # NZ's giant dragonfly: a fast, hungry hunter
        maori="kapokapowai",
        english="bush giant dragonfly",
        color="dark",
        fly=[["  \\\\  ", "=====O", "  //  "], ["  --  ", "=====O", "  --  "]],
        fly_utf8=[["  ╲╲  ", "═════●", "  ╱╱  "], ["  ──  ", "═════●", "  ──  "]],
        fly_paint=["  ww  ", "KyKyKG", "  ww  "],
        perch=[["=====O"]],
        calls=("*whirr*", "*snap*", "*clatter*"),
        perches_on=frozenset(),
        speed=22.0,
        chattiness=0.1,
        timid=False,
        predator=True,
        active=frozenset({DAY}),
        loops=(1, 2),
    ),
    # ---- out at night ----
    Species(
        name="moth",
        english="moth",
        color="buff",
        fly=[["\\ /", "{o}"], ["_ _", "{o}"]],
        fly_utf8=[["╲ ╱", "{●}"], ["_ _", "{●}"]],
        fly_paint=["b b", "nKn"],
        perch=[["/o\\"], ["{o}"]],
        perch_utf8=[["╱●╲"], ["{●}"]],
        perch_paint=["nKn"],
        calls=("*flutter*", "*bonk*", "*looks for a light*"),
        perches_on=frozenset({TREE, WIRE, FLOWER}),
        speed=8.0,
        stay=(6.0, 20.0),
        chattiness=0.08,
        flock=(1, 3),
        hop_chance=0.3,
        active=NIGHTTIME,
        loops=(0, 2),
        flutter=2.2,
    ),
    Species(
        name="puriri moth",  # big and green, out of its tree for just a night or two
        maori="pepetuna",
        english="pūriri moth",
        color="leaf",
        fly=[["\\\\ //", "({o})"], ["__ __", "({o})"]],
        fly_utf8=[["╲╲ ╱╱", "({●})"], ["__ __", "({●})"]],
        fly_paint=["GG GG", "GGKGG"],
        perch=[["//o\\\\"], ["({o})"]],
        perch_utf8=[["╱╱●╲╲"], ["({●})"]],
        perch_paint=["GGKGG"],
        calls=("*flap flap*", "*FLUTTER*", "*circles the lamp*"),
        perches_on=frozenset({TREE}),
        speed=7.0,
        stay=(10.0, 30.0),
        chattiness=0.08,
        timid=False,
        active=NIGHTTIME,
        flutter=1.8,
    ),
    Species(
        name="huhu",
        maori="huhu",
        english="huhu beetle",
        color="brown",
        fly=[["  \\/ ", "(##)="], ["  /\\ ", "(##)="]],
        fly_utf8=[["  ╲╱ ", "(▓▓)═"], ["  ╱╲ ", "(▓▓)═"]],
        fly_paint=["  ww ", "nbbnK"],
        perch=[["(##)="], ["(##)~"]],
        perch_utf8=[["(▓▓)═"], ["(▓▓)∼"]],
        perch_paint=["nbbnK"],
        calls=("*BONK*", "*whirr*", "*crash-lands*"),
        perches_on=frozenset({TREE, WIRE}),
        speed=6.0,
        stay=(10.0, 30.0),
        chattiness=0.1,
        timid=False,
        bossiness=1,
        active=NIGHTTIME,
        landing_call="*thud*",
        flutter=1.5,
    ),
    Species(
        name="tree weta",
        english="tree wētā",
        color="brown",
        fly=WETA_WALK,
        fly_utf8=WETA_WALK_U,
        fly_paint=["  nn   ", "nnnnnKk", " n n n "],
        perch=WETA_SIT,
        perch_utf8=WETA_SIT_U,
        perch_paint=["  nn   ", "nnnnnKk", " n n n "],
        calls=("*scritch scritch*", "*click*", "*kicks its spiky legs*"),
        perches_on=frozenset({GROUND, ROCK}),
        speed=3.0,
        stay=(15.0, 40.0),
        chattiness=0.1,
        flightless=True,
        timid=False,
        active=NIGHTTIME,
    ),
    Species(
        name="stone weta",  # freezes solid in winter, and thaws out fine
        english="mountain stone wētā",
        color="dark",
        fly=WETA_WALK,
        fly_utf8=WETA_WALK_U,
        fly_paint=["  KK   ", "KnKnKKk", " K K K "],
        perch=WETA_SIT,
        perch_utf8=WETA_SIT_U,
        perch_paint=["  KK   ", "KnKnKKk", " K K K "],
        calls=("*scritch*", "*freezes solid*", "*thaws out*"),
        perches_on=frozenset({GROUND, ROCK}),
        speed=2.5,
        stay=(15.0, 40.0),
        chattiness=0.1,
        flightless=True,
        timid=False,
        active=NIGHTTIME,
    ),
    Species(
        name="mosquito",
        maori="waeroa",
        english="mosquito",
        color="grey",
        fly=[[" v ", "=o-"], [" ^ ", "=o-"]],
        fly_utf8=[[" ⌄ ", "≈●─"], [" ⌃ ", "≈●─"]],
        fly_paint=[" w ", "kKk"],
        perch=[["=o-"]],  # never lands (where you can see it)
        calls=("~eeeeeee~", "~eeee~", "*bzzz*"),
        perches_on=frozenset(),
        speed=9.0,
        chattiness=0.3,
        flock=(1, 4),
        timid=False,
        active=NIGHTTIME,
        loops=(2, 4),
        flutter=2.4,
    ),
]

_BY_NAME = {s.name: s for s in CATALOGUE}


def by_name(name: str) -> Species | None:
    return _BY_NAME.get(name)
