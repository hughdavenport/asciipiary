"""A grid of characters, colour ids and background colour ids that everything draws into.

Nothing in here knows about curses: the app copies a finished Canvas to the
screen once per frame. That keeps drawing testable without a terminal.
"""

from collections.abc import Sequence


class Canvas:
    def __init__(self, width: int, height: int) -> None:
        self.width = width
        self.height = height
        self.chars = [[" "] * width for _ in range(height)]
        self.colors = [[0] * width for _ in range(height)]
        self.bgs = [[0] * width for _ in range(height)]  # 0 is the terminal's own background

    def put(self, x: int, y: int, ch: str, color: int = 0) -> None:
        """Set one cell. Anything off the edge is silently dropped.

        Drawing over a solid block ("█") keeps the block's colour as the background, so a
        snowflake or bird in front of a mountain has rock round it rather than a hole.
        """
        if 0 <= x < self.width and 0 <= y < self.height:
            if self.chars[y][x] == "█" and ch != "█" and not self.bgs[y][x]:
                self.bgs[y][x] = self.colors[y][x]
            self.chars[y][x] = ch
            self.colors[y][x] = color

    def put_bg(self, x: int, y: int, bg: int) -> None:
        """Set one cell's background colour, leaving what's drawn there alone."""
        if 0 <= x < self.width and 0 <= y < self.height:
            self.bgs[y][x] = bg

    def bg_at(self, x: int, y: int) -> int:
        return self.bgs[y][x]

    def text(self, x: int, y: int, s: str, color: int = 0) -> None:
        """Write a string, spaces included."""
        for i, ch in enumerate(s):
            self.put(x + i, y, ch, color)

    def sprite(
        self,
        x: int,
        y: int,
        rows: Sequence[str],
        color: int = 0,
        colors: Sequence[Sequence[int]] | None = None,
    ) -> None:
        """Draw a multi-row sprite with (x, y) as its top-left. Spaces are see-through.

        `colors`, if given, has a colour for each cell and overrides `color`.
        """
        for dy, line in enumerate(rows):
            for dx, ch in enumerate(line):
                if ch != " ":
                    c = colors[dy][dx] if colors and dy < len(colors) and dx < len(colors[dy]) else color
                    self.put(x + dx, y + dy, ch, c)

    def blit(self, other: "Canvas") -> None:
        """Copy another canvas of the same size over this one."""
        self.chars = [row[:] for row in other.chars]
        self.colors = [row[:] for row in other.colors]
        self.bgs = [row[:] for row in other.bgs]

    def row(self, y: int) -> str:
        return "".join(self.chars[y])

    def color_at(self, x: int, y: int) -> int:
        return self.colors[y][x]

    def runs(self, y: int) -> list[tuple[int, str, int, int]]:
        """Split a row into (x, text, color, bg) runs, so the screen can be painted in few calls."""
        out: list[tuple[int, str, int, int]] = []
        chars, colors, bgs = self.chars[y], self.colors[y], self.bgs[y]
        start = 0
        for x in range(1, self.width + 1):
            if x == self.width or colors[x] != colors[start] or bgs[x] != bgs[start]:
                out.append((start, "".join(chars[start:x]), colors[start], bgs[start]))
                start = x
        return out
