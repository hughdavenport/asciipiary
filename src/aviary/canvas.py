"""A grid of characters and colour ids that everything draws into.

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

    def put(self, x: int, y: int, ch: str, color: int = 0) -> None:
        """Set one cell. Anything off the edge is silently dropped."""
        if 0 <= x < self.width and 0 <= y < self.height:
            self.chars[y][x] = ch
            self.colors[y][x] = color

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

    def row(self, y: int) -> str:
        return "".join(self.chars[y])

    def color_at(self, x: int, y: int) -> int:
        return self.colors[y][x]

    def runs(self, y: int) -> list[tuple[int, str, int]]:
        """Split a row into (x, text, color) runs, so the screen can be painted in few calls."""
        out: list[tuple[int, str, int]] = []
        chars, colors = self.chars[y], self.colors[y]
        start = 0
        for x in range(1, self.width + 1):
            if x == self.width or colors[x] != colors[start]:
                out.append((start, "".join(chars[start:x]), colors[start]))
                start = x
        return out
