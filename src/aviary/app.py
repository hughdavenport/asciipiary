"""Keys, the help window, the status line, and the curses loop.

Aviary holds all the state and renders to a Canvas, so it can be tested
without a terminal. run() is the thin curses layer around it.
"""

import curses
import random
import time

from .canvas import Canvas
from .palette import PALETTE, color
from .scene import Scene
from .species import CATALOGUE, by_key
from .world import World

ESC = 27
SPEEDS = [0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 4.0]

# (keys as shown, what they do). Species keys are added from the catalogue.
CONTROLS = [
    ("r", "a random bird"),
    ("space", "clap! scare everyone off"),
    ("c", "chorus: everyone sings"),
    ("x", "clear the sky"),
    ("m", "mute/show calls"),
    ("u", "ASCII / UTF-8"),
    ("+ -", "faster / slower"),
    ("p", "pause"),
    ("? F1", "this help (Esc closes)"),
    ("q", "quit"),
]
RESERVED_KEYS = frozenset("rcxmup+-=q? ")


class Aviary:
    def __init__(
        self,
        width: int,
        height: int,
        seed: int | None = None,
        utf8: bool = False,
        autospawn: bool = True,
        max_birds: int = 20,
        show_calls: bool = True,
    ) -> None:
        self.seed = seed if seed is not None else random.randrange(1 << 30)
        self.rng = random.Random(self.seed)
        self.utf8 = utf8
        self.width, self.height = width, height
        self.paused = False
        self.show_help = False
        self.speed_index = SPEEDS.index(1.0)
        self.world = World(
            self._make_scene(), rng=self.rng, autospawn=autospawn, max_birds=max_birds, utf8=utf8
        )
        self.world.show_calls = show_calls

    @property
    def speed(self) -> float:
        return SPEEDS[self.speed_index]

    def _make_scene(self) -> Scene:
        # The same seed always lays out the same scene for a given size, so
        # switching charsets keeps every perch where it was.
        rows = max(1, self.height - 1)  # bottom row is the status line
        return Scene(self.width, rows, utf8=self.utf8, rng=random.Random(self.seed))

    def resize(self, width: int, height: int) -> None:
        self.width, self.height = width, height
        self.world.set_scene(self._make_scene())

    def handle_key(self, key: int) -> bool:
        """React to a key press. Returns False when it's time to quit."""
        if key in (ord("?"), curses.KEY_F1):
            self.show_help = not self.show_help
            return True
        if key == ESC:
            self.show_help = False
            return True
        if not 0 <= key < 256:
            return True
        ch = chr(key)
        world = self.world
        if ch == "q":
            return False
        elif ch == "p":
            self.paused = not self.paused
        elif ch in "+=":
            self.speed_index = min(len(SPEEDS) - 1, self.speed_index + 1)
        elif ch == "-":
            self.speed_index = max(0, self.speed_index - 1)
        elif ch == " ":
            world.startle()
        elif ch == "c":
            world.chorus()
        elif ch == "x":
            world.clear()
        elif ch == "m":
            world.show_calls = not world.show_calls
        elif ch == "r":
            world.spawn_random()
        elif ch == "u":
            self.utf8 = not self.utf8
            world.utf8 = self.utf8
            world.set_scene(self._make_scene())
        elif species := by_key(ch):
            world.spawn(species)
        return True

    def tick(self, dt: float) -> None:
        if not self.paused:
            self.world.update(dt * self.speed)

    def render(self) -> tuple[Canvas, str]:
        """The picture, and the status line to go under it."""
        scene = self.world.scene
        canvas = Canvas(scene.width, scene.height)
        canvas.blit(scene.background)
        scene.draw_animated(canvas, self.world.t)
        self.world.draw(canvas)
        if self.show_help:
            draw_help(canvas, self.utf8)
        return canvas, self.status()

    def status(self) -> str:
        n = len(self.world.birds)
        sep = " · " if self.utf8 else " | "
        parts = ["aviary", f"{n} bird{'' if n == 1 else 's'}"]
        if self.speed != 1.0:
            parts.append(f"speed x{self.speed:g}")
        if not self.world.show_calls:
            parts.append("muted")
        if self.paused:
            parts.append("PAUSED")
        parts.append("? help")
        return (" " + sep.join(parts))[: self.width - 1]


def help_lines() -> list[str]:
    lines = ["Birds:"]
    for s in CATALOGUE:
        lines.append(f"  [{s.key}] {s.name}" + ("  (a flock)" if s.flock[1] > 1 else ""))
    lines += ["", "Everything else:"]
    lines += [f"  {keys:<6} {what}" for keys, what in CONTROLS]
    return lines


def draw_help(canvas: Canvas, utf8: bool) -> None:
    """A box in the middle of the screen. Clipped (but harmless) on tiny terminals."""
    lines = help_lines()
    inner = max(len(line) for line in lines) + 2
    w, h = inner + 2, len(lines) + 2
    x0, y0 = max(0, (canvas.width - w) // 2), max(0, (canvas.height - h) // 2)
    tl, tr, bl, br, hz, vt = "┌┐└┘─│" if utf8 else "++++-|"
    border, text = color("white"), color("default")
    title = " aviary keys "
    top = tl + title.center(inner, hz) + tr
    canvas.text(x0, y0, top, border)
    for i, line in enumerate(lines, start=1):
        canvas.text(x0, y0 + i, vt, border)
        canvas.text(x0 + 1, y0 + i, (" " + line).ljust(inner), text)
        canvas.text(x0 + w - 1, y0 + i, vt, border)
    canvas.text(x0, y0 + h - 1, bl + hz * inner + br, border)


# ---- curses ------------------------------------------------------------------


def _init_colors() -> list[int]:
    """Curses attributes for each palette entry, by colour id."""
    attrs = [0] * len(PALETTE)
    if not curses.has_colors():
        return attrs
    curses.start_color()
    try:
        curses.use_default_colors()
        background = -1
    except curses.error:
        background = curses.COLOR_BLACK
    for i, (fg, bold) in enumerate(PALETTE.values()):
        if i == 0:
            continue
        curses.init_pair(i, fg if fg >= 0 else curses.COLOR_WHITE, background)
        attrs[i] = curses.color_pair(i) | (curses.A_BOLD if bold else 0)
    return attrs


def _paint(screen: "curses.window", canvas: Canvas, status: str, attrs: list[int]) -> None:
    for y in range(canvas.height):
        for x, text, c in canvas.runs(y):
            try:
                screen.addstr(y, x, text, attrs[c])
            except curses.error:
                pass  # writing the bottom-right cell always "fails"; the text is drawn anyway
    try:
        screen.addstr(canvas.height, 0, status.ljust(canvas.width - 1), curses.A_REVERSE)
    except curses.error:
        pass


def run(screen: "curses.window", /, fps: float, **options: object) -> None:
    curses.curs_set(0)
    screen.keypad(True)
    screen.timeout(int(1000 / fps))
    attrs = _init_colors()
    height, width = screen.getmaxyx()
    app = Aviary(width, height, **options)  # type: ignore[arg-type]
    last = time.monotonic()
    while True:
        key = screen.getch()
        if key == curses.KEY_RESIZE or screen.getmaxyx() != (app.height, app.width):
            height, width = screen.getmaxyx()
            app.resize(width, height)
            screen.erase()
        elif key != -1 and not app.handle_key(key):
            return
        now = time.monotonic()
        app.tick(now - last)
        last = now
        _paint(screen, *app.render(), attrs)
        screen.refresh()
