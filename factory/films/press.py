"""Turn rendered frames into the films the README shows.

Pixels are enlarged without smoothing and every film gets the plate's cut
corners, so the browser only ever scales down and the picture stays crisp.
"""

from __future__ import annotations

import io
import pathlib

import numpy as np
from PIL import Image

EDGE, RED = (58, 40, 86), (255, 46, 77)


def _hex(code: str) -> np.ndarray:
    return np.array([int(code[i:i + 2], 16) for i in (1, 3, 5)], np.float32)


def frame(img: np.ndarray, main: str, second: str, cut: int = 9) -> np.ndarray:
    """Cut the corners at 45 degrees, light the edge and add the maker's mark. Works on unscaled pixels."""
    h, w = img.shape[:2]
    y, x = np.mgrid[0:h, 0:w]
    corner = np.minimum.reduce([x + y, (w - 1 - x) + y, x + (h - 1 - y), (w - 1 - x) + (h - 1 - y)])
    inset = np.minimum(np.minimum.reduce([x, y, w - 1 - x, h - 1 - y]), corner - cut)
    out = np.dstack([img, np.full((h, w), 255, np.uint8)])
    t = (x / w + y / h) / 2
    a, e, b = _hex(main), np.array(EDGE, np.float32), _hex(second)
    k = np.clip(t / .42, 0, 1)[..., None]
    lit = a * (1 - k) + e * k
    k = np.clip((t - .68) / .32, 0, 1)[..., None]
    lit = lit * (1 - k) + b * k
    rim = (inset >= 0) & (inset < 1.5)
    out[rim, :3] = lit[rim].astype(np.uint8)
    mark = (x + y >= cut + 6) & (x + y <= cut + 7) & (x >= 3) & (y >= 3)
    out[mark, :3] = RED
    out[inset < 0] = 0
    return out


def press(frames: list[np.ndarray], target: pathlib.Path, scale: int, quality: int, colours: tuple[str, str],
          hold: int = 0, ms: int = 50) -> None:
    """Encode a loop at ``ms`` per frame. ``hold`` keeps the last picture on screen that much longer."""
    films = []
    for picture in frames:
        im = Image.fromarray(frame(picture, *colours), "RGBA")
        films.append(im.resize((im.width * scale, im.height * scale), Image.NEAREST))
    times = [ms] * len(films)
    times[-1] += hold
    data = io.BytesIO()
    if len(films) == 1:
        films[0].save(data, "WEBP", quality=quality, method=6)
    else:
        films[0].save(data, "WEBP", save_all=True, append_images=films[1:], duration=times, loop=0, quality=quality,
                      method=5, minimize_size=False, allow_mixed=False)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data.getvalue())
    print(f"{target.name:22s} {films[0].width}x{films[0].height}  {len(films):3d} frames  {len(data.getvalue()) / 1024:7.0f} KB", flush=True)
