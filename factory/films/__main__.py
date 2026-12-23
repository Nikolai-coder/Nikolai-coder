"""Render the films of the page.

    python3 -m factory.films              every film, desktop and phone
    python3 -m factory.films title ko     only these

Unlike the plates, films hold no figures, so the daily build never touches
them. Rendering needs gcc, numpy, opencv-python and Pillow, and takes about
three minutes on two cores.
"""

from __future__ import annotations

import multiprocessing as mp
import pathlib
import sys

from . import boss, title
from .press import press

ASSETS = pathlib.Path(__file__).resolve().parents[2] / "assets" / "films"

SUNSET, ARENA = ("#FF3FA4", "#FF7A2F"), ("#2BE4FF", "#FF2E4D")  # the two lights on the rim of each picture

# name: (frames, take every n-th, milliseconds each, extra hold at the end, still frame, rim)
FILMS = {
    "title": (title.FRAMES, 1, 50, 0, 1, SUNSET),
    **{name: (length, 2, 100, 0 if name == "idle" else 1200, still, ARENA)
       for (name, length), still in zip(boss.SCENES.items(), (0, 50, 40, 52, 66))},
}


def _shoot(job: tuple[str, int, str]):
    name, frame, layout = job
    return title.render(frame, layout) if name == "title" else boss.render(name, frame, layout)


def main(wanted: list[str]) -> int:
    unknown = set(wanted) - set(FILMS)
    if unknown:
        print(f"No such film: {', '.join(sorted(unknown))}. There are: {', '.join(FILMS)}")
        return 1
    with mp.Pool() as pool:
        for name in wanted or FILMS:
            length, step, ms, hold, still, rim = FILMS[name]
            for layout in ("wide", "tall"):
                frames = pool.map(_shoot, [(name, f, layout) for f in range(0, length, step)])
                press(frames, ASSETS / f"{name}.{layout}.webp", 4, 28, rim, hold, ms)
                press([_shoot((name, still, layout))], ASSETS / f"{name}.{layout}.still.webp", 4, 60, rim)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
