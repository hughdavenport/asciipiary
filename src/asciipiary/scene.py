"""The landscape, built from pieces: hills, ground, water, trees, rocks, ...

A Habitat (see habitats.py) is a recipe that calls these pieces. The static
landscape is drawn once into `background` (and again when the terminal is
resized). Water ripples, so it is repainted every frame by draw_animated(),
but only in cells that are still water: rocks, posts and roots drawn on top
of water stay put.

The sky (sun, moon, stars) is in sky.py, and clouds are in weather.py.

While drawing, pieces record perches: the spots bees can land on.
"""

import math
import random
from dataclasses import dataclass
from typing import Any

from .canvas import Canvas
from .habitats import HABITATS, Habitat
from .palette import color
from .species import FLOWER, GROUND, HIVE, ROCK, TREE, WATER, WIRE


@dataclass(eq=False)
class Perch:
    """A cell a bee can stand on. The bee is drawn in the rows above it."""

    x: int
    y: int
    kind: str  # TREE, WIRE, WATER, GROUND, ROCK, FLOWER or HIVE
    group: str  # perches on the same tree share a group, e.g. "tree0"
    occupant: Any = None


@dataclass
class Water:
    rows: list[tuple[int, int, int]]  # (y, x0, x1) for each row of water; x1 is exclusive
    sea: bool = False  # rolling waves and foam at the shoreline, instead of ripples


@dataclass(frozen=True)
class Glyphs:
    """The characters the scenery is drawn with. Swap these around to restyle it.

    Strings with several characters are picked from at random (leaves, grass)
    or cycled through (water, sea, foam).
    """

    leaves: str
    flower: str
    bloom: str  # wildflower heads
    stem: str
    hive: list[str]  # a beehive, roof first, all rows the same width
    trunk: str
    roots: str
    branch: str
    cone: str  # left and right edges of a cone-shaped tree
    fern: list[str]
    pole: str
    crossbar: str
    wire: str
    post: str
    reed: str
    reed_head: str
    rock: str  # left edge, fill, right edge, top fill
    grass: str
    sand: str
    litter: str
    tussock: str
    hill_fill: str  # sprinkled sparsely below a ridge
    water: str
    sea: str
    foam: str
    sun: list[str]


ASCII = Glyphs(
    leaves="@&%#@",
    flower="*",
    bloom="*o@",
    stem="|",
    hive=[" _____ ", "[_____]", "|_____|", "|__-__|"],
    trunk="||",
    roots="/||\\",
    branch="_",
    cone="/\\",
    fern=["`-.\\|/.-'", " .-'|'-. ", "    |    "],
    pole="|",
    crossbar="-+-",
    wire="-",
    post="|",
    reed="|",
    reed_head="!",
    rock="/:\\:",
    grass=",.'\";,",
    sand=".,.:.",
    litter=",.`';",
    tussock='"\',"`',
    hill_fill=".'.`",
    water="~-~~ ",
    sea="~^~~-~",
    foam=".oO",
    sun=[" \\ | / ", "-- O --", " / | \\ "],
)
UTF8 = Glyphs(
    leaves="♣♠♣▒♣",
    flower="✿",
    bloom="✿*●",
    stem="│",
    hive=[" ▄▄▄▄▄ ", "┃▒▒▒▒▒┃", "┃▓▓▓▓▓┃", "┃▒▒─▒▒┃"],
    trunk="┃┃",
    roots="╱┃┃╲",
    branch="━",
    cone="◢◣",
    fern=["╲╲ │ ╱╱", " ─╲│╱─ ", "   │   "],
    pole="│",
    crossbar="─┼─",
    wire="─",
    post="┃",
    reed="│",
    reed_head="▮",
    rock="◢█◣▄",
    grass="ʷ,'\"ʷ˙",
    sand="·.∙:·",
    litter="ʷ,˙'˙",
    tussock="ʷ\"ʷ'ʷ",
    hill_fill="·░·",
    water="≈∼≈≈ ",
    sea="≈∽≈≈∼≈",
    foam="·oO",
    sun=[" ╲ │ ╱ ", "─  ☼  ─", " ╱ │ ╲ "],
)
HILL_BLOCKS = "▁▂▃▄▅▆▇█"

# Minimum gap between perches so two perched bees never overlap.
PERCH_GAP_X, PERCH_GAP_Y = 6, 3

# How much of the land below a ridge gets stipple (0 = bare, 1 = solid). Mountains are rockier.
HILL_FILL = 0.3
MOUNTAIN_FILL = 0.45


class Scene:
    def __init__(
        self,
        width: int,
        height: int,
        utf8: bool,
        rng: random.Random,
        habitat: Habitat | None = None,
    ) -> None:
        self.width = width
        self.height = height
        self.utf8 = utf8
        self.rng = rng
        self.habitat = habitat or HABITATS[0]
        self.glyphs = UTF8 if utf8 else ASCII
        self.background = Canvas(width, height)
        self.perches: list[Perch] = []
        self.waters: list[Water] = []
        self.tree_xs: list[int] = []  # trunk centre of each tree
        self.hive_xs: list[int] = []  # centre of each hive
        self.solid: set[tuple[int, int]] = set()  # cells covered by trees, ferns and rocks
        self.glows: list[tuple[int, int]] = []  # glow-worms on the banks, lit at night (see sky.py)
        self.ground_y = height - 1
        self.skyline = [self.ground_y] * width  # for each column, the first row that's land, not sky
        self.horizon_y = max(1, int(height * 0.6))
        # Small terminals get a cut-down version of each scene.
        self.compact = width < 60 or height < 18
        self.tiny = width < 20 or height < 8
        if self.tiny:
            self.ground()
        else:
            self.habitat.build(self)
        self._settle_perches()
        self.glows = [g for g in self.glows if g not in self.solid]  # later trees may cover some

    # ---- pieces for habitats to build with --------------------------------

    def hills(self, color_name: str = "green", height: float = 0.12, fill: str | None = None) -> None:
        """Rolling hills along the horizon. `fill` colours the land below the ridge (default: same)."""
        phase1, phase2 = self.rng.uniform(0, 6), self.rng.uniform(0, 6)
        amp = max(1.0, self.height * height)

        def top(x: int) -> float:
            wave = 0.6 * math.sin(x / 17 + phase1) + 0.4 * math.sin(x / 9 + phase2)
            return self.horizon_y - amp * (0.5 + 0.5 * wave)

        self._ridge(top, color_name, fill or color_name)

    def mountains(self) -> None:
        """Jagged peaks with snow on top."""
        self.horizon_y = max(1, int(self.height * 0.66))
        amp = max(2.0, self.height * 0.4)
        p1, p2 = self.rng.uniform(0, 2), self.rng.uniform(0, 2)
        span1, span2 = self.rng.uniform(22, 34), self.rng.uniform(9, 14)

        def tri(v: float) -> float:  # a sawtooth peak: 0 in the valleys, 1 at the top
            return 1 - abs((v % 2) - 1)

        def top(x: int) -> float:
            return self.horizon_y - amp * (0.65 * tri(x / span1 + p1) + 0.35 * tri(x / span2 + p2))

        self._ridge(
            top,
            "grey",
            "grey",
            snowline=self.horizon_y - amp * 0.62,
            peaks=True,
            density=MOUNTAIN_FILL,
            solid=True,
        )

    def _ridge(
        self,
        top: Any,
        color_name: str,
        fill_name: str,
        snowline: float = -1,
        peaks: bool = False,
        density: float = HILL_FILL,
        solid: bool = False,
    ) -> None:
        """Draw a ridge line from `top` (x -> y), with land below it.

        With `solid` (UTF-8 only), everything from the ridge down to the
        horizon is filled in: mountains rather than hills.
        """
        g, c, fill_c = self.glyphs, color(color_name), color(fill_name)
        # The stipple is a hash of the position, not a draw from self.rng, so ASCII and
        # UTF-8 layouts stay identical even though they fill different cells.
        salt = self.rng.randrange(1 << 20)
        for x in range(self.width):
            y = top(x)
            row = max(0, min(self.ground_y - 1, math.floor(y)))
            left, right = top(x - 1), top(x + 1)
            # On steep bits, fill down to the lower neighbour so the ridge has no gaps.
            lowest = min(self.ground_y - 1, math.floor(max(left, right)))
            ridge_c = color("white") if row <= snowline else c
            self.skyline[x] = min(self.skyline[x], row)
            if self.utf8:
                # A fractional block on top makes a smooth ridge line.
                frac = 1 - (y - math.floor(y))
                self.background.put(x, row, HILL_BLOCKS[min(7, int(frac * 8))], ridge_c)
                bottom = max(lowest, self.horizon_y) if solid else lowest
                for r in range(row + 1, bottom):
                    self.background.put(x, r, "█", color("white") if r <= snowline else c)
                lowest = bottom
            else:
                if peaks and left > y and right > y:
                    ch = "^"
                else:
                    ch = "/" if right < y - 0.3 else "\\" if left < y - 0.3 else "_"
                for r in range(row, max(row + 1, lowest)):
                    self.background.put(x, r, ch, color("white") if r <= snowline else c)
            # A light stipple below the ridge, so hills read as land, not a line.
            for r in range(max(row + 1, lowest), self.ground_y):
                h = (x * 73856093) ^ (r * 19349663) ^ salt
                if h % 1000 < density * 1000:
                    self.background.put(x, r, g.hill_fill[(h // 1000) % len(g.hill_fill)], fill_c)

    def ground(self, chars: str | None = None, color_name: str = "green", every: int = 9) -> None:
        c = color(color_name)
        for x in range(self.width):
            self.background.put(x, self.ground_y, self.rng.choice(chars or self.glyphs.grass), c)
        for x in range(2, self.width - 2, every):
            self._add_perch(x + self.rng.randint(0, 3), self.ground_y, GROUND, "ground")

    def pond(self, x0: int, x1: int) -> None:
        """A small pond with banks, sitting on the grass."""
        if self.height < 8 or x1 - x0 < 6:
            return
        g = self.ground_y
        self._add_water(Water([(g - 2, x0 + 1, x1 - 1), (g - 1, x0, x1)]))
        for y, left, right in ((g - 2, x0, x1 - 1), (g - 1, x0 - 1, x1)):
            self.background.put(left, y, "(", color("brown"))
            self.background.put(right, y, ")", color("brown"))
        for x in range(x0 + 4, x1 - 2, 7):
            self._add_perch(x, g - 1, WATER, "pond")

    tarn = pond  # a mountain pond is still a pond

    def lake(self, x0: int, x1: int, rows: int = 3) -> None:
        """A wide lake. The top row is narrower, for a touch of perspective."""
        if self.height < 8 or x1 - x0 < 8:
            return
        g = self.ground_y
        lines = [(g - rows + i, x0 + max(0, 2 - i) * 2, x1 - max(0, 2 - i) * 2) for i in range(rows)]
        self._add_water(Water(lines))
        for y, left, right in lines:
            self.background.put(left - 1, y, "(", color("brown"))
            self.background.put(right, y, ")", color("brown"))
        for y in {g - 1, g - rows + 1}:
            for x in range(x0 + 5, x1 - 3, 8):
                self._add_perch(x + self.rng.randint(0, 2), y, WATER, "lake")

    def sea(self, shore: int) -> None:
        """Open sea from the shoreline to the right edge, widening towards the viewer."""
        if self.height < 6:
            return
        lines = []
        for y in range(self.horizon_y, self.ground_y):
            x0 = max(0, shore - int((y - self.horizon_y) * 1.6))
            lines.append((y, x0, self.width))
        self._add_water(Water(lines, sea=True))
        for y in (self.ground_y - 1, (self.horizon_y + self.ground_y) // 2):
            x0 = next((start for yy, start, _ in lines if yy == y), shore)
            for x in range(x0 + 5, self.width - 3, 9):
                self._add_perch(x + self.rng.randint(0, 2), y, WATER, "sea")

    def wire(self, x1: int, x2: int) -> None:
        """Two power poles with a sagging wire between them."""
        if self.height < 10 or x2 - x1 < 12:
            return
        top = max(2, int(self.height * 0.3))
        sag = max(1, (x2 - x1) // 18)
        c = color("grey")
        for px in (x1, x2):
            self.background.text(px - 1, top, self.glyphs.crossbar, c)
            for y in range(top + 1, self.ground_y):
                self.background.put(px, y, self.glyphs.pole, color("brown"))
        mid, half = (x1 + x2) / 2, (x2 - x1) / 2
        for x in range(x1 + 2, x2 - 1):
            y = top + round(sag * (1 - ((x - mid) / half) ** 2))
            self.background.put(x, y, self.glyphs.wire, c)
            if (x - x1) % PERCH_GAP_X == 0:
                self._add_perch(x, y, WIRE, "wire")

    def trees(
        self,
        x0: int,
        x1: int,
        count: int | None = None,
        shape: str = "round",
        scale: float = 1.0,
        flowers: str | None = None,
        overlap: bool = False,
    ) -> None:
        """Spread some trees between x0 and x1, keeping their roots out of the water."""
        land = x1 - x0
        if land < 8 or self.height < 8:
            return
        count = count or max(1, min(5, land // 30))
        slot = land / count
        for i in range(count):
            cx = int(x0 + slot * (i + 0.5) + self.rng.uniform(-slot / 6, slot / 6))
            cx = max(x0 + 2, min(x1 - 3, cx))
            if self._wet(cx - 3, cx + 3):
                continue
            if not overlap and any(abs(cx - t) < 12 for t in self.tree_xs):
                continue
            self.tree_xs.append(cx)
            self._tree(cx, f"tree{len(self.tree_xs)}", shape, scale, flowers)

    def _tree(self, cx: int, group: str, shape: str, scale: float, flowers: str | None) -> None:
        g = self.glyphs
        height = max(5, int(self.height * self.rng.uniform(0.38, 0.52) * scale))
        top = max(2, self.ground_y - height)
        leaf = color("leaf")

        if shape == "cone":
            rows = max(3, int(height * 0.7))
            for i in range(rows):
                half = 1 + i * 0.75
                y = top + i
                left, right = round(cx - half), round(cx + half)
                self._solid(left, y, g.cone[0], leaf)
                self._solid(right, y, g.cone[1], leaf)
                for x in range(left + 1, right):
                    self._solid(x, y, self.rng.choice(g.leaves), leaf)
            self._add_perch(cx, top, TREE, group)
            trunk_from = top + rows
        else:
            canopy_h = max(3, min(11, int(height * 0.6)))
            # Terminal cells are about twice as tall as wide, so ~2x reads as round.
            rx = max(4.0, canopy_h * self.rng.uniform(0.95, 1.25))
            ry = canopy_h / 2
            cy = top + ry
            trunk_from = int(cy)
            tops: dict[int, int] = {}
            reach: dict[int, list[int]] = {}
            for y in range(top, int(cy + ry)):
                for x in range(int(cx - rx), int(cx + rx) + 1):
                    d = ((x - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2
                    if d <= 1 - self.rng.uniform(0, 0.25) * (d > 0.6):
                        if flowers and self.rng.random() < 0.18:
                            self._solid(x, y, g.flower, color(flowers))
                        else:
                            self._solid(x, y, self.rng.choice(g.leaves), leaf)
                        tops.setdefault(x, y)
                        reach.setdefault(y, [x, x])[1] = x
            for x in sorted(tops)[1::PERCH_GAP_X]:
                if tops[x] >= 2:
                    self._add_perch(x, tops[x], TREE, group)
            # A branch poking out of the leaves on each side, with a perch at the tip.
            branch_y = int(cy + ry * 0.4)
            left, right = reach.get(branch_y, [cx - 2, cx + 2])
            for side, edge in ((-1, left), (1, right)):
                length = self.rng.randint(3, 5)
                for x in range(cx, edge + side * (length + 1), side):
                    if 0 <= x < self.width and self.background.chars[branch_y][x] == " ":
                        self._solid(x, branch_y, g.branch, color("brown"))
                self._add_perch(edge + side * length, branch_y, TREE, group)

        # The trunk only fills cells the leaves left empty.
        trunk_x = cx - len(g.trunk) // 2
        for y in range(trunk_from, self.ground_y - 1):
            for i, ch in enumerate(g.trunk):
                if self.background.chars[y][trunk_x + i] in (" ", *g.hill_fill):
                    self._solid(trunk_x + i, y, ch, color("brown"))
        for i, ch in enumerate(g.roots):
            self._solid(trunk_x - 1 + i, self.ground_y - 1, ch, color("brown"))

    def fern(self, cx: int) -> None:
        """A tree fern (ponga): a crown of fronds on a thin trunk."""
        if self.height < 10 or self._wet(cx - 2, cx + 2):
            return
        crown = self.glyphs.fern
        tall = self.rng.randint(2, max(2, self.height // 6))
        top = self.ground_y - tall - len(crown)
        left = cx - len(crown[0]) // 2
        for dy, line in enumerate(crown):
            for dx, ch in enumerate(line):
                if ch != " ":
                    self._solid(left + dx, top + dy, ch, color("leaf"))
        for y in range(top + len(crown), self.ground_y):
            self._solid(cx, y, self.glyphs.pole, color("brown"))
        self._add_perch(cx, top, TREE, f"fern{cx}")
        # Titiwai: glow-worms in the damp bank around the fern's foot.
        for x in range(cx - 5, cx + 6):
            for y in (self.ground_y - 1, self.ground_y - 2):
                if 0 <= x < self.width and (x, y) not in self.solid and self.rng.random() < 0.3:
                    self.glows.append((x, y))

    def rock(self, cx: int, width: int, height: int) -> None:
        """A boulder sitting on the ground (or in the shallows)."""
        if self.height < 8:
            return
        rock = self.glyphs.rock
        edge_l, fill, edge_r, top_fill = rock[0], rock[1], rock[2], rock[3]
        base = self.ground_y - 1
        c = color("grey")
        for i in range(height):
            y = base - height + 1 + i
            half = width / 2 * (0.55 + 0.45 * (i + 1) / height)
            left, right = round(cx - half), round(cx + half)
            self._solid(left, y, edge_l, c)
            self._solid(right, y, edge_r, c)
            for x in range(left + 1, right):
                self._solid(x, y, top_fill if i == 0 else fill, c)
        top = base - height + 1
        spots = [cx - 3, cx + 3] if width >= 11 else [cx]
        for x in spots:
            self._add_perch(x, top, ROCK, f"rock{cx}")

    def reeds(self, x0: int, x1: int) -> None:
        """Raupō: a clump of reeds with brown seed heads."""
        if self.height < 10:
            return
        for x in range(max(0, x0), min(self.width, x1)):
            if self.rng.random() < 0.55:
                tall = self.rng.randint(2, 4)
                for i in range(tall):
                    self.background.put(x, self.ground_y - 1 - i, self.glyphs.reed, color("green"))
                self.background.put(x, self.ground_y - 1 - tall, self.glyphs.reed_head, color("brown"))

    def flowers(self, x0: int, x1: int, colors: tuple[str, ...] = ("gold", "white", "pink", "purple")) -> None:
        """A patch of wildflowers on the grass: blooms on short stems, for bees to land on."""
        if self.height < 8:
            return
        g = self.glyphs
        x = max(0, x0) + self.rng.randint(0, 1)
        while x < min(self.width, x1):
            tall = self.rng.randint(1, 3)
            c = color(self.rng.choice(colors))
            bloom = self.rng.choice(g.bloom)
            top = self.ground_y - 1 - tall
            if not self._wet(x, x) and all((x, y) not in self.solid for y in range(top, self.ground_y)):
                for y in range(top + 1, self.ground_y):
                    self.background.put(x, y, g.stem, color("green"))
                self.background.put(x, top, bloom, c)
                self._add_perch(x, top, FLOWER, f"flowers{x0}")
            x += self.rng.randint(2, 4)

    def hive(self, cx: int) -> bool:
        """A beehive standing on the grass: a stack of boxes under a lid, landing spot on top.

        Returns whether there was room for it.
        """
        rows = self.glyphs.hive
        if self.height < 10 or self._wet(cx - 4, cx + 4):
            return False
        top = self.ground_y - len(rows)
        left = cx - len(rows[0]) // 2
        footprint = [(left + dx, top + dy) for dy in range(len(rows)) for dx in range(len(rows[0]))]
        if left < 0 or left + len(rows[0]) > self.width or any(c in self.solid for c in footprint):
            return False  # no room: off the edge, or a tree's in the way
        for dy, line in enumerate(rows):
            c = color("grey") if dy == 0 else color("white" if dy % 2 else "buff")
            for dx, ch in enumerate(line):
                if ch != " ":
                    self._solid(left + dx, top + dy, ch, c)
        self.solid.update(footprint)  # nothing grows in its corners either
        self.hive_xs.append(cx)
        self._add_perch(cx, top, HIVE, f"hive{cx}")
        return True

    def post(self, x: int, height: int) -> None:
        """An old fence post: somewhere for a kingfisher to sit."""
        if self.height < 10:
            return
        top = self.ground_y - height
        for y in range(top, self.ground_y):
            self.background.put(x, y, self.glyphs.post, color("brown"))
        self._add_perch(x, top, WIRE, "posts")

    # ---- helpers ------------------------------------------------------------

    def _add_water(self, water: Water) -> None:
        self.waters.append(water)
        self._paint_water(self.background, water, 0.0, everything=True)

    def _wet(self, x0: int, x1: int) -> bool:
        """Is there water at ground level anywhere between x0 and x1?"""
        return any(
            y >= self.ground_y - 2 and left <= x1 and x0 < right
            for w in self.waters
            for y, left, right in w.rows
        )

    def _add_perch(self, x: int, y: int, kind: str, group: str) -> None:
        if 0 <= x < self.width and 1 <= y < self.height:
            self.perches.append(Perch(x, y, kind, group))

    def _settle_perches(self) -> None:
        """Drop perches that got drawn over, are under water, or are crowded by an earlier one."""
        kept: list[Perch] = []
        for p in self.perches:
            if self.background.chars[p.y][p.x] == " ":
                continue
            if p.kind not in (TREE, ROCK, HIVE) and self._covered(p):
                continue
            if p.kind == GROUND and self._wet(p.x - 3, p.x + 3):
                continue
            if any(abs(p.x - q.x) < PERCH_GAP_X and abs(p.y - q.y) < PERCH_GAP_Y for q in kept):
                continue
            kept.append(p)
        self.perches = kept

    def _solid(self, x: int, y: int, ch: str, c: int) -> None:
        """Draw part of a tree, fern or rock: something a bee can't sit inside."""
        self.background.put(x, y, ch, c)
        self.solid.add((x, y))

    def _covered(self, p: Perch) -> bool:
        """True if a tree or rock was drawn over this perch, or over where its bee would sit."""
        return any((p.x + dx, p.y + dy) in self.solid for dx in range(-2, 3) for dy in (-1, 0))

    # ---- per frame ------------------------------------------------------

    def draw_animated(self, canvas: Canvas, t: float) -> None:
        """Draw the moving parts of the landscape (the water) onto a canvas holding the background."""
        for water in self.waters:
            self._paint_water(canvas, water, t)

    def _paint_water(self, canvas: Canvas, water: Water, t: float, everything: bool = False) -> None:
        g = self.glyphs
        pattern = g.sea if water.sea else g.water
        is_water = set(pattern) | {" "}
        c = color("blue" if water.sea else "cyan")
        for i, (y, x0, x1) in enumerate(water.rows):
            if not 0 <= y < self.height:
                continue
            # Sea rows roll alternately left and right; nearer rows move faster.
            speed = (1 + i * 0.3) * (1 if i % 2 else -1) if water.sea else 2
            shift = int(t * speed)
            for x in range(max(0, x0), min(self.width, x1)):
                if everything or self.background.chars[y][x] in is_water:
                    canvas.put(x, y, pattern[(x + shift + i * 2) % len(pattern)], c)
            if water.sea and 0 <= x0 < self.width:
                canvas.put(x0, y, g.foam[int(t * 3 + i) % len(g.foam)], color("white"))

    def free_perches(self, kinds: frozenset[str]) -> list[Perch]:
        return [p for p in self.perches if p.kind in kinds and p.occupant is None]
