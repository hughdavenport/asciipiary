"""Keys, the help window, the status line, and the curses loop.

Apiary holds all the state and renders to a Canvas, so it can be tested
without a terminal. run() is the thin curses layer around it.
"""

import curses
import random
import time
from collections import Counter
from typing import TYPE_CHECKING

from .canvas import Canvas
from .daylight import MIDDLES
from .habitats import HABITATS, Habitat
from .habitats import by_name as habitat_by_name
from .moon import PHASES, Moon
from .palette import NAMES, PALETTE, color
from .scene import Scene
from .sky import draw_glows, draw_sky, paint_sky, shade
from .species import Species, by_name
from .world import World

if TYPE_CHECKING:
    from .live import LiveWeather

ESC = 27
SPEEDS = [0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 4.0]  # how fast the bees go
# How fast the day goes, as multiples of real time: 144 is a ten-minute day, 720 a two-minute one.
MOON_SHOWS = [*PHASES, "supermoon", "blue moon"]  # what o steps through, before going back to the real moon
TIME_RATES = [1.0, 3.0, 10.0, 30.0, 60.0, 144.0, 288.0, 720.0]
BEE_KEYS = "1234567890"  # the current scene's bees, in the order its habitat lists them

# (keys as shown, what they do). Letters work in either case.
CONTROLS = [
    ("r", "a random bee"),
    ("s", "next scene"),
    ("w", "next weather (stays put)"),
    ("a", "random weather again"),
    ("t", "skip to the next time of day"),
    ("o", "step through the moon's phases"),
    ("space", "clap! scare everyone off"),
    ("c", "chorus: everyone sings"),
    ("x", "clear the sky"),
    ("m", "mute/show calls"),
    ("l", "list the bees here now"),
    ("b", "show/hide the status bar"),
    ("k", "sky colours on/off"),
    ("u", "ASCII / UTF-8"),
    ("+ -", "bees faster / slower"),
    ("[ ]", "time of day slower / faster"),
    ("p", "pause"),
    ("? F1", "this help (Esc closes)"),
    ("q", "quit"),
]


class Apiary:
    def __init__(
        self,
        width: int,
        height: int,
        seed: int | None = None,
        utf8: bool = False,
        autospawn: bool = True,
        max_bees: int = 20,
        show_calls: bool = True,
        habitat: str = "meadow",
        weather: str = "random",
        time: str = "cycle",
        day_length: float = 600.0,
        screensaver: float | None = None,
        location: tuple[float, float] | None = None,
        live: "LiveWeather | None" = None,
        sky_colours: bool = True,
        time_speed: float | None = None,
        show_list: bool | None = None,
        star_in_moon: bool = False,
        moon: str | None = None,
    ) -> None:
        """`screensaver` is seconds between random changes of scene, time and weather (None: off).

        `moon` is one of MOON_SHOWS to show instead of the real moon (None: the real one).
        """
        self.seed = seed if seed is not None else random.randrange(1 << 30)
        self.rng = random.Random(self.seed)
        self.utf8 = utf8
        self.width, self.height = width, height
        self.paused = False
        self.show_help = False
        # The list of bees in the scene: on by default for the screensaver, or as asked.
        self.show_here = screensaver is not None if show_list is None else show_list
        self.speed_index = SPEEDS.index(1.0)
        self.screensaver = screensaver
        self.show_bar = True
        self.sky_colours = sky_colours
        # An index into MOON_SHOWS, or None for the real moon.
        self.moon_override: int | None = MOON_SHOWS.index(moon) if moon is not None else None
        self.south = location is None or location[0] < 0  # which way round the moon is lit
        self.star_in_moon = star_in_moon
        self.until_shuffle = screensaver or 0.0  # seconds until the screensaver moves on
        self.habitat = habitat_by_name(habitat) or HABITATS[0]
        self.world = World(
            self._make_scene(),
            rng=self.rng,
            autospawn=autospawn,
            max_bees=max_bees,
            utf8=utf8,
            weather=weather,
            time=time,
            day_length=day_length,
            location=location,
            live=live,
        )
        self.world.show_calls = show_calls
        if time_speed:
            self.world.clock.set_rate(time_speed)

    @property
    def speed(self) -> float:
        return SPEEDS[self.speed_index]

    def _make_scene(self) -> Scene:
        # The same seed always lays out the same scene for a given size, so switching
        # charsets keeps every perch where it was. The bottom row is the status bar; when
        # it's hidden the ground carries on into it, so the scene doesn't move.
        rows = max(1, self.height - 1)
        rng = random.Random(f"{self.seed}-{self.habitat.name}")
        return Scene(self.width, rows, utf8=self.utf8, rng=rng, habitat=self.habitat)

    def resize(self, width: int, height: int) -> None:
        self.width, self.height = width, height
        self.world.set_scene(self._make_scene())

    def next_scene(self) -> None:
        i = HABITATS.index(self.habitat)
        self.habitat = HABITATS[(i + 1) % len(HABITATS)]
        self.world.clear()  # a new place: the old scene's bees don't come too
        self.world.set_scene(self._make_scene())

    def handle_key(self, key: int) -> bool:
        """React to a key press. Returns False when it's time to quit."""
        if key in (ord("?"), curses.KEY_F1):
            self.show_help = not self.show_help
            self.show_here = False
            return True
        if key == ESC:
            self.show_help = self.show_here = False
            return True
        if not 0 <= key < 256:
            return True
        ch = chr(key).lower()
        world = self.world
        if ch == "q":
            return False
        elif ch in BEE_KEYS:
            bees = self.available()
            i = BEE_KEYS.index(ch)
            if i < len(bees):
                world.spawn(bees[i])
        elif ch == "s":
            self.next_scene()
        elif ch == "w":
            world.weather.next_kind()
        elif ch == "a":
            world.weather.auto()
        elif ch == "t":
            world.clock.skip()
        elif ch == "p":
            self.paused = not self.paused
        elif ch in "+=":
            self.speed_index = min(len(SPEEDS) - 1, self.speed_index + 1)
        elif ch == "-":
            self.speed_index = max(0, self.speed_index - 1)
        elif ch in "[]":
            clock = world.clock
            rate = 1.0 if clock.mode == "clock" else clock.rate
            faster = [r for r in TIME_RATES if r > rate * 1.01]
            slower = [r for r in TIME_RATES if r < rate * 0.99]
            if ch == "]" and faster:
                clock.set_rate(faster[0])
            elif ch == "[" and slower:
                clock.set_rate(slower[-1])
        elif ch == " ":
            world.startle()
        elif ch == "c":
            world.chorus()
        elif ch == "x":
            world.clear()
        elif ch == "m":
            world.show_calls = not world.show_calls
        elif ch == "l":
            self.show_here = not self.show_here
            self.show_help = False
        elif ch == "k":
            self.sky_colours = not self.sky_colours
        elif ch == "o":
            i = -1 if self.moon_override is None else self.moon_override
            self.moon_override = i + 1 if i + 1 < len(MOON_SHOWS) else None
        elif ch == "b":
            self.show_bar = not self.show_bar
        elif ch == "r":
            world.spawn_random()
        elif ch == "u":
            self.utf8 = not self.utf8
            world.utf8 = self.utf8
            world.set_scene(self._make_scene())
        return True

    def moon(self) -> Moon:
        if self.moon_override is not None:
            return Moon.showing(MOON_SHOWS[self.moon_override])
        return self.world.clock.moon()

    def available(self) -> list[Species]:
        """The scene's bees that are about at this time of day, in the order of the 1-9,0 keys."""
        phase = self.world.clock.phase
        bees = (by_name(name) for name, _ in self.habitat.bees)
        return [s for s in bees if s is not None and phase in s.active][: len(BEE_KEYS)]

    def tick(self, dt: float) -> None:
        if self.paused:
            return
        self.world.update(dt * self.speed, clock_dt=dt)  # bee speed doesn't hurry the day
        if self.screensaver:
            self.until_shuffle -= dt
            if self.until_shuffle <= 0:
                self.until_shuffle = self.screensaver
                self.shuffle()

    def shuffle(self) -> None:
        """Screensaver: off to a random scene, at a random time of day, in random weather.

        Real time or live weather (--live) are left alone: you asked for those. A fixed
        --time holds each new time; otherwise the day runs on from it.
        """
        rng, world = self.rng, self.world
        self.habitat = rng.choice([h for h in HABITATS if h is not self.habitat] or HABITATS)
        world.clear()  # a new place: the old scene's bees don't come too
        world.set_scene(self._make_scene())
        if not world.weather.following:
            odds = self.habitat.weather or {"clear": 1.0}
            world.weather.set(rng.choices(list(odds), weights=list(odds.values()))[0])
        if world.clock.mode != "clock":
            # A new time of day; a running day carries on from there at the same pace.
            world.clock.hour = world.clock.middle(rng.choice(list(MIDDLES)))

    def render(self) -> tuple[Canvas, str]:
        """The picture, and the status line to go under it."""
        world = self.world
        scene, t = world.scene, world.t
        canvas = Canvas(scene.width, scene.height)
        canvas.blit(scene.background)
        world.weather.draw_back(canvas, t)  # clouds, behind the land
        scene.draw_animated(canvas, t)  # water
        shade(canvas, world.clock.phase, world.weather.current.sun)  # the light changes the land, not the sky
        if self.sky_colours:
            paint_sky(canvas, scene, world.clock, world.weather)  # first, so the moon's dark side covers it
        draw_sky(
            canvas,
            scene,
            world.clock,
            world.weather,
            t,
            self.moon(),
            self.south,
            star_in_moon=self.star_in_moon,
        )
        draw_glows(canvas, scene, world.clock.phase, t)
        world.weather.draw_front(canvas, t)  # fog, rain, snow, lightning
        world.draw(canvas)
        if self.show_help:
            lines = help_lines(self.habitat, self.available(), world.clock.phase, self.utf8)
            draw_box(canvas, "asciipiary keys", lines, self.utf8)
        elif self.show_here:
            title = f"about in the {self.habitat.name}"
            draw_box(canvas, title, here_lines(world, self.utf8), self.utf8, corner=True)
        return canvas, self.status()

    def status(self) -> str:
        if not self.show_bar:
            return ""
        n = len(self.world.about())  # every bee on screen, as the l list counts them
        sep = " · " if self.utf8 else " | "
        weather = self.world.weather
        parts = [
            "asciipiary",
            self.habitat.name,
            self.world.clock.label(self.utf8),
            *([self.moon().name] if self.world.clock.phase == "night" else []),
            weather.label(),
            f"{n} bee{'' if n == 1 else 's'}",
        ]
        if self.screensaver:
            parts.append(f"screensaver, next in {max(0, round(self.until_shuffle))}s")
        if self.speed != 1.0:
            parts.append(f"speed x{self.speed:g}")
        if not self.world.show_calls:
            parts.append("muted")
        if self.paused:
            parts.append("PAUSED")
        parts.append("? help")
        return (" " + sep.join(parts))[: self.width - 1]


def help_lines(habitat: Habitat, bees: list[Species], phase: str, utf8: bool = False) -> list[str]:
    when = {"day": "by day", "night": "at night"}.get(phase, f"at {phase}")
    lines = [f"Bees about {when} in the {habitat.name}:"]
    for key, species in zip(BEE_KEYS, bees, strict=False):
        notes = []
        if species.flock[1] > 1:
            notes.append("flock")
        if "day" not in species.active:
            notes.append("night")
        lines.append(f"  [{key}] {species.label(utf8)}" + (f"  ({', '.join(notes)})" if notes else ""))
    lines += ["", "Everything else:"]
    lines += [f"  {keys:<6} {what}" for keys, what in CONTROLS]
    return lines


def here_lines(world: World, utf8: bool) -> list[str]:
    """Who's in the scene right now, most numerous first."""
    counts = Counter(b.species.label(utf8) for b in world.about())
    if not counts:
        return ["nobody about just now"]
    return [f"{n} {label}" for label, n in sorted(counts.items(), key=lambda item: (-item[1], item[0]))]


def draw_box(canvas: Canvas, title: str, lines: list[str], utf8: bool, corner: bool = False) -> None:
    """A box in the middle of the screen, or tucked into the top-left corner.

    Clipped (but harmless) on tiny terminals.
    """
    inner = max(len(title) + 4, max(len(line) for line in lines) + 2)
    w, h = inner + 2, len(lines) + 2
    if corner:
        x0, y0 = 0, 0
    else:
        x0, y0 = max(0, (canvas.width - w) // 2), max(0, (canvas.height - h) // 2)
    tl, tr, bl, br, hz, vt = "┌┐└┘─│" if utf8 else "++++-|"
    border, text = color("white"), color("default")
    canvas.text(x0, y0, tl + f" {title} ".center(inner, hz) + tr, border)
    for i, line in enumerate(lines, start=1):
        canvas.text(x0, y0 + i, vt, border)
        canvas.text(x0 + 1, y0 + i, (" " + line).ljust(inner), text)
        canvas.text(x0 + w - 1, y0 + i, vt, border)
    canvas.text(x0, y0 + h - 1, bl + hz * inner + br, border)
    # Boxes sit on the terminal's own background, not the sky's.
    for y in range(y0, y0 + h):
        for x in range(x0, x0 + w):
            canvas.put_bg(x, y, 0)


# ---- curses ------------------------------------------------------------------


def pair_numbers(fg: int, bg: int, rich: bool, default_fg: int, default_bg: int) -> tuple[int, int]:
    """The curses colour numbers for a (colour, background) of palette ids.

    On an 8-colour terminal many palette colours come out the same, so they share a pair.
    """

    def number(palette_id: int, fallback: int) -> int:
        if palette_id == 0:
            return fallback
        n8, _, n256 = PALETTE[NAMES[palette_id]]
        return n256 if rich else (n8 if n8 >= 0 else fallback)

    return number(fg, default_fg), number(bg, default_bg)


class Painter:
    """Curses attributes for (colour, background) pairs, set up as they're first needed."""

    def __init__(self) -> None:
        self.pairs: dict[tuple[int, int], int] = {}  # by curses colour numbers, so pairs are shared
        self.colors = curses.has_colors()
        if not self.colors:
            return
        curses.start_color()
        try:
            curses.use_default_colors()
            self.default_fg = self.default_bg = -1
        except curses.error:
            self.default_fg, self.default_bg = curses.COLOR_WHITE, curses.COLOR_BLACK
        self.rich = curses.COLORS >= 256
        self.limit = curses.COLOR_PAIRS - 1

    def attr(self, fg: int, bg: int) -> int:
        if not self.colors:
            return 0
        key = pair_numbers(fg, bg, self.rich, self.default_fg, self.default_bg)
        if key not in self.pairs:
            if len(self.pairs) >= self.limit:
                return self.attr(fg, 0) if bg else 0  # out of pairs: drop the background
            self.pairs[key] = len(self.pairs) + 1
            curses.init_pair(self.pairs[key], *key)
        bold = not self.rich and PALETTE[NAMES[fg]][1]
        return curses.color_pair(self.pairs[key]) | (curses.A_BOLD if bold else 0)


def hide_cursor() -> None:
    """Hide the cursor, if the terminal can."""
    try:
        curses.curs_set(0)
    except curses.error:
        pass


def _paint(screen: "curses.window", canvas: Canvas, status: str, painter: Painter) -> None:
    rows = [(y, y) for y in range(canvas.height)]
    if not status:
        rows.append((canvas.height, canvas.height - 1))  # no bar: the ground carries on into its row
    for screen_y, y in rows:
        for x, text, c, bg in canvas.runs(y):
            try:
                screen.addstr(screen_y, x, text, painter.attr(c, bg))
            except curses.error:
                pass  # writing the bottom-right cell always "fails"; the text is drawn anyway
    if status:
        try:
            screen.addstr(canvas.height, 0, status.ljust(canvas.width - 1), curses.A_REVERSE)
        except curses.error:
            pass


def run(screen: "curses.window", /, fps: float, **options: object) -> None:
    hide_cursor()
    screen.keypad(True)
    screen.timeout(int(1000 / fps))
    painter = Painter()
    height, width = screen.getmaxyx()
    app = Apiary(width, height, **options)  # type: ignore[arg-type]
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
        _paint(screen, *app.render(), painter)
        screen.refresh()
