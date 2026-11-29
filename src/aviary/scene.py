"""The backdrop: sky, sun, drifting clouds, hills, trees, a power line, a pond.

The static parts are drawn once into `background` when the scene is built
(and rebuilt when the terminal is resized). Clouds and water ripple, so they
are drawn every frame by draw_animated().

While drawing, the scene records perches: the spots birds can land on.
"""

import math
import random
from dataclasses import dataclass
from typing import Any

from .canvas import Canvas
from .palette import color
from .species import GROUND, TREE, WATER, WIRE


@dataclass(eq=False)
class Perch:
    """A cell a bird can stand on. The bird is drawn in the rows above it."""

    x: int
    y: int
    kind: str  # TREE, WIRE, WATER or GROUND
    group: str  # perches on the same tree share a group, e.g. "tree0"
    occupant: Any = None


@dataclass(frozen=True)
class Glyphs:
    """The characters the scenery is drawn with. Swap these around to restyle it.

    Strings with several characters are picked from at random (leaves, grass)
    or cycled through (water).
    """

    leaves: str
    trunk: str
    roots: str
    branch: str
    pole: str
    crossbar: str
    wire: str
    grass: str
    water: str
    sun: list[str]
    cloud: list[str]


ASCII = Glyphs(
    leaves="@&%#@",
    trunk="||",
    roots="/||\\",
    branch="_",
    pole="|",
    crossbar="-+-",
    wire="-",
    grass=",.'\";,",
    water="~-~~ ",
    sun=[" \\ | / ", "-- O --", " / | \\ "],
    cloud=["   .--.    ", " .(    ).  ", "(___.__)__)"],
)
UTF8 = Glyphs(
    leaves="♣♠♣▒♣",
    trunk="┃┃",
    roots="╱┃┃╲",
    branch="━",
    pole="│",
    crossbar="─┼─",
    wire="─",
    grass="ʷ,'\"ʷ˙",
    water="≈∼≈≈ ",
    sun=[" ╲ │ ╱ ", "─  ☼  ─", " ╱ │ ╲ "],
    cloud=["   .--.    ", " .(    ).  ", "(___.__)__)"],
)
HILL_BLOCKS = "▁▂▃▄▅▆▇█"

# Minimum gap between perches so two perched birds never overlap.
PERCH_GAP_X, PERCH_GAP_Y = 6, 3


class Scene:
    def __init__(self, width: int, height: int, utf8: bool, rng: random.Random) -> None:
        self.width = width
        self.height = height
        self.utf8 = utf8
        self.rng = rng
        self.glyphs = UTF8 if utf8 else ASCII
        self.background = Canvas(width, height)
        self.perches: list[Perch] = []
        self.ground_y = height - 1
        self.horizon_y = max(1, int(height * 0.6))
        self.pond: tuple[int, int] | None = None  # (x0, x1) of the water, if there is a pond
        self.tree_xs: list[int] = []  # trunk centre of each tree
        self.clouds = [
            (rng.uniform(0, width), rng.randint(1, max(1, self.horizon_y // 3)), rng.uniform(0.3, 0.9))
            for _ in range(max(1, width // 50))
        ]
        self._build()

    # ---- building -------------------------------------------------------

    def _build(self) -> None:
        self._draw_sun()
        self._draw_hills()
        self._draw_ground()
        if self.width >= 60 and self.height >= 12:
            self._draw_pond()
        if self.width >= 30 and self.height >= 10:
            self._draw_wire()
        self.tree_xs = self._tree_positions()
        for i, cx in enumerate(self.tree_xs):
            self._draw_tree(cx, f"tree{i}")
        self._settle_perches()

    def _draw_sun(self) -> None:
        sun = self.glyphs.sun
        self.background.sprite(self.width - len(sun[0]) - 3, 1, sun, color("gold"))

    def _draw_hills(self) -> None:
        phase1, phase2 = self.rng.uniform(0, 6), self.rng.uniform(0, 6)
        amp = max(1.0, self.height * 0.12)

        def top(x: int) -> float:
            wave = 0.6 * math.sin(x / 17 + phase1) + 0.4 * math.sin(x / 9 + phase2)
            return self.horizon_y - amp * (0.5 + 0.5 * wave)

        c = color("green")
        for x in range(self.width):
            y = top(x)
            row = min(self.ground_y - 1, math.floor(y))
            left, right = top(x - 1), top(x + 1)
            # On steep bits, fill down to the lower neighbour so the ridge has no gaps.
            lowest = min(self.ground_y - 1, math.floor(max(left, right)))
            if self.utf8:
                # A fractional block on top makes a smooth ridge line.
                frac = 1 - (y - math.floor(y))
                self.background.put(x, row, HILL_BLOCKS[min(7, int(frac * 8))], c)
                for r in range(row + 1, lowest):
                    self.background.put(x, r, "█", c)
            else:
                ch = "/" if right < y - 0.3 else "\\" if left < y - 0.3 else "_"
                for r in range(row, max(row + 1, lowest)):
                    self.background.put(x, r, ch, c)

    def _draw_ground(self) -> None:
        grass = self.glyphs.grass
        c = color("green")
        for x in range(self.width):
            self.background.put(x, self.ground_y, self.rng.choice(grass), c)
        for x in range(2, self.width - 2, 9):
            self._add_perch(x + self.rng.randint(0, 3), self.ground_y, GROUND, "ground")

    def _draw_pond(self) -> None:
        width = max(12, min(30, self.width // 5))
        x0 = self.rng.randint(1, max(1, self.width // 6))
        x1 = x0 + width
        self.pond = (x0, x1)
        self.draw_water(self.background, 0.0)
        for x in range(x0 + 4, x1 - 2, 7):
            self._add_perch(x, self.ground_y - 1, WATER, "pond")

    def draw_water(self, canvas: Canvas, t: float) -> None:
        if self.pond is None:
            return
        x0, x1 = self.pond
        water = self.glyphs.water
        c = color("cyan")
        shift = int(t * 2)
        for dy, y in enumerate((self.ground_y - 2, self.ground_y - 1)):
            inset = 1 - dy  # top row is a touch narrower: reads as a bank
            canvas.put(x0 + inset - 1, y, "(", color("brown"))
            canvas.put(x1 - inset, y, ")", color("brown"))
            for x in range(x0 + inset, x1 - inset):
                canvas.put(x, y, water[(x + shift + dy * 2) % len(water)], c)

    def _draw_wire(self) -> None:
        span = max(20, int(self.width * 0.45))
        x1 = self.rng.randint(self.width // 4, max(self.width // 4, self.width - span - 3))
        x2 = min(self.width - 2, x1 + span)
        top = max(2, int(self.height * 0.3))
        sag = max(1, span // 18)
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

    def _tree_positions(self) -> list[int]:
        if self.width < 20 or self.height < 8:
            return []
        # Trees grow on dry land: to the right of the pond, clear of its bank and their own roots.
        start = self.pond[1] + 4 if self.pond else 0
        land = self.width - start
        count = max(1, min(5, land // 30))
        slot = land / count
        return [
            max(start, int(start + slot * (i + 0.5) + self.rng.uniform(-slot / 6, slot / 6)))
            for i in range(count)
        ]

    def _draw_tree(self, cx: int, group: str) -> None:
        g = self.glyphs
        height = max(5, int(self.height * self.rng.uniform(0.38, 0.52)))
        top = max(2, self.ground_y - height)
        canopy_h = max(3, min(11, int(height * 0.6)))
        # Terminal cells are about twice as tall as wide, so ~2x reads as round.
        rx = max(4.0, canopy_h * self.rng.uniform(0.95, 1.25))
        ry = canopy_h / 2
        cy = top + ry
        leaf = color("leaf")

        # Trunk first, so leaves cover its top.
        trunk_x = cx - len(g.trunk) // 2
        for y in range(int(cy), self.ground_y):
            self.background.text(trunk_x, y, g.trunk, color("brown"))
        self.background.text(trunk_x - 1, self.ground_y - 1, g.roots, color("brown"))

        # Canopy: a slightly ragged ellipse. Remember each column's top for perches,
        # and how far the leaves reach on each row for the branches.
        tops: dict[int, int] = {}
        reach: dict[int, list[int]] = {}
        for y in range(top, int(cy + ry)):
            for x in range(int(cx - rx), int(cx + rx) + 1):
                d = ((x - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2
                if d <= 1 - self.rng.uniform(0, 0.25) * (d > 0.6):
                    self.background.put(x, y, self.rng.choice(g.leaves), leaf)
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
                if self.background.chars[branch_y][x] == " " if 0 <= x < self.width else False:
                    self.background.put(x, branch_y, g.branch, color("brown"))
            self._add_perch(edge + side * length, branch_y, TREE, group)

    def _add_perch(self, x: int, y: int, kind: str, group: str) -> None:
        if 0 <= x < self.width and 1 <= y < self.height:
            self.perches.append(Perch(x, y, kind, group))

    def _settle_perches(self) -> None:
        """Drop perches that got drawn over, or are crowded by an earlier one."""
        kept: list[Perch] = []
        for p in self.perches:
            if self.background.chars[p.y][p.x] == " ":
                continue
            if p.kind != TREE and self._covered_by_tree(p):
                continue
            if p.kind == GROUND and self.pond and self.pond[0] - 3 <= p.x <= self.pond[1] + 3:
                continue
            if any(abs(p.x - q.x) < PERCH_GAP_X and abs(p.y - q.y) < PERCH_GAP_Y for q in kept):
                continue
            kept.append(p)
        self.perches = kept

    def _covered_by_tree(self, p: Perch) -> bool:
        """True if a tree was drawn over this perch, or over where its bird would sit."""
        leaves = set(self.glyphs.leaves) | set(self.glyphs.trunk) | set(self.glyphs.branch)
        cells = [(p.x + dx, p.y + dy) for dx in range(-2, 3) for dy in (-1, 0)]
        return any(
            0 <= x < self.width and 0 <= y < self.height and self.background.chars[y][x] in leaves
            for x, y in cells
        )

    # ---- per frame ------------------------------------------------------

    def draw_animated(self, canvas: Canvas, t: float) -> None:
        """Draw the moving parts of the scenery onto a canvas holding the background."""
        cloud = self.glyphs.cloud
        cw = len(cloud[0])
        for x0, y, speed in self.clouds:
            x = int((x0 + t * speed) % (self.width + cw)) - cw
            for dy, line in enumerate(cloud):
                for dx, ch in enumerate(line):
                    cx, cy = x + dx, y + dy
                    in_sky = 0 <= cx < self.width and 0 <= cy < self.height
                    if ch != " " and in_sky and self.background.chars[cy][cx] == " ":
                        canvas.put(cx, cy, ch, color("white"))
        self.draw_water(canvas, t)

    def free_perches(self, kinds: frozenset[str]) -> list[Perch]:
        return [p for p in self.perches if p.kind in kinds and p.occupant is None]
