"""Live weather from Open-Meteo (https://open-meteo.com): free, no key, no account.

Only used when asked for (--weather live, or --live). What leaves the
machine: the location, rounded to two decimal places (about a kilometre),
in an HTTPS request to one fixed host, every 15 minutes. Nothing else.
Redirects are refused, so it can't be sent on anywhere else.

Fetching happens on a background thread so a slow network never stalls the
animation. Responses are size-capped and read defensively: only two numeric
fields are used, and anything unexpected is ignored. If fetching fails, the
weather goes back to wandering by itself and the status bar says "offline".
"""

import json
import math
import ssl
import threading
import urllib.request
from collections.abc import Callable
from typing import IO
from urllib.parse import urlencode

API = "https://api.open-meteo.com/v1/forecast"
USER_AGENT = "asciiviary (terminal bird scene)"
TIMEOUT = 10.0  # seconds
MAX_BYTES = 1 << 16  # a real response is well under 1 KB
EVERY = 15 * 60.0  # seconds between readings
RETRY = 5 * 60.0  # seconds before trying again after a failure
WINDY_KMH = 40.0  # dry weather this windy shows as "windy"

# WMO weather codes (https://open-meteo.com/en/docs) to our kinds of weather.
CODES: dict[int, str] = {
    **dict.fromkeys((0, 1), "clear"),
    **dict.fromkeys((2, 3), "cloudy"),
    **dict.fromkeys((45, 48), "fog"),
    **dict.fromkeys((51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82), "rain"),
    **dict.fromkeys((71, 73, 75, 77, 85, 86), "snow"),
    **dict.fromkeys((95, 96, 99), "storm"),
}


def request_url(lat: float, lon: float) -> str:
    query = urlencode(
        {
            "latitude": f"{lat:.2f}",
            "longitude": f"{lon:.2f}",
            "current": "weather_code,wind_speed_10m",
            "wind_speed_unit": "kmh",
        }
    )
    return f"{API}?{query}"


def read_capped(stream: IO[bytes], limit: int = MAX_BYTES) -> bytes:
    """Read a response, refusing anything bigger than `limit`."""
    data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError("response too large")
    return data


class _NoRedirects(urllib.request.HTTPRedirectHandler):
    """Refuse redirects, so the location only ever goes to API's host, over HTTPS."""

    def redirect_request(self, *args: object, **kwargs: object) -> None:
        return None  # urllib then raises HTTPError for the 30x


def opener() -> urllib.request.OpenerDirector:
    context = ssl.create_default_context()  # verifies certificates and hostnames
    return urllib.request.build_opener(_NoRedirects(), urllib.request.HTTPSHandler(context=context))


def fetch(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with opener().open(request, timeout=TIMEOUT) as response:
        if response.status != 200:
            raise OSError(f"HTTP {response.status}")
        return read_capped(response)


def kind_from(payload: object) -> str | None:
    """Our kind of weather from an Open-Meteo response, or None if it doesn't make sense."""
    if not isinstance(payload, dict):
        return None
    current = payload.get("current")
    if not isinstance(current, dict):
        return None
    code = current.get("weather_code")
    if not isinstance(code, int) or isinstance(code, bool) or code not in CODES:
        return None
    kind = CODES[code]
    wind = current.get("wind_speed_10m")
    windy = (
        isinstance(wind, (int, float))
        and not isinstance(wind, bool)
        and math.isfinite(wind)
        and 0 <= wind < 500
        and wind >= WINDY_KMH
    )
    if windy and kind in ("clear", "cloudy"):
        return "windy"
    return kind


class LiveWeather:
    """Keeps the latest reading for a location, fetched in the background."""

    def __init__(
        self,
        lat: float,
        lon: float,
        fetch: Callable[[str], bytes] = fetch,
        every: float = EVERY,
    ) -> None:
        self.url = request_url(lat, lon)
        self.fetch = fetch
        self.every = every
        self.kind: str | None = None  # the latest good reading
        self.ok: bool | None = None  # None until the first try; False if the latest try failed
        self.thread: threading.Thread | None = None
        self._stop = threading.Event()

    def poll_once(self) -> None:
        try:
            kind = kind_from(json.loads(self.fetch(self.url)))
        except Exception:  # offline, timeout, bad TLS, bad JSON, too big: all just "no reading"
            kind = None
        if kind is not None:
            self.kind = kind
        self.ok = kind is not None

    def start(self) -> None:
        self.thread = threading.Thread(target=self._run, name="live-weather", daemon=True)
        self.thread.start()

    def stop(self) -> None:
        self._stop.set()

    def _run(self) -> None:
        while not self._stop.is_set():
            self.poll_once()
            self._stop.wait(self.every if self.ok else min(self.every, RETRY))
