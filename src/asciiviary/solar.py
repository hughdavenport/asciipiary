"""Sunrise and sunset, worked out locally from the date and a location.

Uses NOAA's simplified solar equations: good to a few minutes, which is
plenty for deciding when the birds go to bed. No network involved.
"""

import math
from datetime import date


def sun_times(day: date, lat: float, lon: float, utc_offset: float) -> tuple[float, float]:
    """(sunrise, sunset) as local hours. Polar night gives (12, 12); midnight sun gives (0, 24).

    Sunrise is within 0-24; sunset is sunrise plus the length of the day, so it can be
    past 24 (a sunset after midnight), but it's always later than sunrise.
    """
    g = 2 * math.pi / 365 * (day.timetuple().tm_yday - 1)
    eqtime = 229.18 * (
        0.000075
        + 0.001868 * math.cos(g)
        - 0.032077 * math.sin(g)
        - 0.014615 * math.cos(2 * g)
        - 0.040849 * math.sin(2 * g)
    )
    decl = (
        0.006918
        - 0.399912 * math.cos(g)
        + 0.070257 * math.sin(g)
        - 0.006758 * math.cos(2 * g)
        + 0.000907 * math.sin(2 * g)
        - 0.002697 * math.cos(3 * g)
        + 0.00148 * math.sin(3 * g)
    )
    phi = math.radians(lat)
    cos_ha = math.cos(math.radians(90.833)) / (math.cos(phi) * math.cos(decl)) - math.tan(phi) * math.tan(decl)
    if cos_ha > 1:
        return (12.0, 12.0)  # the sun never rises
    if cos_ha < -1:
        return (0.0, 24.0)  # the sun never sets
    ha = math.degrees(math.acos(cos_ha))
    rise = ((720 - 4 * (lon + ha) - eqtime) / 60 + utc_offset) % 24
    return (rise, rise + 8 * ha / 60)  # the sun is up for 8 * ha minutes


def parse_location(text: str) -> tuple[float, float]:
    """ "lat,lon" in decimal degrees, e.g. "-41.29,174.78". Raises ValueError for anything else."""
    parts = text.split(",")
    if len(parts) != 2:
        raise ValueError("expected lat,lon")
    lat, lon = (float(p.strip()) for p in parts)
    if not (math.isfinite(lat) and math.isfinite(lon)):
        raise ValueError("lat,lon must be numbers")
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError("lat must be -90..90 and lon -180..180")
    return (lat, lon)
