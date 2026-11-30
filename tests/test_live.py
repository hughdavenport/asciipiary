"""Live weather. None of these tests touch the network: responses are fed in directly."""

import io
import json
import random
import threading
from urllib.parse import parse_qs, urlsplit

import pytest

from asciiviary.live import MAX_BYTES, LiveWeather, kind_from, read_capped, request_url
from asciiviary.scene import Scene
from asciiviary.weather import WeatherSystem

SAMPLE = {
    "latitude": 51.5,
    "longitude": 0.0,
    "current_units": {"weather_code": "wmo code", "wind_speed_10m": "km/h"},
    "current": {
        "time": "2026-11-30T12:00",
        "interval": 900,
        "weather_code": 61,
        "wind_speed_10m": 12.4,
        "is_day": 1,
    },
}


def test_request_url_only_sends_a_rounded_location_over_https() -> None:
    url = request_url(51.476852, -0.000500)
    parts = urlsplit(url)
    assert (parts.scheme, parts.netloc, parts.path) == ("https", "api.open-meteo.com", "/v1/forecast")
    query = parse_qs(parts.query)
    assert query["latitude"] == ["51.48"] and query["longitude"] == ["-0.00"]
    assert set(query) == {"latitude", "longitude", "current", "wind_speed_unit"}


@pytest.mark.parametrize(
    ("code", "wind", "kind"),
    [
        (0, 5, "clear"),
        (1, 5, "clear"),
        (2, 5, "cloudy"),
        (3, 5, "cloudy"),
        (45, 5, "fog"),
        (48, 5, "fog"),
        (51, 5, "rain"),
        (63, 5, "rain"),
        (81, 5, "rain"),
        (71, 5, "snow"),
        (86, 5, "snow"),
        (95, 5, "storm"),
        (99, 5, "storm"),
        (0, 45, "windy"),
        (3, 45, "windy"),
        (61, 45, "rain"),  # wet beats windy
    ],
)
def test_weather_codes_map_to_our_kinds(code: int, wind: float, kind: str) -> None:
    payload = {"current": {"weather_code": code, "wind_speed_10m": wind}}
    assert kind_from(payload) == kind


def test_sample_response() -> None:
    assert kind_from(SAMPLE) == "rain"


@pytest.mark.parametrize(
    "payload",
    [
        None,
        [],
        "rain",
        {},
        {"current": "x"},
        {"current": {}},
        {"current": {"weather_code": "61"}},
        {"current": {"weather_code": True}},
        {"current": {"weather_code": 12345}},
        {"current": {"weather_code": -1}},
        {"current": {"weather_code": 1.5}},
    ],
)
def test_anything_unexpected_is_ignored(payload: object) -> None:
    assert kind_from(payload) is None


@pytest.mark.parametrize("wind", ["40", float("nan"), float("inf"), -50, None, [1]])
def test_odd_wind_values_are_ignored_not_trusted(wind: object) -> None:
    assert kind_from({"current": {"weather_code": 0, "wind_speed_10m": wind}}) == "clear"


def test_read_capped_refuses_huge_responses() -> None:
    assert read_capped(io.BytesIO(b"x" * 10), limit=10) == b"x" * 10
    with pytest.raises(ValueError):
        read_capped(io.BytesIO(b"x" * 11), limit=10)
    assert MAX_BYTES <= 1 << 16


def responses(*items: object) -> "list[object]":
    return list(items)


def make_live(*replies: object) -> LiveWeather:
    """A LiveWeather whose fetches return (or raise) the given replies in turn."""
    queue = list(replies)

    def fetch(url: str) -> bytes:
        reply = queue.pop(0) if queue else OSError("no more replies")
        if isinstance(reply, BaseException):
            raise reply
        return reply if isinstance(reply, bytes) else json.dumps(reply).encode()

    return LiveWeather(51.48, 0.0, fetch=fetch)


def test_poll_reads_the_weather_and_remembers_failures() -> None:
    live = make_live(SAMPLE, OSError("offline"), b"not json", b"[]")
    live.poll_once()
    assert (live.kind, live.ok) == ("rain", True)
    for _ in range(3):
        live.poll_once()
        assert live.kind == "rain"  # the last good reading sticks
        assert not live.ok


def test_background_thread_polls_and_stops_promptly() -> None:
    polled = threading.Event()

    def fetch(url: str) -> bytes:
        polled.set()
        return json.dumps(SAMPLE).encode()

    live = LiveWeather(51.48, 0.0, fetch=fetch, every=3600)
    live.start()
    assert polled.wait(timeout=5)
    live.stop()
    assert live.thread is not None
    live.thread.join(timeout=5)
    assert not live.thread.is_alive()
    assert live.kind == "rain"


def test_weather_follows_live_readings_until_you_pick_one() -> None:
    scene = Scene(100, 30, utf8=False, rng=random.Random(1))
    live = make_live(SAMPLE)
    ws = WeatherSystem(scene, random.Random(1), live=live)
    assert ws.label().endswith("(fetching)")
    live.poll_once()
    ws.update(0.1)
    assert ws.current.name == "rain"
    assert ws.label() == "rain (live)"
    ws.next_kind()
    assert ws.fixed and ws.label().endswith("(fixed)")
    ws.auto()
    ws.update(0.1)
    assert ws.current.name == "rain" and ws.label() == "rain (live)"


def test_weather_says_when_live_readings_fail() -> None:
    scene = Scene(100, 30, utf8=False, rng=random.Random(1))
    live = make_live(OSError("offline"))
    ws = WeatherSystem(scene, random.Random(1), live=live)
    live.poll_once()
    ws.update(0.1)
    assert ws.label().endswith("(offline)")


def test_redirects_are_refused_so_the_location_only_goes_to_open_meteo() -> None:
    import urllib.error
    import urllib.request
    import urllib.response
    from email.message import Message

    from asciiviary.live import opener

    followed: list[str] = []

    class FakeServer(urllib.request.BaseHandler):
        """Stands in for the network: the API answers with a redirect elsewhere."""

        handler_order = 100  # ahead of the real HTTPS handler

        def https_open(self, req: urllib.request.Request) -> urllib.response.addinfourl:
            headers = Message()
            headers["Location"] = "http://example.invalid/?latitude=51.48"
            response = urllib.response.addinfourl(io.BytesIO(b""), headers, req.full_url, code=302)
            response.msg = "Found"  # type: ignore[attr-defined]  # urllib reads it; the stubs don't say so
            return response

        def http_open(self, req: urllib.request.Request) -> urllib.response.addinfourl:
            followed.append(req.full_url)
            response = urllib.response.addinfourl(io.BytesIO(b"{}"), Message(), req.full_url, code=200)
            response.msg = "OK"  # type: ignore[attr-defined]
            return response

    director = opener()
    director.add_handler(FakeServer())
    with pytest.raises(urllib.error.HTTPError) as error:
        director.open(request_url(51.48, 0.0), timeout=1)
    assert error.value.code == 302
    assert not followed
