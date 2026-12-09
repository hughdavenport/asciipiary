import argparse
import curses
import locale
import math
import os
import sys
from collections.abc import Sequence
from typing import Any

from .app import MOON_SHOWS, run
from .habitats import HABITATS
from .live import LiveWeather
from .solar import parse_location
from .weather import KINDS


def _location(text: str) -> tuple[float, float]:
    try:
        return parse_location(text)
    except ValueError as e:
        raise argparse.ArgumentTypeError(f"{e} (e.g. -41.29,174.78)") from e


def _number(text: str) -> float:
    """A float that's a real, finite number: no inf or nan."""
    try:
        value = float(text)
    except ValueError as e:
        raise argparse.ArgumentTypeError(f"{text!r} isn't a number") from e
    if not math.isfinite(value):
        raise argparse.ArgumentTypeError(f"{text!r} isn't a usable number")
    return value


def _slug(name: str) -> str:
    """A moon's name as typed on the command line: "waxing crescent" -> "waxing-crescent"."""
    return name.replace(" ", "-")


def _is_the_question(arg: str) -> bool:
    """ "you call this a moon?", give or take "that", the question marks, spacing and capitals."""
    words = arg.lower().replace("?", " ").split()
    return words in (["you", "call", "this", "a", "moon"], ["you", "call", "that", "a", "moon"])


def _join_location(argv: Sequence[str]) -> list[str]:
    """Turn `--location -41.29,174.78` into `--location=-41.29,174.78`.

    Southern latitudes start with "-", which argparse would otherwise read as an option.
    """
    out: list[str] = []
    it = iter(argv)
    for arg in it:
        if arg == "--location":
            value = next(it, None)
            out.append("--location" if value is None else f"--location={value}")
        else:
            out.append(arg)
    return out


def options_from(argv: Sequence[str] | None = None) -> dict[str, Any]:
    """Parse the command line into the options for the app."""
    parser = argparse.ArgumentParser(
        prog="asciipiary",
        allow_abbrev=False,  # --loc would slip past _join_location
        description="An ASCII apiary: bees fly in, perch, sing, and scatter. Press ? for keys.",
    )
    parser.add_argument("-u", "--utf8", action="store_true", help="use Unicode characters for nicer scenery")
    parser.add_argument(
        "--scene", choices=[h.name for h in HABITATS], default="meadow", help="where to start (s cycles)"
    )
    parser.add_argument(
        "--weather",
        choices=["random", "live"] + [w.name for w in KINDS],
        default="random",
        help="random wanders with the scene; live follows the real weather at --location (fetched from "
        "open-meteo.com); anything else stays put. w cycles, a lets it go again",
    )
    parser.add_argument(
        "--time",
        choices=["cycle", "clock", "dawn", "day", "dusk", "night"],
        default="cycle",
        help="cycle runs a fast day; clock follows yours; or stay at one time (t skips ahead)",
    )
    parser.add_argument(
        "--day-length", type=_number, default=10.0, help="minutes for a whole day in the cycle (default 10)"
    )
    parser.add_argument(
        "--time-speed",
        type=_number,
        metavar="N",
        help="the day runs N times faster than real time (e.g. 3); bees aren't hurried. [ and ] change it",
    )
    parser.add_argument(
        "--location",
        type=_location,
        metavar="LAT,LON",
        help="where you are, for real sunrise and sunset (worked out locally) and --weather live",
    )
    parser.add_argument(
        "--live",
        action="store_true",
        help="follow today for real at --location: your clock, the real daylight, and the real weather",
    )
    parser.add_argument(
        "--screensaver",
        type=_number,
        nargs="?",
        const=300.0,
        metavar="SECONDS",
        help="every 5 minutes (or SECONDS), a random scene, time of day and weather; b hides the status bar",
    )
    parser.add_argument(
        "--moon",
        choices=[_slug(m) for m in MOON_SHOWS],
        metavar="PHASE",
        help="start with this moon instead of the real one: "
        + ", ".join(_slug(m) for m in MOON_SHOWS)
        + " (o steps on from it)",
    )
    parser.add_argument("--no-sky", action="store_true", help="start with the sky colours off (k toggles)")
    parser.add_argument("--seed", type=int, help="seed for a repeatable scene and bees")
    parser.add_argument("--fps", type=_number, default=15.0, help="frames per second (default 15)")
    parser.add_argument("--max-bees", type=int, default=20, help="most bees that turn up by themselves")
    parser.add_argument("--no-spawn", action="store_true", help="only bees you call in with keys")
    parser.add_argument("--mute", action="store_true", help="start with bee calls hidden")
    # Shh. Ask the right question and the crescent moon gets its star. It's taken out before
    # argparse sees it, so it goes anywhere (even after --screensaver) and stays out of --help.
    argv = list(sys.argv[1:] if argv is None else argv)
    star_in_moon = any(_is_the_question(a) for a in argv)
    args = parser.parse_args(_join_location([a for a in argv if not _is_the_question(a)]))

    if args.live:
        args.time, args.weather = "clock", "live"
    if args.weather == "live" and args.location is None:
        parser.error("live weather needs --location LAT,LON (e.g. --location -41.29,174.78)")

    return dict(
        fps=max(1.0, min(60.0, args.fps)),
        seed=args.seed,
        utf8=args.utf8,
        autospawn=not args.no_spawn,
        max_bees=args.max_bees,
        show_calls=not args.mute,
        habitat=args.scene,
        weather=args.weather,
        time=args.time,
        day_length=max(0.1, args.day_length) * 60,
        screensaver=max(5.0, args.screensaver) if args.screensaver else None,
        location=args.location,
        live_weather=args.weather == "live",
        sky_colours=not args.no_sky,
        star_in_moon=star_in_moon,
        moon=dict((_slug(m), m) for m in MOON_SHOWS).get(args.moon),
        time_speed=max(1.0, min(10_000.0, args.time_speed)) if args.time_speed else None,
        show_list=bool(args.screensaver) or args.live,  # the bees list starts on for these
    )


def main() -> None:
    options = options_from()
    live = None
    if options.pop("live_weather"):
        lat, lon = options["location"]
        live = LiveWeather(lat, lon)
        live.start()

    locale.setlocale(locale.LC_ALL, "")  # lets curses draw UTF-8
    os.environ.setdefault("ESCDELAY", "25")  # don't make Esc wait a whole second
    try:
        curses.wrapper(run, live=live, **options)
    except KeyboardInterrupt:
        pass
    finally:
        if live is not None:
            live.stop()


if __name__ == "__main__":
    main()
