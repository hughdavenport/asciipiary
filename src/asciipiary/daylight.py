"""Time of day: a fast cycle, your real clock, or one fixed part of the day.

Without a location, dawn, day, dusk and night start at the usual hours.
With one, they follow today's real sunrise and sunset there (see solar.py).
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta

from .moon import Moon, moon_at
from .solar import sun_times
from .species import DAWN, DAY, DUSK, NIGHT

# When each part of the day starts, in hours, when there's no location.
STARTS = [(DAWN, 5.0), (DAY, 7.0), (DUSK, 18.0), (NIGHT, 20.0)]
# Where a fixed time sits within its part of the day.
MIDDLES = {DAWN: 6.0, DAY: 12.0, DUSK: 19.0, NIGHT: 23.0}
TWILIGHT = 0.75  # hours either side of sunrise and sunset that count as dawn and dusk

Starts = list[tuple[str, float]]


def starts_for(sunrise: float, sunset: float) -> Starts:
    """When each part of the day starts, given sunrise and sunset.

    The hours may fall outside 0-24 (dawn before midnight, night after it): phase_of
    reads them round the clock.
    """
    if sunset - sunrise >= 24:
        return [(DAY, 0.0)]  # midnight sun
    if sunset <= sunrise:
        return [(NIGHT, 0.0)]  # polar night
    return [
        (DAWN, sunrise - TWILIGHT),
        (DAY, sunrise + TWILIGHT),
        (DUSK, sunset - TWILIGHT),
        (NIGHT, sunset + TWILIGHT),
    ]


def phase_of(hour: float, starts: Starts = STARTS) -> str:
    """Which part of the day an hour falls in, reading the starts round the clock."""
    around = sorted((start % 24, name) for name, start in starts)
    phase = around[-1][1]  # before the first start of the day, it's whatever began last night
    for start, name in around:
        if hour >= start:
            phase = name
    return phase


def _utc_offset(moment: datetime) -> float:
    offset = (moment if moment.tzinfo else moment.astimezone()).utcoffset()
    return offset.total_seconds() / 3600 if offset else 0.0


@dataclass
class Clock:
    mode: str = "cycle"  # "cycle" (a whole day every day_length seconds), "clock" (real time), "fixed"
    hour: float = 6.0  # starts at dawn, so you hear the chorus
    day_length: float = 600.0
    now: Callable[[], datetime] = field(default=datetime.now)
    location: tuple[float, float] | None = None  # (lat, lon): follow real sunrise and sunset there
    starts: Starts = field(default_factory=lambda: list(STARTS))
    sun: tuple[float, float] = (6.0, 19.0)  # today's sunrise and sunset (sunset may be past 24)
    _sun_day: date | None = field(default=None, repr=False)
    days_on: int = 0  # whole days the cycle has run past today (so the moon moves on)

    @classmethod
    def from_option(
        cls, option: str, day_length: float = 600.0, location: tuple[float, float] | None = None
    ) -> "Clock":
        """From a --time value: cycle, clock, or dawn/day/dusk/night to stay there."""
        if option not in ("cycle", "clock", *MIDDLES):
            raise ValueError(f"unknown time {option!r}")
        mode = option if option in ("cycle", "clock") else "fixed"
        clock = cls(mode=mode, day_length=day_length, location=location)
        clock.update(0.0)
        if mode == "fixed":
            clock.hour = clock.middle(option)
        elif mode == "cycle":
            clock.hour = dict(clock.starts).get(DAWN, clock.hour)
        return clock

    @property
    def phase(self) -> str:
        return phase_of(self.hour, self.starts)

    @property
    def sunrise(self) -> float:
        return self.sun[0]

    @property
    def sunset(self) -> float:
        """Always later than sunrise, so it may be past 24."""
        return self.sun[1]

    @property
    def rate(self) -> float:
        """How many times faster than real time the day runs (in the cycle)."""
        return 86400 / self.day_length

    def set_rate(self, rate: float) -> None:
        """Run the day at `rate` times real time, carrying on from the time it is now.

        Real time, or a time that was standing still, starts running at the new pace.
        """
        self.day_length = 86400 / rate
        if self.mode == "fixed" or (self.mode == "clock" and rate != 1):
            self.mode = "cycle"

    def middle(self, phase: str) -> float:
        """A time in the middle of a part of the day."""
        if self.location is None or len(self.starts) < 4:
            return MIDDLES[phase]
        hours = dict(self.starts)
        names = [name for name, _ in self.starts]
        following = hours[names[(names.index(phase) + 1) % len(names)]]
        if following < hours[phase]:
            following += 24
        return ((hours[phase] + following) / 2) % 24

    def update(self, dt: float) -> None:
        if self.mode == "cycle":
            hour = self.hour + 24 * dt / self.day_length
            self.days_on += int(hour // 24)
            self.hour = hour % 24
        elif self.mode == "clock":
            now = self.now()
            self.hour = now.hour + now.minute / 60 + now.second / 3600
        if self.location is not None:
            self._follow_the_sun()

    def _follow_the_sun(self) -> None:
        """Recompute today's sunrise and sunset, once a day."""
        assert self.location is not None
        now = self.now()
        if now.date() != self._sun_day:
            self._sun_day = now.date()
            self.sun = sun_times(now.date(), *self.location, utc_offset=_utc_offset(now))
            self.starts = starts_for(*self.sun)

    def moon(self) -> Moon:
        """The moon now: tonight's real one, or, in the cycle, today's moved on a day a day."""
        now = self.now()
        if self.mode == "clock":
            return moon_at(now)
        day = now.date() + timedelta(days=self.days_on)
        return moon_at(datetime.combine(day, time(0), tzinfo=now.tzinfo) + timedelta(hours=self.hour))

    def skip(self) -> None:
        """Jump to the start of the next part of the day (or its middle, if fixed).

        Real time can't be skipped, so the clock switches to the cycle from there.
        """
        names = [name for name, _ in self.starts]
        following = names[(names.index(self.phase) + 1) % len(names)]
        if self.mode == "fixed":
            self.hour = self.middle(following)
        else:
            self.mode = "cycle"
            self.hour = dict(self.starts)[following] % 24

    def label(self, utf8: bool = False) -> str:
        """ "14:20 day", with how fast time runs when it's not real time: "14:20 day ×3"."""
        minutes = int(self.hour * 60) % (24 * 60)
        text = f"{minutes // 60:02d}:{minutes % 60:02d} {self.phase}"
        if self.mode == "cycle":
            text += f" {'×' if utf8 else 'x'}{self.rate:g}"
        return text
