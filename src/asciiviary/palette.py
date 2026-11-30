"""Named colours. Species and scenery refer to these by name.

Each entry is (8-colour number, bold, 256-colour number). The 8-colour
numbers are the standard ANSI ones (0 black, 1 red, 2 green, 3 yellow,
4 blue, 5 magenta, 6 cyan, 7 white, -1 default); terminals with 256 colours
get the richer shade instead. Pick 256-colour numbers from any xterm chart.
"""

PALETTE: dict[str, tuple[int, bool, int]] = {
    "default": (-1, False, -1),
    "brown": (3, False, 94),
    "gold": (3, True, 178),
    "red": (1, False, 160),
    "orange": (1, True, 208),
    "green": (2, False, 28),
    "leaf": (2, True, 34),
    "olive": (2, False, 100),
    "bronze": (3, False, 136),
    "blue": (4, True, 33),
    "navy": (4, False, 24),
    "cyan": (6, False, 37),
    "white": (7, True, 231),
    "grey": (7, False, 248),
    "dark": (0, True, 240),
    "purple": (5, False, 97),
    "pink": (5, True, 211),
    "buff": (3, False, 180),
    "sand": (3, False, 223),
    # The same world after dark (see sky.py).
    "night green": (2, False, 22),
    "night brown": (3, False, 58),
    "night sand": (3, False, 95),
    "night grey": (0, True, 238),
    "night white": (7, False, 250),
    "night blue": (4, False, 17),
    "glow": (6, True, 87),  # glow-worms
    # Sky backgrounds (see sky.py): kept muted, so the birds stand out against them.
    # Bold means nothing for a background.
    "sky high": (4, False, 24),
    "sky day": (4, False, 67),
    "sky dusk": (4, False, 60),
    "sky pink": (5, False, 96),
    "sky glow": (5, False, 95),
    "sky night": (0, False, 233),
    "sky grey": (0, False, 239),
    "sky storm": (0, False, 237),
    "sky flash": (7, False, 231),
    "moon blue": (6, True, 153),
    "moon dark": (0, False, 16),  # the moon's unlit side, as a background
    "moon light": (7, False, 255),  # its lit side, as a background (ASCII mode)
}

NAMES = list(PALETTE)

# One-letter codes for paint masks on sprites (see species.py). A space or
# "." in a mask means "the species' main colour".
PAINT: dict[str, str] = {
    "w": "white",
    "k": "grey",
    "K": "dark",
    "n": "brown",
    "y": "gold",
    "b": "buff",
    "r": "red",
    "o": "orange",
    "g": "green",
    "G": "leaf",
    "l": "olive",
    "z": "bronze",
    "B": "blue",
    "N": "navy",
    "c": "cyan",
    "p": "purple",
    "P": "pink",
    "s": "sand",
}


def color(name: str) -> int:
    """The colour id used on a Canvas for a palette name."""
    return NAMES.index(name)
