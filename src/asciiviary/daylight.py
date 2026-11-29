"""Time of day: a fast cycle, your real clock, or one fixed part of the day."""

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime

from .species import DAWN, DAY, DUSK, NIGHT

# When each part of the day starts, in hours.
STARTS = [(DAWN, 5.0), (DAY, 7.0), (DUSK, 18.0), (NIGHT, 20.0)]
# Where a fixed time sits within its part of the day.
MIDDLES = {DAWN: 6.0, DAY: 12.0, DUSK: 19.0, NIGHT: 23.0}


def phase_of(hour: float) -> str:
    phase = NIGHT
    for name, start in STARTS:
        if hour >= start:
            phase = name
    return phase


@dataclass
class Clock:
    mode: str = "cycle"  # "cycle" (a whole day every day_length seconds), "clock" (real time), "fixed"
    hour: float = 6.0  # starts at dawn, so you hear the chorus
    day_length: float = 600.0
    now: Callable[[], datetime] = field(default=datetime.now)

    @classmethod
    def from_option(cls, option: str, day_length: float = 600.0) -> "Clock":
        """From a --time value: cycle, clock, or dawn/day/dusk/night to stay there."""
        if option == "cycle":
            return cls(mode="cycle", day_length=day_length)
        if option == "clock":
            clock = cls(mode="clock", day_length=day_length)
            clock.update(0.0)
            return clock
        if option in MIDDLES:
            return cls(mode="fixed", hour=MIDDLES[option], day_length=day_length)
        raise ValueError(f"unknown time {option!r}")

    @property
    def phase(self) -> str:
        return phase_of(self.hour)

    def update(self, dt: float) -> None:
        if self.mode == "cycle":
            self.hour = (self.hour + 24 * dt / self.day_length) % 24
        elif self.mode == "clock":
            now = self.now()
            self.hour = now.hour + now.minute / 60 + now.second / 3600

    def skip(self) -> None:
        """Jump to the start of the next part of the day (or its middle, if fixed).

        Real time can't be skipped, so the clock switches to the cycle from there.
        """
        names = [name for name, _ in STARTS]
        following = names[(names.index(self.phase) + 1) % len(names)]
        if self.mode == "fixed":
            self.hour = MIDDLES[following]
        else:
            self.mode = "cycle"
            self.hour = dict(STARTS)[following]

    def label(self) -> str:
        minutes = int(self.hour * 60) % (24 * 60)
        return f"{minutes // 60:02d}:{minutes % 60:02d} {self.phase}"
