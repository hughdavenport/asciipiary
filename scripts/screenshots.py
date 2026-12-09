# /// script
# requires-python = ">=3.11"
# dependencies = ["pillow>=11"]
# ///
"""Make the README's screenshots and GIFs from the app's own frames.

    uv run scripts/screenshots.py [docs]

Each picture is a frame from `Apiary.render()`: the Canvas the curses loop
would paint, plus the status bar, drawn cell by cell in DejaVu Sans Mono with
a selenized-dark terminal's colours. Nothing runs in a terminal, so each
ASCII shot is the same moment as its UTF-8 one, and a seed always makes the
same pictures.
"""

import sys
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from asciipiary.app import Apiary  # noqa: E402
from asciipiary.canvas import Canvas  # noqa: E402
from asciipiary.palette import NAMES, PALETTE  # noqa: E402

COLS, ROWS = 110, 32
CELL_W, CELL_H, FONT_PX, BASELINE = 9, 18, 15, 14
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
FG, BG = (0xAD, 0xBC, 0xBC), (0x10, 0x3C, 0x48)  # selenized dark: the terminal's own colours
BLOCKS = "▁▂▃▄▅▆▇█"  # drawn as rectangles, so hills join up without gaps


def xterm(n: int) -> tuple[int, int, int]:
    """The RGB of an xterm 256-colour number."""
    if n < 16:
        base = [
            (0, 0, 0), (205, 0, 0), (0, 205, 0), (205, 205, 0), (0, 0, 238), (205, 0, 205), (0, 205, 205),
            (229, 229, 229), (127, 127, 127), (255, 0, 0), (0, 255, 0), (255, 255, 0), (92, 92, 255),
            (255, 0, 255), (0, 255, 255), (255, 255, 255),
        ]  # fmt: skip
        return base[n]
    if n < 232:
        n -= 16
        levels = [0, 95, 135, 175, 215, 255]
        return levels[n // 36], levels[(n // 6) % 6], levels[n % 6]
    grey = 8 + (n - 232) * 10
    return grey, grey, grey


def rgb(palette_id: int, default: tuple[int, int, int]) -> tuple[int, int, int]:
    n256 = PALETTE[NAMES[palette_id]][2]
    return default if palette_id == 0 or n256 < 0 else xterm(n256)


class Painter:
    def __init__(self) -> None:
        self.font = ImageFont.truetype(FONT, FONT_PX)
        self.glyphs: dict[tuple[str, tuple[int, int, int]], Image.Image] = {}

    def glyph(self, ch: str, fg: tuple[int, int, int]) -> Image.Image:
        key = (ch, fg)
        if key not in self.glyphs:
            tile = Image.new("RGBA", (CELL_W, CELL_H), (0, 0, 0, 0))
            draw = ImageDraw.Draw(tile)
            if ch in BLOCKS:
                top = CELL_H - round(CELL_H * (BLOCKS.index(ch) + 1) / 8)
                draw.rectangle((0, top, CELL_W - 1, CELL_H - 1), fill=fg)
            else:
                draw.text((0, BASELINE), ch, font=self.font, fill=fg, anchor="ls")
            self.glyphs[key] = tile
        return self.glyphs[key]

    def frame(self, canvas: Canvas, status: str) -> Image.Image:
        rows = canvas.height + 1
        image = Image.new("RGB", (canvas.width * CELL_W, rows * CELL_H), BG)
        draw = ImageDraw.Draw(image)
        cells = [
            (x, y, canvas.chars[y][x], rgb(canvas.colors[y][x], FG), rgb(canvas.bgs[y][x], BG))
            for y in range(canvas.height)
            for x in range(canvas.width)
        ]
        # The status bar, in reverse video like curses draws it.
        cells += [(x, canvas.height, ch, BG, FG) for x, ch in enumerate(status.ljust(canvas.width - 1))]
        for x, y, ch, fg, bg in cells:
            left, top = x * CELL_W, y * CELL_H
            if bg != BG:
                draw.rectangle((left, top, left + CELL_W - 1, top + CELL_H - 1), fill=bg)
            if ch != " ":
                tile = self.glyph(ch, fg)
                image.paste(tile, (left, top), tile)
        return image


@dataclass(frozen=True)
class Still:
    file: str
    habitat: str
    time: str
    weather: str
    seed: int
    seconds: float  # how long the bees get to arrive
    show_list: bool = False


def settle(app: Apiary, seconds: float, dt: float = 0.1) -> None:
    for _ in range(round(seconds / dt)):
        app.tick(dt)


def still(painter: Painter, shot: Still, out: Path) -> None:
    for utf8 in (False, True):
        app = Apiary(
            COLS, ROWS, seed=shot.seed, habitat=shot.habitat, time=shot.time, weather=shot.weather, utf8=utf8
        )
        settle(app, shot.seconds)
        app.show_here = shot.show_list
        name = f"{shot.file}{'-utf8' if utf8 else ''}.png"
        painter.frame(*app.render()).save(out / name, optimize=True)
        print(name)


def day_frames(painter: Painter, seed: int, utf8: bool, frames: int, dt: float) -> Iterator[Image.Image]:
    """A whole day in the meadow, dawn to dawn. The same seed always gives the same frames."""
    app = Apiary(COLS, ROWS, seed=seed, habitat="meadow", weather="cloudy", utf8=utf8, day_length=frames * dt)
    app.world.clock.hour = app.world.clock.middle("dawn")
    # Bees at double speed (the + key), so a 30-second day still gives the day bees time to go home.
    app.handle_key(ord("+"))
    app.handle_key(ord("+"))
    app.show_here = True
    for _ in range(frames):
        app.tick(dt)
        yield painter.frame(*app.render())


def day(painter: Painter, seed: int, out: Path, frames: int = 240, dt: float = 0.125) -> None:
    """One GIF per look. Every frame shares one palette, so each frame only stores what changed."""
    for utf8 in (False, True):
        # First pass: a palette from frames spread through the day (dawn, day, dusk and night).
        samples = [f for i, f in enumerate(day_frames(painter, seed, utf8, frames, dt)) if i % 20 == 0]
        sheet = Image.new("RGB", (samples[0].width, samples[0].height * len(samples)))
        for i, sample in enumerate(samples):
            sheet.paste(sample, (0, i * sample.height))
        palette = sheet.quantize(colors=255, method=Image.Quantize.MEDIANCUT)
        # Second pass: the same day again, each frame mapped onto that palette.
        images = [
            f.quantize(palette=palette, dither=Image.Dither.NONE)
            for f in day_frames(painter, seed, utf8, frames, dt)
        ]
        name = f"demo{'-utf8' if utf8 else ''}.gif"
        rest = images[1:]
        images[0].save(out / name, save_all=True, append_images=rest, duration=100, loop=0, optimize=True)
        print(name)


STILLS = [
    Still("meadow-day", "meadow", "day", "clear", seed=4, seconds=30, show_list=True),
    Still("coast-day", "coast", "day", "clear", seed=7, seconds=30),
    Still("bush-night", "bush", "night", "clear", seed=3, seconds=30),
    Still("alpine-snow", "alpine", "day", "snow", seed=5, seconds=30),
]

if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "docs")
    out.mkdir(exist_ok=True)
    painter = Painter()
    for shot in STILLS:
        still(painter, shot, out)
    if "--no-gif" not in sys.argv:
        day(painter, seed=4, out=out)
