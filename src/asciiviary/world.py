"""Birds, what they're doing, and the calls they make.

A bird's (x, y) is the cell it stands on, so a perched bird's (x, y) is its
perch. Sprites are drawn centred on x, in the rows just above y.
"""

import math
import random
from dataclasses import dataclass
from typing import TYPE_CHECKING

from . import events
from .canvas import Canvas
from .daylight import Clock
from .palette import PAINT, color
from .scene import Perch, Scene
from .species import DAWN, DAY, DAYTIME, DUSK, NIGHT, Species, by_name
from .sprites import Sprite, mirror, size
from .weather import THUNDER, WeatherSystem

if TYPE_CHECKING:
    from .live import LiveWeather

ARRIVING, PERCHED, LEAVING = "arriving", "perched", "leaving"

FLAPS_PER_SECOND = 6.0
CALL_SECONDS = 2.5
CALL_RISE = 0.8  # rows per second
DAWN_CHORUS = 4.0  # how much chattier day birds are at dawn
# At dawn and dusk, birds whose time is coming turn up more, and those whose time is ending, less.
RISING, FADING = 2.0, 0.5
NEXT_PHASE = {DAWN: DAY, DUSK: NIGHT}
WIND_DRIFT = 0.4  # how much of the wind's speed pushes a flying bird along


@dataclass(eq=False)
class Call:
    """Something a bird said, floating up from where it said it."""

    x: int
    y: float
    text: str
    color: int
    age: float = 0.0


@dataclass(eq=False)
class Bird:
    world: "World"
    species: Species
    x: float
    y: float
    flock_id: int
    flock_size: int
    state: str = ARRIVING
    perch: Perch | None = None
    target: tuple[float, float] = (0.0, 0.0)
    facing: int = 1  # 1 = right, -1 = left
    exit_side: int = 1
    timer: float = 0.0  # time left on the perch
    pose: int = 0  # which perched frame is showing
    pose_timer: float = 0.0
    flap: float = 0.0  # where it is in its wingbeat
    loops_left: int = 0  # passes back across the screen before it really leaves

    @property
    def is_leaving(self) -> bool:
        return self.state == LEAVING

    def fly_to(self, perch: Perch) -> None:
        if self.perch is not None:
            self.perch.occupant = None
        perch.occupant = self
        self.perch = perch
        self.state = ARRIVING
        self.target = (perch.x, perch.y)

    def leave(self, away_from: float | None = None, side: int | None = None) -> None:
        """Fly off screen. Goes away from `away_from` (an x) if given, else to `side`, else anywhere."""
        if self.is_leaving:
            self.loops_left = 0  # told to go: no more passes
            return
        if self.perch is not None:
            self.perch.occupant = None
            self.perch = None
        if side is None:
            side = (
                (1 if self.x >= away_from else -1) if away_from is not None else self.world.rng.choice((-1, 1))
            )
        self.exit_side = side
        self.state = LEAVING
        scene = self.world.scene
        out_x = -12.0 if side < 0 else scene.width + 12.0
        if self.species.flightless:
            self.target = (out_x, float(scene.ground_y))  # walks off along the ground
        else:
            self.target = (out_x, self.world.rng.uniform(-6, scene.horizon_y * 0.5))

    def update(self, dt: float) -> None:
        if self.state == PERCHED:
            self._sit(dt)
        else:
            self._fly(dt)

    def _sit(self, dt: float) -> None:
        rng = self.world.rng
        self.timer -= dt
        if self.timer <= 0:
            spots = self.world.scene.free_perches(self.species.perches_on)
            if spots and rng.random() < self.species.hop_chance:
                self.fly_to(min(spots, key=lambda p: abs(p.x - self.x) + rng.uniform(0, 30)))
            else:
                self.leave()
            return
        self.pose_timer -= dt
        if self.pose_timer <= 0:
            if self.pose != 0:
                self.pose, self.pose_timer = 0, rng.uniform(1.0, 4.0)
            else:
                self.pose = rng.randrange(len(self.species.perch))
                self.pose_timer = rng.uniform(0.3, 1.0)
                if rng.random() < 0.3:
                    self.facing = -self.facing

    def _fly(self, dt: float) -> None:
        self.flap += dt * FLAPS_PER_SECOND
        tx, ty = self.target
        dx, dy = tx - self.x, ty - self.y
        dist = math.hypot(dx, dy)
        step = self.species.speed * dt
        if abs(dx) > 0.5:
            self.facing = 1 if dx > 0 else -1
        if dist > step:
            self.x += dx / dist * step
            self.y += dy / dist * step
            if not self.species.flightless:
                self.x += self.world.weather.current.wind * WIND_DRIFT * dt
        elif self.state == ARRIVING and self.perch is not None:
            self.x, self.y = self.perch.x, self.perch.y
            self.state = PERCHED
            self.timer = self.world.rng.uniform(*self.species.stay)
            if self.species.landing_call:
                self.world.say(self, self.species.landing_call)
            self.world.landed(self)
        elif self.loops_left > 0:
            self._turn_around()
        else:
            self.world.remove(self)

    def _turn_around(self) -> None:
        """Just off one edge: swing back across for another pass."""
        self.loops_left -= 1
        self.exit_side = -self.exit_side
        scene = self.world.scene
        out_x = -4.0 if self.exit_side < 0 else scene.width + 4.0
        self.target = (out_x, self.world.rng.uniform(1, max(2, scene.horizon_y * 0.8)))

    def sprite(self, utf8: bool) -> Sprite:
        fly, perch = self.species.sprites(utf8)
        frame = perch[self.pose % len(perch)] if self.state == PERCHED else fly[int(self.flap) % len(fly)]
        return frame if self.facing > 0 else mirror(frame)

    def paint(self) -> list[list[int]]:
        """A colour id for every cell of the current sprite, from the species' paint mask."""
        s = self.species
        mask = s.perch_paint if self.state == PERCHED else s.fly_paint
        w, h = size(s.perch[0] if self.state == PERCHED else s.fly[0])
        base = color(s.color)
        rows = [(mask[i] if mask and i < len(mask) else "").ljust(w) for i in range(h)]
        if self.facing < 0:
            rows = [r[::-1] for r in rows]
        return [[color(PAINT[ch]) if ch in PAINT else base for ch in r] for r in rows]

    def bob(self) -> float:
        """A gentle rise and fall in flight, fading out as it comes in to land."""
        if self.state == PERCHED or self.species.flightless:
            return 0.0
        tx, ty = self.target
        near = min(1.0, math.hypot(tx - self.x, ty - self.y) / 6)
        wobble = math.sin(self.flap * 0.9) + (
            0.5 * math.sin(self.flap * 2.3) if self.species.flutter > 1 else 0
        )
        return wobble * self.species.flutter * near


class World:
    def __init__(
        self,
        scene: Scene,
        rng: random.Random,
        autospawn: bool = True,
        max_birds: int = 20,
        utf8: bool = False,
        weather: str = "clear",
        time: str = "day",
        day_length: float = 600.0,
        location: tuple[float, float] | None = None,
        live: "LiveWeather | None" = None,
    ) -> None:
        """`weather` is a kind from weather.py, "random", or "live" (following `live`).

        `time` is a --time option (see daylight.py); with a `location`, the day
        follows real sunrise and sunset there.
        """
        self.scene = scene
        self.rng = rng
        self.autospawn = autospawn
        self.max_birds = max_birds
        self.utf8 = utf8
        self.birds: list[Bird] = []
        self.calls: list[Call] = []
        self.show_calls = True
        self.t = 0.0
        self._next_flock = 0
        self._spawn_timer = 1.0
        self.last_dt = 0.0  # length of the latest update, for rules that work per second
        # The weather gets its own random stream, so changing it doesn't change the birds.
        self.weather = WeatherSystem(
            scene,
            random.Random(rng.random()),
            fixed=None if weather in ("random", "live") else weather,
            live=live if weather == "live" else None,
        )
        self.clock = Clock.from_option(time, day_length=day_length, location=location)

    # ---- making birds ---------------------------------------------------

    def spawn(self, species: Species, perch: Perch | None = None) -> list[Bird]:
        """Bring in one bird, or a flock, from off one side of the screen.

        Each bird is given a free perch to fly to; if there are none it just
        flies across. `perch` picks the spot for the first bird.
        """
        rng = self.rng
        free = self.scene.free_perches(species.perches_on)
        wanted = rng.randint(*species.flock)
        count = min(wanted, len(free)) if free else wanted
        side = rng.choice((-1, 1))
        start_y = rng.uniform(1, max(2, self.scene.horizon_y * 0.6))
        if species.flightless:  # walkers come in at the level of their perch
            start_y = float(perch.y if perch else self.scene.ground_y)
        self._next_flock += 1

        first = perch or (rng.choice(free) if free else None)
        # Flocks settle close together: nearest free perches to the first one.
        spots: list[Perch | None] = [first]
        if first is not None:
            rest = sorted(
                (p for p in free if p is not first), key=lambda p: abs(p.x - first.x) + abs(p.y - first.y)
            )
            spots += rest[: count - 1]
        spots += [None] * (count - len(spots))

        flock = []
        for i, spot in enumerate(spots):
            offset = i * rng.uniform(1.5, 3.5) + 4
            bird = Bird(
                world=self,
                species=species,
                x=-offset if side < 0 else self.scene.width + offset,
                y=start_y if species.flightless else start_y + rng.uniform(-2, 2),
                flock_id=self._next_flock,
                flock_size=count,
                facing=-side,
                flap=rng.random(),  # flocks don't flap in lockstep
            )
            if spot is not None:
                bird.fly_to(spot)
            else:
                bird.leave(side=-side)
                bird.loops_left = rng.randint(*species.loops)
            flock.append(bird)
        self.birds.extend(flock)
        return flock

    def residents(self) -> list[tuple[Species, float]]:
        """Who might turn up here right now, and how often.

        At dawn and dusk, the birds whose time is coming are favoured.
        """
        out = []
        phase = self.clock.phase
        coming = NEXT_PHASE.get(phase)
        for name, weight in self.scene.habitat.birds:
            species = by_name(name)
            if species is not None and self.fits(species) and phase in species.active:
                if coming is not None:
                    weight *= RISING if coming in species.active else FADING
                out.append((species, weight))
        return out

    def fits(self, species: Species) -> bool:
        """Big birds don't visit scenes too small to show them."""
        w = max(size(f)[0] for f in species.fly + species.perch)
        h = max(size(f)[1] for f in species.fly + species.perch)
        return w * 4 <= self.scene.width and h + 3 <= self.scene.height

    def spawn_random(self) -> None:
        hawk_about = any(b.species.predator for b in self.birds)
        choices = [(s, w) for s, w in self.residents() if not (hawk_about and s.predator)]
        if choices:
            species = self.rng.choices([s for s, _ in choices], weights=[w for _, w in choices])[0]
            self.spawn(species)

    # ---- things that happen ---------------------------------------------

    def startle(self, sound: str = "*CLAP*") -> None:
        """Something loud happened: everyone scatters."""
        mid = self.scene.width / 2
        self.calls.append(Call(int(mid) - len(sound) // 2, self.scene.horizon_y, sound, color("white")))
        for bird in self.birds:
            bird.leave(away_from=mid)

    def chorus(self) -> None:
        """Every perched bird sings at once."""
        for bird in self.perched():
            self.say(bird, self.rng.choice(bird.species.calls))

    def clear(self) -> None:
        for bird in self.birds:
            if bird.perch is not None:
                bird.perch.occupant = None
        self.birds.clear()
        self.calls.clear()

    def say(self, bird: Bird, text: str) -> None:
        if self.utf8:
            text = text.replace("~", "♪")
        h = size(bird.sprite(self.utf8))[1]
        x = round(bird.x) + 2 if bird.facing > 0 else round(bird.x) - 2 - len(text)
        self.calls.append(Call(x, bird.y - h - 1, text, color(bird.species.color)))

    def landed(self, bird: Bird) -> None:
        for rule in events.LANDING_RULES:
            rule(self, bird)

    def remove(self, bird: Bird) -> None:
        if bird in self.birds:
            self.birds.remove(bird)

    def set_scene(self, scene: Scene) -> None:
        """Swap in a new backdrop (resize, or a charset change).

        Birds whose perch is in the same spot in the new scene stay put; the
        rest have nowhere to go, so they leave.
        """
        spots = {(p.x, p.y, p.kind): p for p in scene.perches}
        for bird in self.birds:
            old = bird.perch
            new = spots.get((old.x, old.y, old.kind)) if old is not None else None
            if old is not None and new is not None:
                old.occupant = None
                new.occupant = bird
                bird.perch = new
            else:
                bird.leave()
        self.scene = scene
        self.weather.set_scene(scene)
        for bird in self.birds:
            if bird.is_leaving:
                bird.target = (-12.0 if bird.exit_side < 0 else scene.width + 12.0, bird.target[1])
            if bird.species.flightless and bird.state != PERCHED:
                # The ground has moved: put walkers back on it, rather than strolling through the air.
                bird.y = float(scene.ground_y)
                if bird.perch is None:
                    bird.target = (bird.target[0], float(scene.ground_y))

    # ---- queries ----------------------------------------------------------

    def about(self) -> list[Bird]:
        """Every bird you can see: any part of it on screen, coming, going or staying."""
        return [b for b in self.birds if self.in_view(b)]

    def in_view(self, bird: Bird) -> bool:
        w, h = size(bird.sprite(self.utf8))
        left = round(bird.x) - w // 2
        top = round(bird.y + bird.bob()) - h
        return left < self.scene.width and left + w > 0 and top < self.scene.height and top + h > 0

    def perched(self) -> list[Bird]:
        return [b for b in self.birds if b.state == PERCHED]

    def chattiness(self, bird: Bird) -> float:
        """How likely a bird is to call, this second. Day birds sing their hearts out at dawn."""
        rate = bird.species.chattiness
        if self.clock.phase == DAWN and bird.species.active == DAYTIME:
            rate *= DAWN_CHORUS
        return rate * (0.5 if self.weather.current.rain else 1.0)

    def on_screen(self, bird: Bird) -> bool:
        return 0 <= bird.x < self.scene.width and bird.y >= 0

    # ---- per frame --------------------------------------------------------

    def update(self, dt: float, clock_dt: float | None = None) -> None:
        """Move everything on by `dt` seconds; the time of day by `clock_dt`, if given."""
        clock_dt = min(dt if clock_dt is None else clock_dt, 0.5)
        dt = min(dt, 0.5)  # don't teleport birds after a stall
        self.last_dt = dt
        self.t += dt
        self.clock.update(clock_dt)
        if self.weather.update(dt):
            self.startle(THUNDER)
        for bird in list(self.birds):
            bird.update(dt)
            if bird in self.birds and self.rng.random() < self.chattiness(bird) * dt:
                self.say(bird, self.rng.choice(bird.species.calls))
        for rule in events.TICK_RULES:
            rule(self)
        for call in self.calls:
            call.age += dt
            call.y -= CALL_RISE * dt
        self.calls = [c for c in self.calls if c.age < CALL_SECONDS]

        if self.autospawn:
            self._spawn_timer -= dt
            if self._spawn_timer <= 0:
                self._spawn_timer = self.rng.uniform(1.5, 5.0) / self.weather.current.activity
                if len(self.birds) < self.max_birds:
                    self.spawn_random()

    def draw(self, canvas: Canvas) -> None:
        # Perched birds first, so anything flying passes in front of them.
        for bird in sorted(self.birds, key=lambda b: b.state != PERCHED):
            sprite = bird.sprite(self.utf8)
            w, h = size(sprite)
            left = round(bird.x) - w // 2
            top = round(bird.y + bird.bob()) - h
            canvas.sprite(left, top, sprite, colors=bird.paint())
        if self.show_calls:
            for call in self.calls:
                canvas.text(call.x, round(call.y), call.text, call.color)
