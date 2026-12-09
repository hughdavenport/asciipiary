"""The moon's phase, worked out locally from the date. No network.

Good to an hour or so, which is plenty for drawing it:
- the phase comes from the mean synodic month, counted from a known new moon;
- the distance (for supermoons) from the three biggest terms of the lunar theory;
- a blue moon is the second full moon in a calendar month.
"""

import math
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

SYNODIC = 29.530588853  # days from new moon to new moon
NEW_MOON = datetime(2000, 1, 6, 18, 14, tzinfo=UTC)  # a known new moon
J2000 = datetime(2000, 1, 1, 12, 0, tzinfo=UTC)
SUPERMOON_KM = 362_000  # a full moon closer than this is a supermoon

PHASES = [
    "new",
    "waxing crescent",
    "first quarter",
    "waxing gibbous",
    "full",
    "waning gibbous",
    "last quarter",
    "waning crescent",
]


@dataclass(frozen=True)
class Moon:
    age: float  # days since new moon
    super: bool = False
    blue: bool = False

    @property
    def phase(self) -> str:
        return PHASES[int((self.age / SYNODIC) * 8 + 0.5) % 8]

    @property
    def lit(self) -> float:
        """How much of the disc is lit, 0 (new) to 1 (full)."""
        return (1 - math.cos(2 * math.pi * self.age / SYNODIC)) / 2

    @property
    def waxing(self) -> bool:
        return self.age < SYNODIC / 2

    @property
    def name(self) -> str:
        if self.phase != "full":
            return f"{self.phase} moon"
        if self.super and self.blue:
            return "super blue moon"
        return "supermoon" if self.super else "blue moon" if self.blue else "full moon"

    @classmethod
    def showing(cls, phase: str) -> "Moon":
        """A moon in a named phase (or "supermoon" / "blue moon"), for showing on demand."""
        if phase == "supermoon":
            return cls(SYNODIC / 2, super=True)
        if phase == "blue moon":
            return cls(SYNODIC / 2, blue=True)
        return cls(PHASES.index(phase) * SYNODIC / 8)


def distance_km(when: datetime) -> float:
    d = (when - J2000).total_seconds() / 86400
    elongation = math.radians(297.850 + 12.190749 * d)
    anomaly = math.radians(134.963 + 13.064993 * d)
    return (
        385_000.6
        - 20_905.4 * math.cos(anomaly)
        - 3_699.1 * math.cos(2 * elongation - anomaly)
        - 2_956.0 * math.cos(2 * elongation)
    )


def moon_at(when: datetime) -> Moon:
    """The moon at a moment (naive times are taken as local)."""
    when = when.astimezone(UTC)
    age = ((when - NEW_MOON).total_seconds() / 86400) % SYNODIC
    full_at = when + timedelta(days=SYNODIC / 2 - age)  # this lunation's full moon
    previous_full = full_at - timedelta(days=SYNODIC)
    return Moon(
        age=age,
        super=distance_km(full_at) < SUPERMOON_KM,
        blue=(previous_full.year, previous_full.month) == (full_at.year, full_at.month),
    )
