"""Named colours. Species and scenery refer to these by name.

Each entry is (curses colour number, bold). The numbers are the standard 8
ANSI colours, so this works on any colour terminal without curses imported:
0 black, 1 red, 2 green, 3 yellow, 4 blue, 5 magenta, 6 cyan, 7 white, -1 default.
"""

PALETTE: dict[str, tuple[int, bool]] = {
    "default": (-1, False),
    "brown": (3, False),
    "gold": (3, True),
    "red": (1, False),
    "orange": (1, True),
    "green": (2, False),
    "leaf": (2, True),
    "blue": (4, True),
    "navy": (4, False),
    "cyan": (6, False),
    "white": (7, True),
    "grey": (7, False),
    "purple": (5, False),
    "pink": (5, True),
}

NAMES = list(PALETTE)


def color(name: str) -> int:
    """The colour id used on a Canvas for a palette name."""
    return NAMES.index(name)
