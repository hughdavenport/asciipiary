"""Helpers for sprites, which are just lists of strings (one per row).

Sprites are drawn facing right. Left-facing versions come from mirror(), so
you only ever draw a bird once.
"""

from collections.abc import Sequence

Sprite = list[str]

_SWAP = str.maketrans("()<>/\\[]{}`'╱╲", ")(><\\/][}{'`╲╱")


def size(rows: Sequence[str]) -> tuple[int, int]:
    """(width, height) of a sprite."""
    return max((len(r) for r in rows), default=0), len(rows)


def mirror(rows: Sequence[str]) -> Sprite:
    """Flip a sprite left-to-right, turning brackets and slashes around too."""
    width, _ = size(rows)
    return [r.ljust(width)[::-1].translate(_SWAP) for r in rows]
