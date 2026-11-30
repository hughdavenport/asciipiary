"""Sun, moon and stars, and the light changing through the day.

The sky only paints empty cells, so the sun sets behind the hills and stars
never appear in front of a tree.
"""

import math

from .canvas import Canvas
from .daylight import Clock
from .moon import Moon
from .palette import color
from .scene import RIDGE_GLYPHS, Scene
from .species import DAWN, DUSK, NIGHT
from .weather import WeatherSystem

# The moon's disc, cell by cell: "#" is part of the disc.
MOON_DISC = [" ##### ", "#######", " ##### "]
SUPERMOON_DISC = ["  #####  ", "#########", "#########", "  #####  "]
STARS = ".*+."
STARS_UTF8 = "·*+∙"

# How colours change as the light goes. Anything not listed stays the same.
NIGHT_SHADE = {
    "leaf": "night green",
    "green": "night green",
    "olive": "night green",
    "brown": "night brown",
    "bronze": "night brown",
    "gold": "night brown",
    "buff": "night brown",
    "red": "night brown",
    "orange": "night brown",
    "sand": "night sand",
    "grey": "night grey",
    "dark": "night grey",
    "white": "night white",
    "pink": "night white",
    "cyan": "night blue",
    "blue": "night blue",
    "navy": "night blue",
    "purple": "night blue",
}
TWILIGHT_SHADE = {
    "leaf": "green",
    "cyan": "navy",
    "blue": "navy",
    "sand": "buff",
}
ALPENGLOW = {"white": "pink"}  # the low sun on the snow, at dawn and dusk


def shade(canvas: Canvas, phase: str, sunlit: bool = True) -> None:
    """Recolour what's on the canvas for the light at this time of day.

    `sunlit` is whether the sun's out (not overcast): only then does the snow catch the dawn and dusk.
    """
    if phase == NIGHT:
        table = NIGHT_SHADE
    elif phase in (DAWN, DUSK):
        table = TWILIGHT_SHADE | ALPENGLOW if sunlit else TWILIGHT_SHADE
    else:
        return
    lookup = {color(a): color(b) for a, b in table.items()}
    for grid in (canvas.colors, canvas.bgs):
        for row in grid:
            for x, c in enumerate(row):
                row[x] = lookup.get(c, c)


def sky_colour(phase: str, weather: WeatherSystem, height: float) -> str:
    """The sky's background at a height (0 at the top, 1 at the horizon)."""
    w = weather.current
    if weather.flashing:
        return "sky flash"
    if phase == NIGHT:
        return "sky night"
    if w.dark:
        return "sky storm"
    if not w.sun:
        return "sky grey"
    if phase in (DAWN, DUSK):
        return "sky dusk" if height < 0.4 else "sky pink" if height < 0.75 else "sky glow"
    return "sky high" if height < 0.45 else "sky day"


def paint_sky(canvas: Canvas, scene: Scene, clock: Clock, weather: WeatherSystem) -> None:
    """Colour the sky's background, down to the skyline; the land keeps the terminal's own."""
    phase = clock.phase
    for x in range(min(canvas.width, len(scene.skyline))):
        top = scene.skyline[x]
        # The ridge's own row too: its blocks and slashes only fill part of the cell, with sky above.
        # Not where something stands in front of the hill there, like a pole: that keeps the land.
        ridge = top < scene.ground_y and scene.background.chars[top][x] in RIDGE_GLYPHS
        bottom = top + 1 if ridge else top
        for y in range(min(bottom, canvas.height)):
            # Measured from the horizon, not this column's hilltop, so the bands are level.
            canvas.put_bg(x, y, color(sky_colour(phase, weather, y / max(1, scene.horizon_y))))


def draw_glows(canvas: Canvas, scene: Scene, phase: str, t: float) -> None:
    """Glow-worms, lit after dark. Most are on at any moment; a few fade in and out."""
    if phase != NIGHT:
        return
    dot = "∙" if scene.utf8 else "."
    for x, y in scene.glows:
        if (x * 31 + y * 17 + int(t * 1.5)) % 5:
            canvas.put(x, y, dot, color("glow"))


def star_in_the_hollow(rows: list[str], disc: list[str]) -> list[str]:
    """Put a star on the moon's dark side: just in from the lit edge, or mid-disc if nothing's lit."""
    middle = len(rows) // 2
    lit_anywhere = any(ch != " " for row in rows for ch in row)
    for y in sorted(range(len(rows)), key=lambda r: abs(r - middle)):  # the widest rows first
        lit = [x for x, ch in enumerate(rows[y]) if ch != " "]
        dark = [x for x, ch in enumerate(rows[y]) if ch == " " and disc[y][x] == "#"]
        if not dark or (lit_anywhere and not lit):
            continue
        if lit:
            x = min(dark, key=lambda d: abs(min(abs(d - edge) for edge in lit) - 2))  # two cells in, if it can
        else:
            x = min(dark, key=lambda d: abs(d - (len(rows[y]) - 1) / 2))  # a new moon: in the middle
        return [*rows[:y], rows[y][:x] + "*" + rows[y][x + 1 :], *rows[y + 1 :]]
    return rows


def moon_disc(moon: Moon) -> list[str]:
    """A supermoon is drawn bigger, but only when it's full."""
    return SUPERMOON_DISC if moon.super and moon.phase == "full" else MOON_DISC


def moon_sprite(moon: Moon, south: bool, utf8: bool) -> tuple[list[str], str]:
    """The moon as a sprite (spaces are dark), and its colour.

    Lit cells are "█" in UTF-8. In ASCII they're "L", drawn as moonlit background, since a
    block of letters reads as text rather than a moon. The lit side is on the right as a
    northern moon waxes, and on the left in the south.
    """
    disc = moon_disc(moon)
    width = len(disc[0])
    edge = 1 - 2 * moon.lit  # the terminator, from 1 (new) to -1 (full), across a disc from -1 to 1
    rows = []
    for line in disc:
        row = ""
        for col, cell in enumerate(line):
            x = (col + 0.5) / width * 2 - 1
            if not moon.waxing:
                x = -x
            if south:
                x = -x
            # A cell is lit if its middle is on the lit side; for a thin crescent, if any of it
            # is, so the crescent still shows.
            reach = 1 / width if moon.lit < 0.25 else 0
            lit = cell == "#" and moon.lit > 0.03 and x + reach > edge
            row += ("█" if utf8 else "L") if lit else " "
        rows.append(row)
    return rows, "moon blue" if moon.blue else "white"


def draw_sky(
    canvas: Canvas,
    scene: Scene,
    clock: Clock,
    weather: WeatherSystem,
    t: float,
    moon: Moon | None = None,
    south: bool = True,
    star_in_moon: bool = False,
) -> None:
    """The sun or moon, and stars, into the empty parts of the canvas.

    `moon` defaults to the clock's moon; `south` puts the moon's lit side the southern way round.
    """
    phase = clock.phase
    w, h = canvas.width, canvas.height
    top = max(1, scene.horizon_y - 2)

    def free(x: int, y: int) -> bool:
        """Empty sky: above the land, nothing drawn there yet, and no cloud in front."""
        return (
            0 <= x < w
            and 0 <= y < min(h, scene.skyline[x])
            and canvas.chars[y][x] == " "
            and scene.background.chars[y][x] == " "
            and not weather.covers(x, y)
        )

    if not weather.current.sun:
        return  # overcast: no sun, moon or stars

    # The sun is up from sunrise to sunset, the moon from sunset to sunrise. Each climbs
    # out from below the horizon (behind the hills), arcs over, and sinks again.
    daylight = clock.sunset - clock.sunrise  # hours the sun is up: 0 in polar night, 24 in midnight sun
    if phase == NIGHT:
        elapsed, span = (clock.hour - clock.sunset) % 24, 24 - daylight
        moon = moon or clock.moon()
        sprite, moon_colour = moon_sprite(moon, south, scene.utf8)
        disc = moon_disc(moon)
        joke = star_in_moon and moon.phase != "full"  # "you call this a moon?"
        if joke:
            sprite = star_in_the_hollow(sprite, disc)
        # The unlit side is a black disc over the sky. A new moon isn't seen at all (except in the joke).
        if moon.lit > 0.03 or joke:
            dark = [d.replace("#", "D") for d in disc]
            for dy, (line, shape) in enumerate(zip(sprite, dark, strict=True)):
                sprite[dy] = "".join(
                    ch if ch != " " or cell != "D" else "D" for ch, cell in zip(line, shape, strict=True)
                )
        c = color(moon_colour)
    else:
        elapsed, span = (clock.hour - clock.sunrise) % 24, daylight
        sprite, c = scene.glyphs.sun, color("orange" if phase in (DAWN, DUSK) else "gold")
    up = span > 0 and elapsed <= span
    frac = elapsed / span if span > 0 else 0.0
    frac = min(1.0, max(0.0, frac))
    sx = 1 + round(frac * max(0, w - len(sprite[0]) - 2))
    height = math.sin(math.pi * frac)
    if span >= 24:  # it never sets: a low circle round the sky, never down to the hills
        height = 0.35 + 0.3 * height
    sy = round(scene.horizon_y - height * (scene.horizon_y - 1))
    if not up:
        sy = h  # below the horizon: nowhere to be seen

    def behind_body(x: int, y: int) -> bool:
        return sx - 1 <= x <= sx + len(sprite[0]) and sy - 1 <= y <= sy + len(sprite)  # and a margin

    # Stars: fixed spots (a hash of the position), a few of them twinkling.
    density = {NIGHT: 22, DUSK: 5, DAWN: 5}.get(phase, 0)
    glyphs = STARS_UTF8 if scene.utf8 else STARS
    for y in range(top if density else 0):
        for x in range(w):
            hsh = (x * 2654435761 ^ y * 40503) % 1000
            if hsh < density and free(x, y) and not behind_body(x, y):
                twinkle = (hsh + int(t * 2)) % 7 == 0
                canvas.put(x, y, glyphs[(hsh + twinkle) % len(glyphs)], color("white" if twinkle else "grey"))

    for dy, line in enumerate(sprite):
        for dx, ch in enumerate(line):
            if ch != " " and free(sx + dx, sy + dy):
                if ch == "D":  # dark side: blank, on black, hiding the sky (and any star) behind it
                    canvas.put(sx + dx, sy + dy, " ")
                    canvas.put_bg(sx + dx, sy + dy, color("moon dark"))
                elif ch == "L":  # lit side, in ASCII: blank, on moonlight
                    canvas.put(sx + dx, sy + dy, " ")
                    canvas.put_bg(
                        sx + dx, sy + dy, color("moon blue" if c == color("moon blue") else "moon light")
                    )
                else:
                    canvas.put(sx + dx, sy + dy, ch, c)
                    if ch == "*":  # the joke star sits on the black too
                        canvas.put_bg(sx + dx, sy + dy, color("moon dark"))
