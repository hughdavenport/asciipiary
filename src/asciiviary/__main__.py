import argparse
import curses
import locale
import os

from .app import run
from .habitats import HABITATS
from .weather import KINDS


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="asciiviary",
        description="An ASCII aviary: birds fly in, perch, sing, and scatter. Press ? for keys.",
    )
    parser.add_argument("-u", "--utf8", action="store_true", help="use Unicode characters for nicer scenery")
    parser.add_argument(
        "--scene", choices=[h.name for h in HABITATS], default="meadow", help="where to start (s cycles)"
    )
    parser.add_argument(
        "--weather",
        choices=["random"] + [w.name for w in KINDS],
        default="random",
        help="random wanders with the scene; anything else stays put (w cycles, a goes random)",
    )
    parser.add_argument(
        "--time",
        choices=["cycle", "clock", "dawn", "day", "dusk", "night"],
        default="cycle",
        help="cycle runs a fast day; clock follows yours; or stay at one time (t skips ahead)",
    )
    parser.add_argument(
        "--day-length", type=float, default=10.0, help="minutes for a whole day in the cycle (default 10)"
    )
    parser.add_argument(
        "--screensaver",
        action="store_true",
        help="a new scene each day, and no status bar (keys still work; ? for help)",
    )
    parser.add_argument("--seed", type=int, help="seed for a repeatable scene and birds")
    parser.add_argument("--fps", type=float, default=15.0, help="frames per second (default 15)")
    parser.add_argument("--max-birds", type=int, default=20, help="most birds that turn up by themselves")
    parser.add_argument("--no-spawn", action="store_true", help="only birds you call in with keys")
    parser.add_argument("--mute", action="store_true", help="start with bird calls hidden")
    args = parser.parse_args()

    locale.setlocale(locale.LC_ALL, "")  # lets curses draw UTF-8
    os.environ.setdefault("ESCDELAY", "25")  # don't make Esc wait a whole second
    try:
        curses.wrapper(
            run,
            fps=max(1.0, min(60.0, args.fps)),
            seed=args.seed,
            utf8=args.utf8,
            autospawn=not args.no_spawn,
            max_birds=args.max_birds,
            show_calls=not args.mute,
            habitat=args.scene,
            weather=args.weather,
            time=args.time,
            day_length=max(0.1, args.day_length) * 60,
            screensaver=args.screensaver,
        )
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
