"""Colours and tempo.

One world, one palette: the last light over a volcanic coast, club lasers and
chrome. The plates are opaque, so they look the same whether the visitor uses
GitHub in light or in dark.
"""

from __future__ import annotations

from dataclasses import dataclass

NIGHT, DEEP, PANEL, EDGE = "#07040D", "#0E0817", "#1A1029", "#3A2856"
BONE, HAZE, DUST = "#F6EFE6", "#B9ABD6", "#8A7AAE"
RED, EMBER, GOLD, LIME = "#FF2E4D", "#FF7A2F", "#FFC93C", "#C8FF3D"
CYAN, BLUE, VIOLET, PINK = "#2BE4FF", "#4F7BFF", "#9B5CFF", "#FF3FA4"

MONO = 'ui-monospace,SFMono-Regular,"SF Mono",Menlo,Consolas,"Liberation Mono",monospace'

# The page runs at 100 beats per minute. A beat is 0.6 s, a bar 2.4 s, and every
# animation on every plate lasts a whole number of beats.
BEAT = 0.6
BAR = 4 * BEAT


@dataclass(frozen=True)
class Glow:
    """The two lights a plate is lit with."""

    main: str
    second: str


GLOWS = {
    "violet": Glow(VIOLET, EMBER),
    "pink": Glow(PINK, CYAN),
    "lime": Glow(LIME, CYAN),
    "gold": Glow(GOLD, RED),
    "red": Glow(RED, VIOLET),
    "cyan": Glow(CYAN, VIOLET),
}


def mix(a: str, b: str, k: float) -> str:
    """Blend two hex colours; ``k`` is the share of ``b``."""
    pair = [[int(c.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)] for c in (a, b)]
    return "#" + "".join(f"{round(x + (y - x) * k):02x}" for x, y in zip(*pair))
