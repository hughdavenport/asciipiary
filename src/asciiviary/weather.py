"""Weather: clouds, rain, snow, fog, wind and lightning.

Add a kind of weather by adding a Weather to KINDS, naming which kinds it
can turn into, and giving it a weight in the habitats where it happens.

In random mode the weather wanders between neighbouring kinds, weighted by
what's likely in the current habitat. Fixed weather stays put.
"""

import math
import random
from dataclasses import dataclass
from typing import TYPE_CHECKING

from .canvas import Canvas
from .palette import color
from .scene import Scene

if TYPE_CHECKING:
    from .live import LiveWeather


@dataclass(frozen=True)
class Weather:
    name: str
    clouds: float = 0.0  # clouds per 50 columns
    neighbours: tuple[str, ...] = ()  # what it can turn into
    dark: bool = False  # grey storm clouds
    sun: bool = True  # whether the sun and moon show through
    rain: float = 0.0  # raindrops per column per second
    snow: float = 0.0  # snowflakes per column per second
    wind: float = 0.0  # cells per second, blowing right: pushes clouds, rain, snow and flying birds
    fog: float = 0.0  # 0 (none) to 1 (pea soup)
    lightning: float = 0.0  # strikes per second
    activity: float = 1.0  # how often birds turn up, compared with a fine day
    minutes: tuple[float, float] = (1.5, 4.0)  # how long it lasts before it may change (random mode)


KINDS: list[Weather] = [
    Weather("clear", clouds=0.4, neighbours=("cloudy", "windy", "fog")),
    Weather("cloudy", clouds=2.5, neighbours=("clear", "rain", "windy", "fog", "snow")),
    Weather("windy", clouds=1.2, wind=6.0, activity=0.8, neighbours=("clear", "cloudy", "rain", "storm")),
    Weather(
        "rain", clouds=3.5, sun=False, rain=0.25, wind=1.0, activity=0.5, neighbours=("cloudy", "storm", "fog")
    ),
    Weather(
        "storm",
        clouds=4.5,
        dark=True,
        sun=False,
        rain=0.6,
        wind=5.0,
        lightning=0.08,
        activity=0.25,
        minutes=(1.0, 2.5),
        neighbours=("rain", "windy"),
    ),
    Weather("snow", clouds=3.0, sun=False, snow=0.12, wind=0.8, activity=0.5, neighbours=("cloudy", "clear")),
    Weather("fog", clouds=0.5, sun=False, fog=0.6, activity=0.7, neighbours=("clear", "cloudy")),
]

_BY_NAME = {w.name: w for w in KINDS}


def by_name(name: str) -> Weather | None:
    return _BY_NAME.get(name)


CLOUDS = [
    ["   .--.    ", " .(    ).  ", "(___.__)__)"],
    ["  .-~~-.   ", " (      )_ ", "(_.__)___._)"],
    ["  _  ", " ( `)", "(_._)"],
]
THUNDER = "*KRA-KA-BOOM*"


@dataclass
class Cloud:
    x: float
    y: int
    speed: float
    shape: list[str]


@dataclass
class Drop:
    x: float
    y: float
    vx: float
    vy: float
    snow: bool


class WeatherSystem:
    def __init__(
        self,
        scene: Scene,
        rng: random.Random,
        fixed: str | None = None,
        live: "LiveWeather | None" = None,
    ) -> None:
        """`fixed` holds one kind of weather; `live` follows real readings (falling back to wandering)."""
        self.rng = rng
        self.live = live
        self.following = live is not None and fixed is None
        self.scene = scene
        self.fixed = fixed is not None
        self.likely: list[Weather] = []
        self.weights: list[float] = []
        self._read_habitat()
        chosen = by_name(fixed) if fixed else None
        if chosen is None:
            self.fixed = False
            chosen = rng.choices(self.likely, weights=self.weights)[0]
        self.current: Weather = chosen
        self.timer = self._duration()
        self.clouds: list[Cloud] = []
        self.drops: list[Drop] = []
        self.flash = 0.0
        self.bolt: list[tuple[int, int, str]] = []
        self.thunder_in: float | None = None
        self._fill_clouds(anywhere=True)

    # ---- choosing the weather ---------------------------------------------

    def _read_habitat(self) -> None:
        odds = self.scene.habitat.weather or {w.name: 1.0 for w in KINDS}
        self.likely = [w for w in KINDS if odds.get(w.name, 0) > 0]
        self.weights = [odds[w.name] for w in self.likely]

    def _duration(self) -> float:
        lo, hi = self.current.minutes
        return self.rng.uniform(lo, hi) * 60

    def set(self, name: str) -> None:
        """Fix the weather to one kind."""
        weather = by_name(name)
        if weather is not None:
            self.current = weather
            self.fixed = True
            self.following = False
            self._fill_clouds(anywhere=True)

    def auto(self) -> None:
        """Let the weather go: follow live readings if there are any, or wander."""
        self.fixed = False
        self.following = self.live is not None
        self.timer = self._duration()

    def next_kind(self) -> None:
        """Step to the next kind in KINDS, and fix it there."""
        self.set(KINDS[(KINDS.index(self.current) + 1) % len(KINDS)].name)

    def set_scene(self, scene: Scene) -> None:
        """A new backdrop: the clouds and the falling rain and snow that still fit it carry on."""
        self.scene = scene
        self._read_habitat()
        top = max(1, scene.horizon_y // 3)
        self.clouds = [c for c in self.clouds if c.x < scene.width + 2 and c.y <= top]
        self.drops = [
            d
            for d in self.drops
            if d.y < scene.height and abs(d.x - scene.width / 2) < scene.width / 2 + self._drift(d)
        ]
        self._fill_clouds(anywhere=True)

    def label(self) -> str:
        """The weather for the status bar, and where it's coming from."""
        name = self.current.name
        if self.fixed:
            return f"{name} (fixed)"
        if self.following and self.live is not None:
            source = {None: "fetching", True: "live", False: "offline"}[self.live.ok]
            return f"{name} ({source})"
        return name

    @property
    def flashing(self) -> bool:
        return self.flash > 0

    # ---- per frame ----------------------------------------------------------

    def update(self, dt: float) -> bool:
        """Move the weather along. Returns True when thunder rolls (which scares birds)."""
        reading = self.live.kind if self.live is not None and self.following else None
        if reading is not None:
            if reading != self.current.name and (weather := by_name(reading)):
                self.current = weather
        elif not self.fixed:
            self.timer -= dt
            if self.timer <= 0:
                self._change()
        w = self.current
        width, height = self.scene.width, self.scene.height

        for cloud in self.clouds:
            cloud.x += (cloud.speed + w.wind * 0.5) * dt
        self.clouds = [c for c in self.clouds if c.x < width + 2 or len(self.clouds) <= self._cloud_target()]
        for cloud in self.clouds:
            if cloud.x >= width + 2:
                cloud.x = -len(cloud.shape[-1]) - self.rng.uniform(0, 20)
        self._fill_clouds(anywhere=False)

        for rate, snow in ((w.rain, False), (w.snow, True)):
            expected = rate * width * dt
            count = int(expected) + (self.rng.random() < expected % 1)
            for _ in range(count):
                vy = self.rng.uniform(2.0, 3.5) if snow else self.rng.uniform(16, 22)
                vx = w.wind * (0.8 if snow else 1.0)
                # Start upwind, so slanted rain still covers the whole screen.
                x = self.rng.uniform(-vx * height / vy, width)
                self.drops.append(Drop(x, self.rng.uniform(-2, 1), vx, vy, snow))
        for d in self.drops:
            wobble = math.sin(d.y * 1.7 + d.x) * 0.8 if d.snow else 0.0
            d.x += (d.vx + wobble) * dt
            d.y += d.vy * dt
        # Keep drops until they've fallen past the bottom; slanted ones can start well off to the side.
        self.drops = [
            d for d in self.drops if d.y < height and abs(d.x - width / 2) < width / 2 + self._drift(d)
        ]

        self.flash = max(0.0, self.flash - dt)
        if w.lightning and self.rng.random() < w.lightning * dt:
            self.strike()
        if self.thunder_in is not None:
            self.thunder_in -= dt
            if self.thunder_in <= 0:
                self.thunder_in = None
                return True
        return False

    def _drift(self, d: Drop) -> float:
        """How far off screen a drop can be and still fall into view."""
        return abs(d.vx) * self.scene.height / d.vy + 10

    def _change(self) -> None:
        options = [
            (w, wt)
            for w, wt in zip(self.likely, self.weights, strict=True)
            if w.name in self.current.neighbours
        ]
        if options:
            self.current = self.rng.choices([w for w, _ in options], weights=[wt for _, wt in options])[0]
        self.timer = self._duration()

    def _cloud_target(self) -> int:
        return round(self.current.clouds * self.scene.width / 50)

    def _fill_clouds(self, anywhere: bool) -> None:
        top = max(1, self.scene.horizon_y // 3)
        while len(self.clouds) < self._cloud_target():
            shape = self.rng.choice(CLOUDS)
            x = (
                self.rng.uniform(0, self.scene.width)
                if anywhere
                else -len(shape[-1]) - self.rng.uniform(0, 30)
            )
            self.clouds.append(Cloud(x, self.rng.randint(0, top), self.rng.uniform(0.3, 0.9), shape))

    def strike(self) -> None:
        """Lightning: a bolt and a flash now, thunder a moment later."""
        self.flash = 0.25
        self.thunder_in = 0.8
        ground = self.scene.ground_y
        x = self.rng.randint(self.scene.width // 8, max(self.scene.width // 8, self.scene.width * 7 // 8))
        left, right = ("╱", "╲") if self.scene.utf8 else ("/", "\\")
        self.bolt = []
        for y in range(max(1, self.scene.horizon_y // 3), ground):
            step = self.rng.choice((-1, 1))
            self.bolt.append((x, y, left if step < 0 else right))
            x += step

    # ---- drawing ----------------------------------------------------------

    def covers(self, x: int, y: int) -> bool:
        """Is a cloud in the way here? Clouds hide what's behind them, inside their outline too."""
        for cloud in self.clouds:
            dy = y - cloud.y
            if 0 <= dy < len(cloud.shape):
                line = cloud.shape[dy]
                ink = [i for i, ch in enumerate(line) if ch != " "]
                if ink and ink[0] <= x - int(cloud.x) <= ink[-1]:
                    return True
        return False

    def draw_back(self, canvas: Canvas, t: float) -> None:
        """Clouds, behind the landscape."""
        w = self.current
        # Light against any sky: white, or grey on a storm's darker sky.
        c = color("grey" if w.dark else "white")
        bg = self.scene.background
        for cloud in self.clouds:
            for dy, line in enumerate(cloud.shape):
                for dx, ch in enumerate(line):
                    x, y = int(cloud.x) + dx, cloud.y + dy
                    if (
                        ch != " "
                        and 0 <= x < canvas.width
                        and 0 <= y < canvas.height
                        and bg.chars[y][x] == " "
                    ):
                        canvas.put(x, y, ch, c)

    def draw_front(self, canvas: Canvas, t: float) -> None:
        """Fog, rain, snow and lightning, in front of the landscape."""
        w, utf8 = self.current, self.scene.utf8
        if w.fog:
            mist = "░" if utf8 else ":~"
            top = max(0, self.scene.horizon_y - 5)
            drift = int(t * 1.5)
            for y in range(top, self.scene.ground_y):
                for x in range(canvas.width):
                    h = ((x + drift) * 73856093) ^ (y * 19349663)
                    if h % 1000 < w.fog * 350:
                        canvas.put(x, y, mist[(h // 1000) % len(mist)], color("grey"))
        rain = "│╲╱" if utf8 else "|\\/"
        flake = "*·" if utf8 else "*."
        for d in self.drops:
            x, y = round(d.x), round(d.y)
            if d.snow:
                canvas.put(x, y, flake[(x + y) % 2], color("white"))
            else:
                ch = rain[0] if abs(d.vx) < 0.5 else rain[1] if d.vx > 0 else rain[2]
                canvas.put(x, y, ch, color("cyan"))
        if self.flashing:
            for y in range(canvas.height):
                for x in range(canvas.width):
                    if canvas.chars[y][x] != " ":
                        canvas.colors[y][x] = color("white")
            for x, y, ch in self.bolt:
                canvas.put(x, y, ch, color("gold"))
