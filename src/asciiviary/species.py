"""The bird catalogue. Add a bird by adding a Species to CATALOGUE, then list
it in a habitat (habitats.py) so it turns up somewhere.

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

# Where birds can land. The scene provides perches of these kinds.
# (WIRE covers power lines and fence posts.)
TREE, WIRE, WATER, GROUND, ROCK = "tree", "wire", "water", "ground", "rock"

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
    predator: bool = False  # scares timid birds while it's on screen
    bossiness: int = 0  # landing near less bossy birds of another species chases them off
    active: frozenset[str] = DAYTIME  # times of day it's about
    flightless: bool = False  # walks in along the ground instead of flying
    landing_call: str | None = None  # said on landing, e.g. a splash
    maori: str | None = None  # its Māori name, with macrons (they're dropped in ASCII mode)
    english: str | None = None  # its English name
    loops: tuple[int, int] = (0, 0)  # birds that never land: extra passes back and forth before leaving
    flutter: float = 0.6  # how much it rises and falls in flight

    def label(self, utf8: bool) -> str:
        """How it's named on screen: "kererū (NZ pigeon)", or "kereru (NZ pigeon)" in ASCII."""
        main = self.maori or self.english or self.name
        text = f"{main} ({self.english})" if self.maori and self.english and self.english != main else main
        return text if utf8 else plain(text)

    def short(self, utf8: bool) -> str:
        """Just the first name: "kererū"."""
        text = self.maori or self.english or self.name
        return text if utf8 else plain(text)

    def sprites(self, utf8: bool) -> tuple[list[Sprite], list[Sprite]]:
        """(flight frames, perched frames) for the chosen character set."""
        if utf8:
            return self.fly_utf8 or self.fly, self.perch_utf8 or self.perch
        return self.fly, self.perch


def plain(text: str) -> str:
    """Drop accents and macrons: "kākāpō" -> "kakapo"."""
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))


# ---- shapes shared by several birds -------------------------------------------

# A small perching bird. Masks: wings, then tail/back/eye/beak; head, then tail/back/belly/chest.
SONG_FLY = [[" \\\\ ", "=(o>"], [" __ ", "=(o>"]]
SONG_FLY_U = [[" ⌄⌄ ", "≈(•>"], [" ⁀⁀ ", "≈(•>"]]
SONG_PERCH = [["  (o>", "\\(__)"], ["  (->", "\\(__)"]]
SONG_PERCH_U = [["  (•>", "╲(__)"], ["  (‐>", "╲(__)"]]

# A gull-ish bird sitting or standing.
SEABIRD_PERCH = [["  (o>", "=(__)"], ["  (->", "=(__)"]]
SEABIRD_PERCH_U = [["  (•>", "≈(__)"], ["  (‐>", "≈(__)"]]

# A parrot: hooked beak, sturdy body.
PARROT_FLY = [["  \\\\\\  ", "==(##o)"], ["  ___  ", "==(##o)"]]
PARROT_FLY_U = [["  ⌄⌄⌄  ", "≈≈(▓▓●)"], ["  ⁀⁀⁀  ", "≈≈(▓▓●)"]]
PARROT_PERCH = [["  (o) ", "((##) ", "  ''  "], ["  (o\\ ", "((##) ", "  ''  "]]
PARROT_PERCH_U = [["  (●) ", "((▓▓) ", "  ''  "], ["  (●╲ ", "((▓▓) ", "  ''  "]]


CATALOGUE: list[Species] = [
    # ---- meadow and farmland ----
    Species(
        name="sparrow",
        english="sparrow",
        color="brown",
        fly=SONG_FLY,
        fly_utf8=SONG_FLY_U,
        fly_paint=[" nn ", "nnKk"],
        perch=SONG_PERCH,
        perch_utf8=SONG_PERCH_U,
        perch_paint=["  nKk", "nnkkk"],
        calls=("~chirp~", "chip!", "~cheep~"),
        perches_on=frozenset({TREE, WIRE, GROUND}),
        speed=16.0,
        chattiness=0.15,
        flock=(1, 3),
    ),
    Species(
        name="fantail",
        maori="pīwakawaka",
        english="fantail",
        color="dark",
        fly=[[" \\\\ ", "{(o>"], [" __ ", "{(o>"]],
        fly_utf8=[[" ⌄⌄ ", "{(•>"], [" ⁀⁀ ", "{(•>"]],
        fly_paint=[" KK ", "wKwk"],
        perch=[["  (o>", "{(__)"], ["  (o>", "}(__)"]],
        perch_utf8=[["  (•>", "{(__)"], ["  (•>", "}(__)"]],
        perch_paint=["  Kwk", "wKbbb"],
        calls=("~cheet~", "tsk", "~cheet cheet~"),
        perches_on=frozenset({TREE, WIRE}),
        speed=20.0,
        stay=(2.0, 6.0),
        chattiness=0.2,
        hop_chance=0.7,
    ),
    Species(
        name="tui",
        maori="tūī",
        color="navy",
        fly=[["  \\\\ ", "=((o>", "   * "], ["  __ ", "=((o>", "   * "]],
        fly_utf8=[["  ⌄⌄ ", "≈((●>", "   ✻ "], ["  ⁀⁀ ", "≈((●>", "   ✻ "]],
        fly_paint=["  BB ", "NNwBK", "   w "],
        perch=[["((o>", "  * "], ["((o<", "  * "]],
        perch_utf8=[["((●>", "  ✻ "], ["((●<", "  ✻ "]],
        perch_paint=["NwBK", "  w "],
        calls=("*click*", "~wheeoo~", "*cough*", "~bong~", "~tink tink~", "*wheeze*"),
        perches_on=frozenset({TREE}),
        speed=15.0,
        chattiness=0.25,
        hop_chance=0.3,
        timid=False,
        bossiness=3,
    ),
    Species(
        name="kereru",
        maori="kererū",
        english="NZ pigeon",
        color="leaf",
        fly=[["  \\\\\\  ", "==(##o>"], ["  ___  ", "==(##o>"]],
        fly_utf8=[["  ⌄⌄⌄  ", "≈≈(██●>"], ["  ⁀⁀⁀  ", "≈≈(██●>"]],
        fly_paint=["  GGG  ", "zzGwwGr"],
        perch=[["  (o>", "((##)"], ["  (->", "((##)"]],
        perch_utf8=[["  (●>", "((██)"], ["  (‐>", "((██)"]],
        perch_paint=["  Grr", "zGwww"],
        calls=("*whoosh*", "~oo~", "*whump whump*"),
        perches_on=frozenset({TREE}),
        speed=9.0,
        stay=(15.0, 40.0),
        chattiness=0.04,
        bossiness=1,
        landing_call="*whump*",
    ),
    Species(
        name="duck",
        english="mallard",
        color="grey",
        fly=[["  \\\\  ", "~~(.)>", "  //  "], ["      ", "~~(.)>", "      "]],
        fly_utf8=[["  ⌄⌄  ", "≈≈(•)>", "  ⁀⁀  "], ["      ", "≈≈(•)>", "      "]],
        fly_paint=["  kk  ", "kkGKGy", "  kk  "],
        perch=[["__(.)>", "\\___) "], ["__(.)=", "\\___) "]],
        perch_utf8=[["__(•)>", "╲___) "], ["__(•)=", "╲___) "]],
        perch_paint=["kkGKGy", "kkkkn "],
        calls=("quack", "quack quack", "*dabble*"),
        perches_on=frozenset({WATER}),
        speed=13.0,
        stay=(15.0, 45.0),
        flock=(1, 3),
        landing_call="*splash*",
    ),
    Species(
        name="starling",
        english="starling",
        color="purple",
        fly=[["\\/"], ["~~"]],
        fly_utf8=[["⌄⌄"], ["⁀⁀"]],
        perch=[["o>"], ["o<"]],
        perch_utf8=[["●>"], ["●<"]],
        perch_paint=["py"],
        calls=("~whirr~", "*click*", "~wheeze~"),
        perches_on=frozenset({WIRE, GROUND}),
        speed=22.0,
        stay=(6.0, 18.0),
        chattiness=0.05,
        flock=(6, 14),
        bossiness=1,
    ),
    Species(
        name="harrier",
        maori="kāhu",
        english="harrier",
        color="brown",
        fly=[["\\___   ___/", "    \\o>/   "], ["___     ___", "   \\_o>/   "]],
        fly_utf8=[["╲___   ___╱", "    ╲●>╱   "], ["___     ___", "   ╲_●>╱   "]],
        fly_paint=["nnnn   nnnn", "   nnbyn   "],
        perch=[["(o>"]],  # never lands, but every species needs a perched pose
        calls=("kee-ah!", "kee-o"),
        perches_on=frozenset(),
        speed=7.0,
        chattiness=0.12,
        timid=False,
        predator=True,
        active=frozenset({DAY}),
    ),
    Species(
        name="kingfisher",
        maori="kōtare",
        english="kingfisher",
        color="cyan",
        fly=[["  \\\\  ", "==(o=="], ["  __  ", "==(o=="]],
        fly_utf8=[["  ⌄⌄  ", "≈≈(●══"], ["  ⁀⁀  ", "≈≈(●══"]],
        fly_paint=["  cc  ", "cccbKK"],
        perch=[["  (o==", "\\(##) "], ["  (-==", "\\(##) "]],
        perch_utf8=[["  (●══", "╲(▓▓) "], ["  (‐══", "╲(▓▓) "]],
        perch_paint=["  cKKK", "ccbbb "],
        calls=("~kek kek kek~", "*plop*", "~kree~"),
        perches_on=frozenset({WIRE, TREE}),
        speed=18.0,
        stay=(6.0, 20.0),
        chattiness=0.1,
        timid=False,
    ),
    Species(
        name="pukeko",
        maori="pūkeko",
        color="navy",
        fly=[["  (o>", "<(##)", " / \\ "], ["  (o>", "<(##)", "  |  "]],
        fly_utf8=[["  (●>", "<(▓▓)", " ╱ ╲ "], ["  (●>", "<(▓▓)", "  │  "]],
        fly_paint=["  Brr", "wNBBB", " o o "],
        perch=[["  (o>", "<(##)", " / \\ "], ["  (o>", "^(##)", " / \\ "]],
        perch_utf8=[["  (●>", "<(▓▓)", " ╱ ╲ "], ["  (●>", "^(▓▓)", " ╱ ╲ "]],
        perch_paint=["  Brr", "wNBBB", " o o "],
        calls=("*SKRAARK*", "~kuh-kuh~", "*screech*"),
        perches_on=frozenset({GROUND}),
        speed=5.0,
        stay=(10.0, 30.0),
        chattiness=0.08,
        flightless=True,
        bossiness=2,
    ),
    Species(
        name="morepork",
        maori="ruru",
        english="morepork",
        color="brown",
        fly=[["\\_(O,O)_/"], ["_/(O,O)\\_"]],
        fly_utf8=[["╲_(●,●)_╱"], ["_╱(●,●)╲_"]],
        fly_paint=["nnnyKynnn"],
        perch=[[" ,_, ", "(O,O)", "(_v_)"], [" ,_, ", "(-,O)", "(_v_)"]],
        perch_utf8=[[" ,_, ", "(●,●)", "(_v_)"], [" ,_, ", "(‐,●)", "(_v_)"]],
        perch_paint=[" nnn ", "nyKyn", "nbbbn"],
        calls=("~more-pork~", "~ruru~", "~quor-quo~"),
        perches_on=frozenset({TREE}),
        speed=8.0,
        stay=(20.0, 60.0),
        chattiness=0.1,
        timid=False,
        active=NIGHTTIME,
    ),
    # ---- coast ----
    Species(
        name="red-billed gull",
        maori="tarāpunga",
        english="red-billed gull",
        color="white",
        fly=[["\\_   _/", "  \\o>/ "], ["       ", "~~\\o>~~"]],
        fly_utf8=[["╲_   _╱", "  ╲●>╱ "], ["       ", "≈≈╲●>≈≈"]],
        fly_paint=["kk   kk", "kkkwrkk"],
        perch=SEABIRD_PERCH,
        perch_utf8=SEABIRD_PERCH_U,
        perch_paint=["  wKr", "Kkwww"],
        calls=("~kek~", "*squabble*", "~scraa~", "mine!"),
        perches_on=frozenset({ROCK, GROUND, WATER}),
        speed=15.0,
        chattiness=0.2,
        flock=(1, 4),
        bossiness=1,
    ),
    Species(
        name="black-backed gull",
        maori="karoro",
        english="black-backed gull",
        color="white",
        fly=[["\\__   __/", "   \\o>/  "], ["         ", "~~~\\o>~~~"]],
        fly_utf8=[["╲__   __╱", "   ╲●>╱  "], ["         ", "≈≈≈╲●>≈≈≈"]],
        fly_paint=["KKK   KKK", "KKKKwyKKK"],
        perch=SEABIRD_PERCH,
        perch_utf8=SEABIRD_PERCH_U,
        perch_paint=["  wKy", "KKwww"],
        calls=("~ha-ha-ha~", "*kyow*", "~kow kow~"),
        perches_on=frozenset({ROCK, GROUND, WATER}),
        speed=12.0,
        chattiness=0.1,
        timid=False,
        bossiness=3,
    ),
    Species(
        name="oystercatcher",
        maori="tōrea",
        english="oystercatcher",
        color="dark",
        fly=[["  \\\\  ", "==(o--"], ["  __  ", "==(o--"]],
        fly_utf8=[["  ⌄⌄  ", "≈≈(●──"], ["  ⁀⁀  ", "≈≈(●──"]],
        fly_paint=["  wK  ", "KKKroo"],
        perch=[["  (o--", "<(__) ", "  ^^  "], ["  (o-_", "<(__) ", "  ^^  "]],
        perch_utf8=[["  (●──", "<(__) ", "  ʌʌ  "], ["  (●─_", "<(__) ", "  ʌʌ  "]],
        perch_paint=["  Kroo", "KKwww ", "  PP  "],
        calls=("*KLEEP!*", "~kleep kleep~", "*peep*"),
        perches_on=frozenset({GROUND, ROCK}),
        speed=16.0,
        chattiness=0.18,
        flock=(1, 2),
        bossiness=2,
    ),
    Species(
        name="shag",
        maori="kawau",
        english="shag",
        color="dark",
        fly=[["  \\\\  ", "==(o> "], ["  __  ", "==(o> "]],
        fly_utf8=[["  ⌄⌄  ", "≈≈(●> "], ["  ⁀⁀  ", "≈≈(●> "]],
        fly_paint=["  KK  ", "KKKwk "],
        # The second pose is a shag holding its wings out to dry.
        perch=[["   (o> ", "   (#) ", "    ^  "], ["\\_ (o> ", "  \\(#)/", "    ^  "]],
        perch_utf8=[["   (●> ", "   (█) ", "    ʌ  "], ["╲_ (●> ", "  ╲(█)╱", "    ʌ  "]],
        perch_paint=["KK Kwk ", "  KKwKK", "    K  "],
        calls=("*grunt*", "*splosh*"),
        perches_on=frozenset({ROCK, WATER}),
        speed=14.0,
        stay=(15.0, 40.0),
        chattiness=0.04,
        landing_call="*plop*",
    ),
    Species(
        name="gannet",
        maori="tākapu",
        english="gannet",
        color="white",
        fly=[["\\___ ___/", "   =o>   "], ["___   ___", "   =o>   "]],
        fly_utf8=[["╲___ ___╱", "   ≈●>   "], ["___   ___", "   ≈●>   "]],
        fly_paint=["Kwww wwwK", "   wyk   "],
        perch=SEABIRD_PERCH,
        perch_utf8=SEABIRD_PERCH_U,
        perch_paint=["  yyk", "Kwwww"],
        calls=("*urrah*", "*kirra*"),
        perches_on=frozenset({WATER}),
        speed=17.0,
        stay=(5.0, 15.0),
        chattiness=0.05,
        landing_call="*SPLOOSH*",
    ),
    Species(
        name="korora",
        maori="kororā",
        english="little penguin",
        color="blue",
        fly=[[" (o>", "/(_)", " ^^ "], [" (o>", "\\(_)", "^  ^"]],
        fly_utf8=[[" (●>", "╱(_)", " ʌʌ "], [" (●>", "╲(_)", "ʌ  ʌ"]],
        fly_paint=[" BKK", "BBww", "kkkk"],
        perch=[[" (o>", "/(_)", " ^^ "], [" (o>", "|(_)", " ^^ "]],
        perch_utf8=[[" (●>", "╱(_)", " ʌʌ "], [" (●>", "│(_)", " ʌʌ "]],
        perch_paint=[" BKK", "BBww", " kk "],
        calls=("*bray*", "~waaa-aa~", "*growl*"),
        perches_on=frozenset({GROUND, ROCK}),
        speed=3.0,
        stay=(20.0, 50.0),
        chattiness=0.12,
        flightless=True,
        flock=(1, 3),
        active=NIGHTTIME,
    ),
    # ---- bush ----
    Species(
        name="bellbird",
        maori="korimako",
        english="bellbird",
        color="olive",
        fly=SONG_FLY,
        fly_utf8=SONG_FLY_U,
        fly_paint=[" ll ", "KlKK"],
        perch=SONG_PERCH,
        perch_utf8=SONG_PERCH_U,
        perch_paint=["  pKK", "Kllll"],
        calls=("~ting ting~", "~tink-tonk~", "~bong bong~", "~chime~"),
        perches_on=frozenset({TREE}),
        speed=16.0,
        chattiness=0.3,
        hop_chance=0.3,
    ),
    Species(
        name="tomtit",
        maori="miromiro",
        english="tomtit",
        color="dark",
        fly=SONG_FLY,
        fly_utf8=SONG_FLY_U,
        fly_paint=[" ww ", "KKwK"],
        perch=SONG_PERCH,
        perch_utf8=SONG_PERCH_U,
        perch_paint=["  KwK", "KKwww"],
        calls=("~seet~", "~ti-oly-oly~", "*seet seet*"),
        perches_on=frozenset({TREE}),
        speed=16.0,
        stay=(3.0, 10.0),
        chattiness=0.15,
        hop_chance=0.5,
    ),
    Species(
        name="kaka",
        maori="kākā",
        color="olive",
        fly=PARROT_FLY,
        fly_utf8=PARROT_FLY_U,
        fly_paint=["  rrr  ", "nnnnnKk"],
        perch=PARROT_PERCH,
        perch_utf8=PARROT_PERCH_U,
        perch_paint=["  nKk ", "rnnnn ", "  KK  "],
        calls=("*KRAAK*", "~ka-aa~", "*screech*", "~whistle~"),
        perches_on=frozenset({TREE}),
        speed=13.0,
        chattiness=0.18,
        timid=False,
        bossiness=4,
    ),
    Species(
        name="falcon",
        maori="kārearea",
        english="falcon",
        color="dark",
        fly=[["\\_   ", "==\\o>"], [" _/  ", "==/o>"]],
        fly_utf8=[["╲_   ", "══╲●>"], [" _╱  ", "══╱●>"]],
        fly_paint=["KK K ", "KKKby"],
        perch=[["(o>"]],
        calls=("*kek-kek-kek*", "~kree~"),
        perches_on=frozenset(),
        speed=26.0,
        chattiness=0.1,
        timid=False,
        predator=True,
    ),
    Species(
        name="kiwi",
        maori="kiwi",
        color="brown",
        fly=[[" .--.    ", "(%%%%)o__", " /  \\    "], [" .--.    ", "(%%%%)o__", "  ||     "]],
        fly_utf8=[[" .--.    ", "(▒▒▒▒)●__", " ╱  ╲    "], [" .--.    ", "(▒▒▒▒)●__", "  ││     "]],
        fly_paint=[" nnnn    ", "nnnnnnKss", " kkkk    "],
        # The second pose is probing the ground with that long bill.
        perch=[[" .--.    ", "(%%%%)o__", " /  \\    "], [" .--.    ", "(%%%%)o  ", " /  \\ \\_ "]],
        perch_utf8=[[" .--.    ", "(▒▒▒▒)●__", " ╱  ╲    "], [" .--.    ", "(▒▒▒▒)●  ", " ╱  ╲ ╲_ "]],
        perch_paint=[" nnnn    ", "nnnnnnKss", " kkkk ss "],
        calls=("~kee-wee~", "*sniff sniff*", "~kee-wee kee-wee~"),
        perches_on=frozenset({GROUND}),
        speed=3.5,
        stay=(15.0, 40.0),
        chattiness=0.1,
        flightless=True,
        active=NIGHTTIME,
    ),
    # ---- wetland ----
    Species(
        name="black swan",
        maori="kakīānau",
        english="black swan",
        color="dark",
        fly=[["   \\\\\\    ", "~~~(##)o=="], ["   ___    ", "~~~(##)o=="]],
        fly_utf8=[["   ⌄⌄⌄    ", "≈≈≈(██)●══"], ["   ⁀⁀⁀    ", "≈≈≈(██)●══"]],
        fly_paint=["   www    ", "KKKKKKKKrw"],
        perch=[["  ,_  ", "  (o==", "__))  ", "\\___) "], ["  ,_  ", "  (-==", "__))  ", "\\___) "]],
        perch_utf8=[["  ,_  ", "  (●══", "__))  ", "╲___) "], ["  ,_  ", "  (‐══", "__))  ", "╲___) "]],
        perch_paint=["  KK  ", "  Krrw", "KKKK  ", "KKKKK "],
        calls=("~whoo~", "*hiss*", "~bugle~"),
        perches_on=frozenset({WATER}),
        speed=11.0,
        stay=(20.0, 50.0),
        chattiness=0.06,
        flock=(1, 2),
        timid=False,
        bossiness=2,
        landing_call="*sploosh*",
    ),
    Species(
        name="heron",
        maori="matuku moana",
        english="white-faced heron",
        color="grey",
        fly=[["  \\\\\\\\  ", "==(##o--"], ["  ____  ", "==(##o--"]],
        fly_utf8=[["  ⌄⌄⌄⌄  ", "≈≈(▓▓●──"], ["  ⁀⁀⁀⁀  ", "≈≈(▓▓●──"]],
        fly_paint=["  KKKK  ", "kkkkkwyy"],
        perch=[["  (o--", "  ))  ", " (##) ", "  ||  "], ["  (o-_", "  ))  ", " (##) ", "  ||  "]],
        perch_utf8=[["  (●──", "  ))  ", " (▓▓) ", "  ││  "], ["  (●─_", "  ))  ", " (▓▓) ", "  ││  "]],
        perch_paint=["  wKyy", "  kk  ", " kkkk ", "  yy  "],
        calls=("*graaak*", "~gow~"),
        perches_on=frozenset({GROUND, WIRE}),
        speed=9.0,
        stay=(15.0, 40.0),
        chattiness=0.04,
    ),
    Species(
        name="bittern",
        maori="matuku-hūrepo",
        english="bittern",
        color="brown",
        fly=[["  \\\\\\\\  ", "==(##o--"], ["  ____  ", "==(##o--"]],
        fly_utf8=[["  ⌄⌄⌄⌄  ", "≈≈(▓▓●──"], ["  ⁀⁀⁀⁀  ", "≈≈(▓▓●──"]],
        fly_paint=["  nnnn  ", "nnbbbnyy"],
        # Bill to the sky, pretending to be a reed.
        perch=[["   ^ ", "  (o)", " (##)"], ["   ^ ", "  (-)", " (##)"]],
        perch_utf8=[["   ʌ ", "  (●)", " (▒▒)"], ["   ʌ ", "  (‐)", " (▒▒)"]],
        perch_paint=["   y ", "  nKn", " nbbn"],
        calls=("*BOOM*", "*BOOOM*", "*oo-BOOM*"),
        perches_on=frozenset({GROUND}),
        speed=8.0,
        stay=(20.0, 60.0),
        chattiness=0.08,
        active=frozenset({DUSK, NIGHT, DAWN}),
    ),
    # ---- alpine ----
    Species(
        name="kea",
        maori="kea",
        color="olive",
        fly=PARROT_FLY,
        fly_utf8=PARROT_FLY_U,
        fly_paint=["  ooo  ", "lllllKk"],
        perch=PARROT_PERCH,
        perch_utf8=PARROT_PERCH_U,
        perch_paint=["  lKk ", "olllll", "  KK  "],
        calls=("~keee-aa~", "*steals something*", "*nibbles a boot*", "~kee-aa!~"),
        perches_on=frozenset({ROCK, GROUND, TREE}),
        speed=13.0,
        chattiness=0.2,
        flock=(1, 3),
        hop_chance=0.4,
        timid=False,
        bossiness=4,
    ),
    Species(
        name="rock wren",
        maori="pīwauwau",
        english="rock wren",
        color="olive",
        fly=[["v>"], ["~>"]],
        fly_utf8=[["⌄>"], ["⁀>"]],
        fly_paint=["ly"],
        # It bobs up and down on its rock.
        perch=[[" o>", "(_)"], ["   ", "(o>"]],
        perch_utf8=[[" ●>", "(_)"], ["   ", "(●>"]],
        perch_paint=[" ly", "lly"],
        calls=("~zipt~", "*bob bob*", "~sip~"),
        perches_on=frozenset({ROCK}),
        speed=12.0,
        stay=(4.0, 12.0),
        chattiness=0.1,
        hop_chance=0.6,
    ),
    Species(
        name="pipit",
        maori="pīhoihoi",
        english="pipit",
        color="brown",
        fly=SONG_FLY,
        fly_utf8=SONG_FLY_U,
        fly_paint=[" nn ", "nnKk"],
        perch=SONG_PERCH,
        perch_utf8=SONG_PERCH_U,
        perch_paint=["  nKk", "nnbbb"],
        calls=("~tseep~", "~pi-pit~", "*tail wag*"),
        perches_on=frozenset({GROUND, ROCK}),
        speed=15.0,
        stay=(5.0, 15.0),
        chattiness=0.12,
        hop_chance=0.4,
    ),
    # ---- out at night ----
    Species(
        name="pekapeka",  # long-tailed bat: not a bird, but it'd be rude to leave it out
        maori="pekapeka",
        english="long-tailed bat",
        color="brown",
        fly=[[" /\\o/\\ "], ["\\_/o\\_/"]],
        fly_utf8=[[" ╱╲●╱╲ "], ["╲_╱●╲_╱"]],
        fly_paint=["nnnKnnn"],
        perch=[["(o)"]],  # never lands
        calls=("*click click*", "~eek~", "*flutter*"),
        perches_on=frozenset(),
        speed=16.0,
        chattiness=0.15,
        flock=(1, 3),
        timid=False,
        active=NIGHTTIME,
        loops=(2, 4),
        flutter=2.2,
    ),
    Species(
        name="kakapo",
        maori="kākāpō",
        color="leaf",
        fly=[[" ,--, ", "(o'o)>", "(%%%%)", " /  \\ "], [" ,--, ", "(o'o)>", "(%%%%)", "  ||  "]],
        fly_utf8=[[" ,--, ", "(●'●)>", "(▒▒▒▒)", " ╱  ╲ "], [" ,--, ", "(●'●)>", "(▒▒▒▒)", "  ││  "]],
        fly_paint=[" llll ", "bKkKbk", "lGGGGl", " kkkk "],
        # The second pose is booming: chest puffed right out.
        perch=[[" ,--, ", "(o'o)>", "(%%%%)", " /  \\ "], [" ,--, ", "(o'o)>", "(@@@@)", " /  \\ "]],
        perch_utf8=[[" ,--, ", "(●'●)>", "(▒▒▒▒)", " ╱  ╲ "], [" ,--, ", "(●'●)>", "(▓▓▓▓)", " ╱  ╲ "]],
        perch_paint=[" llll ", "bKkKbk", "lGGGGl", " kkkk "],
        calls=("*BOOM*", "*ching*", "~skraark~", "*boom boom*"),
        perches_on=frozenset({GROUND, ROCK}),
        speed=2.5,
        stay=(20.0, 60.0),
        chattiness=0.12,
        flightless=True,
        timid=False,
        active=NIGHTTIME,
    ),
    Species(
        name="titi",  # sooty shearwater, back from the sea to its burrow
        maori="tītī",
        english="sooty shearwater",
        color="brown",
        fly=[["\\__  __/", "   =o>  "], ["__    __", "  \\=o>/ "]],
        fly_utf8=[["╲__  __╱", "   ≈●>  "], ["__    __", "  ╲≈●>╱ "]],
        fly_paint=["nnn  nnn", "  nnnkn "],
        perch=SEABIRD_PERCH,
        perch_utf8=SEABIRD_PERCH_U,
        perch_paint=["  nKk", "nnnnn"],
        calls=("~coo-roo-ah~", "*cackle*", "~kua kua~"),
        perches_on=frozenset({GROUND, ROCK}),
        speed=18.0,
        stay=(15.0, 40.0),
        chattiness=0.2,
        flock=(2, 6),
        active=NIGHTTIME,
    ),
    Species(
        name="pateke",  # brown teal: a little duck that feeds at night
        maori="pāteke",
        english="brown teal",
        color="brown",
        fly=[["  \\\\  ", "~~(.)>", "  //  "], ["      ", "~~(.)>", "      "]],
        fly_utf8=[["  ⌄⌄  ", "≈≈(•)>", "  ⁀⁀  "], ["      ", "≈≈(•)>", "      "]],
        fly_paint=["  nn  ", "nnnwnK", "  nn  "],
        perch=[["__(.)>", "\\___) "], ["__(.)=", "\\___) "]],
        perch_utf8=[["__(•)>", "╲___) "], ["__(•)=", "╲___) "]],
        perch_paint=["nnnwnK", "nnGnn "],
        calls=("*wheep*", "~queck~", "*dabble*"),
        perches_on=frozenset({WATER}),
        speed=12.0,
        stay=(15.0, 45.0),
        chattiness=0.08,
        flock=(2, 4),
        active=NIGHTTIME,
        landing_call="*splash*",
    ),
    Species(
        name="puweto",  # spotless crake: a shy, dark reed-dweller
        maori="pūweto",
        english="spotless crake",
        color="navy",
        fly=[["  (o>", "\\(__)"], ["  (o>", "/(__)"]],
        fly_utf8=[["  (•>", "╲(__)"], ["  (•>", "╱(__)"]],
        fly_paint=["  KrK", "KNNNN"],
        perch=[["  (o>", "\\(__)"], ["  (->", "\\(__)"]],
        perch_utf8=[["  (•>", "╲(__)"], ["  (‐>", "╲(__)"]],
        perch_paint=["  KrK", "KNNNN"],
        calls=("*purr*", "~pit-pit~", "*krrr*"),
        perches_on=frozenset({GROUND}),
        speed=4.0,
        stay=(10.0, 30.0),
        chattiness=0.12,
        flightless=True,
        active=NIGHTTIME,
    ),
    Species(
        name="oi",  # grey-faced petrel, home to its burrow after dark
        maori="ōi",
        english="grey-faced petrel",
        color="dark",
        fly=[["\\__  __/", "   =o>  "], ["__    __", "  \\=o>/ "]],
        fly_utf8=[["╲__  __╱", "   ≈●>  "], ["__    __", "  ╲≈●>╱ "]],
        fly_paint=["KKK  KKK", "  KKkKK "],
        perch=SEABIRD_PERCH,
        perch_utf8=SEABIRD_PERCH_U,
        perch_paint=["  kKK", "KKKKK"],
        calls=("~o-i~", "*wheeze*", "~ooo-ee~"),
        perches_on=frozenset({GROUND, ROCK}),
        speed=17.0,
        stay=(15.0, 40.0),
        chattiness=0.18,
        flock=(1, 4),
        active=NIGHTTIME,
    ),
    Species(
        name="roroa",  # great spotted kiwi, of the high country
        maori="roroa",
        english="great spotted kiwi",
        color="grey",
        fly=[[" .--.    ", "(%%%%)o__", " /  \\    "], [" .--.    ", "(%%%%)o__", "  ||     "]],
        fly_utf8=[[" .--.    ", "(▒▒▒▒)●__", " ╱  ╲    "], [" .--.    ", "(▒▒▒▒)●__", "  ││     "]],
        fly_paint=[" kkkk    ", "kkkkkkKss", " kkkk    "],
        perch=[[" .--.    ", "(%%%%)o__", " /  \\    "], [" .--.    ", "(%%%%)o  ", " /  \\ \\_ "]],
        perch_utf8=[[" .--.    ", "(▒▒▒▒)●__", " ╱  ╲    "], [" .--.    ", "(▒▒▒▒)●  ", " ╱  ╲ ╲_ "]],
        perch_paint=[" kkkk    ", "kkkkkkKss", " kkkk ss "],
        calls=("~kee-wee~", "*snuffle*", "~ki-wi~"),
        perches_on=frozenset({GROUND}),
        speed=3.5,
        stay=(15.0, 40.0),
        chattiness=0.1,
        flightless=True,
        active=NIGHTTIME,
    ),
    Species(
        name="little owl",
        english="little owl",
        color="brown",
        fly=[["\\(o,o)/"], ["_(o,o)_"]],
        fly_utf8=[["╲(●,●)╱"], ["_(●,●)_"]],
        fly_paint=["nnyKynn"],
        perch=[["(o,o)", "(_v_)"], ["(-,o)", "(_v_)"]],
        perch_utf8=[["(●,●)", "(_v_)"], ["(‐,●)", "(_v_)"]],
        perch_paint=["nyKyn", "nbbbn"],
        calls=("~kiew~", "*yelp*", "~kee-ew~"),
        perches_on=frozenset({TREE, WIRE, GROUND}),
        speed=12.0,
        stay=(10.0, 40.0),
        chattiness=0.12,
        timid=False,
        active=NIGHTTIME,
    ),
]

_BY_NAME = {s.name: s for s in CATALOGUE}


def by_name(name: str) -> Species | None:
    return _BY_NAME.get(name)
