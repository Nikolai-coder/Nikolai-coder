"""Real 3D objects inside an SVG, with no script and no picture file.

GitHub shows an SVG but never runs code in it, so nothing can be computed on
the visitor's side. The objects are therefore turned here, at build time: each
one is posed a few dozen times, lit, projected and written out as flat polygons.
The poses are laid side by side on a strip, and one CSS ``steps()`` animation
slides that strip past a window, exactly like film.

Axes: x right, y up, z towards the viewer. Colours are quantized to four bits
per channel; that is what gives the facets their console look, and it also lets
neighbouring faces of the same shade share a single path.
"""

from __future__ import annotations

import math
from typing import Callable, Iterable

from .svg import n, tag

Vec = tuple[float, float, float]
Face = tuple[list[Vec], str, float, int]  # corners, colour, glow 0..1, layer (higher is drawn later)
Solid = list[Face]
TAU = math.tau

# Layers from here up hold faces that never cover one another (a convex body, a
# flat disc). Their order is irrelevant, so all faces of one shade share a path.
FREE = 100


# -- vectors ------------------------------------------------------------------

def _sub(a: Vec, b: Vec) -> Vec:
    return a[0] - b[0], a[1] - b[1], a[2] - b[2]


def _cross(a: Vec, b: Vec) -> Vec:
    return a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]


def _dot(a: Vec, b: Vec) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _unit(a: Vec) -> Vec:
    size = math.sqrt(_dot(a, a)) or 1.0
    return a[0] / size, a[1] / size, a[2] / size


def _normal(points: list[Vec]) -> Vec:
    """Newell's method: works for any planar polygon, even with collinear corners."""
    x = y = z = 0.0
    for a, b in zip(points, points[1:] + points[:1]):
        x += (a[1] - b[1]) * (a[2] + b[2])
        y += (a[2] - b[2]) * (a[0] + b[0])
        z += (a[0] - b[0]) * (a[1] + b[1])
    return _unit((x, y, z))


def _centre(points: Iterable[Vec]) -> Vec:
    points = list(points)
    k = len(points)  # fsum, because the plain sum() of floats rounds differently before Python 3.12
    return math.fsum(p[0] for p in points) / k, math.fsum(p[1] for p in points) / k, math.fsum(p[2] for p in points) / k


# -- moving things about --------------------------------------------------------

def move(solid: Solid, x: float = 0, y: float = 0, z: float = 0, rx: float = 0, ry: float = 0, rz: float = 0,
         s: float | Vec = 1.0) -> Solid:
    """Scale, turn (about z, then x, then y) and shift. Angles in radians."""
    cx, sx, cy, sy, cz, sz = (f(a) for a in (rx, ry, rz) for f in (math.cos, math.sin))
    kx, ky, kz = (s, s, s) if isinstance(s, (int, float)) else s
    out = []
    for points, colour, glow, layer in solid:
        turned = []
        for px, py, pz in points:
            px, py, pz = px * kx, py * ky, pz * kz
            px, py = px * cz - py * sz, px * sz + py * cz
            py, pz = py * cx - pz * sx, py * sx + pz * cx
            px, pz = px * cy + pz * sy, -px * sy + pz * cy
            turned.append((px + x, py + y, pz + z))
        out.append((turned, colour, glow, layer))
    return out


def lift(solid: Solid, layer: int) -> Solid:
    """Put every face of ``solid`` on a layer of its own."""
    return [(points, colour, glow, layer) for points, colour, glow, _ in solid]


def outward(solid: Solid, centre: Vec | None = None) -> Solid:
    """Wind every face so that it looks away from ``centre``."""
    if centre is None:
        centre = _centre(p for points, *_ in solid for p in points)
    out = []
    for points, colour, glow, layer in solid:
        if _dot(_normal(points), _sub(_centre(points), centre)) < 0:
            points = points[::-1]
        out.append((points, colour, glow, layer))
    return out


# -- shapes ----------------------------------------------------------------------

def box(w: float, h: float, d: float, colour: str, glow: float = 0, at: Vec = (0, 0, 0), front: str | None = None,
        front_glow: float | None = None) -> Solid:
    x, y, z = w / 2, h / 2, d / 2
    a, b = at[0], at[1]
    c = at[2]
    corner = lambda i, j, k: (a + i * x, b + j * y, c + k * z)
    faces = [
        [corner(-1, 1, 1), corner(-1, -1, 1), corner(1, -1, 1), corner(1, 1, 1)],
        [corner(1, 1, -1), corner(1, -1, -1), corner(-1, -1, -1), corner(-1, 1, -1)],
        [corner(1, 1, 1), corner(1, -1, 1), corner(1, -1, -1), corner(1, 1, -1)],
        [corner(-1, 1, -1), corner(-1, -1, -1), corner(-1, -1, 1), corner(-1, 1, 1)],
        [corner(-1, 1, -1), corner(-1, 1, 1), corner(1, 1, 1), corner(1, 1, -1)],
        [corner(-1, -1, 1), corner(-1, -1, -1), corner(1, -1, -1), corner(1, -1, 1)],
    ]
    solid = [(face, colour, glow, 0) for face in faces]
    if front:
        solid[0] = (faces[0], front, glow if front_glow is None else front_glow, 0)
    return solid


def prism(outline: list[tuple[float, float]], depth: float, colour: str, glow: float = 0, side: str | None = None,
          bevel: float = 0) -> Solid:
    """Extrude a convex outline along z, centred on z=0, optionally with bevelled edges front and back."""
    k = len(outline)
    mx, my = math.fsum(p[0] for p in outline) / k, math.fsum(p[1] for p in outline) / k
    z = depth / 2

    def ring(shrink: float, at: float) -> list[Vec]:
        out = []
        for px, py in outline:
            dx, dy = mx - px, my - py
            size = math.hypot(dx, dy) or 1
            out.append((px + dx / size * shrink, py + dy / size * shrink, at))
        return out

    rings = [ring(bevel, z), ring(0, z - bevel), ring(0, -z + bevel), ring(bevel, -z)] if bevel \
        else [ring(0, z), ring(0, -z)]
    solid: Solid = [(rings[0], colour, glow, 0), (rings[-1][::-1], colour, glow, 0)]
    for a, b in zip(rings, rings[1:]):
        for i in range(k):
            j = (i + 1) % k
            solid.append(([a[i], b[i], b[j], a[j]], side or colour, glow, 0))
    return outward(solid, (mx, my, 0))


def lathe(profile: list[tuple[float, float]], sides: int, colour: str | list[str], glow: float = 0,
          phase: float = 0, caps: bool = True) -> Solid:
    """Turn a (radius, height) profile about the y axis. ``colour`` may give one colour per band."""
    rings = [[(r * math.sin(TAU * i / sides + phase), y, r * math.cos(TAU * i / sides + phase)) for i in range(sides)]
             for r, y in profile]
    solid: Solid = []
    for band, (a, b) in enumerate(zip(rings, rings[1:])):
        shade = colour if isinstance(colour, str) else colour[band % len(colour)]
        for i in range(sides):
            j = (i + 1) % sides
            face = [p for p in (a[i], a[j], b[j], b[i])]
            face = [p for q, p in enumerate(face) if p not in face[:q]]  # a pole collapses quads into triangles
            if len(face) > 2:
                solid.append((face, shade, glow, 0))
    if not caps:  # an open band, such as the rim of a disc
        return outward(solid)
    for ring, shade in ((rings[0], colour if isinstance(colour, str) else colour[0]),
                        (rings[-1], colour if isinstance(colour, str) else colour[-1])):
        if len(set(ring)) > 2:
            solid.append((ring, shade, glow, 0))
    return outward(solid)


def tube(path: list[Vec], radii: float | list[float], sides: int, colour: str | list[str], glow: float = 0) -> Solid:
    """Sweep a polygon along a path. ``colour`` may give one colour per segment."""
    k = len(path)
    radii = [radii] * k if isinstance(radii, (int, float)) else radii
    rings = []
    reference = (0.0, 0.0, 1.0)
    for i, p in enumerate(path):
        ahead = _unit(_sub(path[min(i + 1, k - 1)], path[max(i - 1, 0)]))
        side = _cross(ahead, reference)
        if _dot(side, side) < 1e-4:
            side = _cross(ahead, (0.0, 1.0, 0.0))
        side = _unit(side)
        up = _cross(side, ahead)
        rings.append([tuple(p[a] + radii[i] * (math.cos(TAU * q / sides) * side[a] + math.sin(TAU * q / sides) * up[a])
                            for a in range(3)) for q in range(sides)])
    solid: Solid = []
    for s, (a, b) in enumerate(zip(rings, rings[1:])):
        shade = colour if isinstance(colour, str) else colour[s % len(colour)]
        part = [([a[i], a[(i + 1) % sides], b[(i + 1) % sides], b[i]], shade, glow, 0) for i in range(sides)]
        solid += outward(part, _centre(a + b))
    for ring, other, shade in ((rings[0], rings[1], colour if isinstance(colour, str) else colour[0]),
                               (rings[-1], rings[-2], colour if isinstance(colour, str) else colour[-1])):
        solid += outward([(ring, shade, glow, 0)], _centre(other))
    return solid


def ball(radius: float, detail: int, colour: str, glow: float = 0, warp: Callable[[Vec], float] | None = None,
         paint: Callable[[Vec], tuple[str, float] | str] | None = None) -> Solid:
    """Icosphere. ``warp`` scales the radius by direction, ``paint`` picks a colour by direction."""
    g = (1 + math.sqrt(5)) / 2
    v = [_unit(p) for p in ((-1, g, 0), (1, g, 0), (-1, -g, 0), (1, -g, 0), (0, -1, g), (0, 1, g), (0, -1, -g),
                            (0, 1, -g), (g, 0, -1), (g, 0, 1), (-g, 0, -1), (-g, 0, 1))]
    tris = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6),
            (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10),
            (8, 6, 7), (9, 8, 1)]
    faces = [[v[i] for i in t] for t in tris]
    for _ in range(detail):
        finer = []
        for a, b, c in faces:
            ab, bc, ca = (_unit(tuple((p[i] + q[i]) / 2 for i in range(3))) for p, q in ((a, b), (b, c), (c, a)))
            finer += [[a, ab, ca], [ab, b, bc], [ca, bc, c], [ab, bc, ca]]
        faces = finer
    solid: Solid = []
    for face in faces:
        shade, light = colour, glow
        if paint:
            picked = paint(_unit(_centre(face)))
            shade, light = picked if isinstance(picked, tuple) else (picked, glow)
        solid.append(([tuple(c * radius * (warp(p) if warp else 1.0) for c in p) for p in face], shade, light, 0))
    return outward(solid, (0, 0, 0))


# -- light and camera -----------------------------------------------------------------

def _channels(colour: str) -> Vec:
    colour = colour.lstrip("#")
    return tuple(int(colour[i:i + 2], 16) / 255 for i in (0, 2, 4))


def hexed(colour: Vec) -> str:
    """Four bits per channel, the short CSS form."""
    return "#" + "".join(f"{min(15, max(0, round(c * 15))):x}" for c in colour)


class Studio:
    """A fixed camera, a warm key light and a coloured rim light."""

    def __init__(self, width: float, height: float, scale: float, rim: str = "#FF2E4D", distance: float = 7.0,
                 middle: tuple[float, float] | None = None, key: float = 0.86, ambient: float = 0.40) -> None:
        self.width, self.height = width, height
        self.scale = scale  # user units per world unit at z = 0
        self.distance = distance
        self.cx, self.cy = middle or (width / 2, height / 2)
        self.rim = _channels(rim)
        self.key, self.ambient = key, ambient
        self.towards_key = _unit((-0.45, 0.75, 0.62))
        self.towards_rim = _unit((0.95, 0.10, -0.10))
        self.halfway = _unit((-0.24, 0.42, 0.88))  # between the key light and the camera

    def _shade(self, colour: str, normal: Vec, glow: float) -> str:
        base = _channels(colour)
        lit = self.ambient + self.key * max(0.0, _dot(normal, self.towards_key)) + 0.10 * normal[1]
        edge = max(0.0, _dot(normal, self.towards_rim)) ** 1.4 * 0.75
        spark = max(0.0, _dot(normal, self.halfway)) ** 26 * 0.34  # facets flash as they turn past the light
        out = []
        for c, r in zip(base, self.rim):
            shaded = c * lit + r * edge * (0.35 + 0.65 * c) + spark
            out.append(shaded * (1 - glow) + c * glow)
        return hexed(out)

    def frame(self, solid: Solid) -> str:
        """Project one pose and return its paths, coordinates in tenths of a unit."""
        drawn = []
        for points, colour, glow, layer in solid:
            normal = _normal(points)
            middle = _centre(points)
            toward = (-middle[0], -middle[1], self.distance - middle[2])
            if _dot(normal, toward) <= 0:
                continue  # faces away from the camera
            flat = []
            for x, y, z in points:
                k = self.scale * self.distance / (self.distance - z) * 10
                flat.append((round(self.cx * 10 + x * k), round(self.cy * 10 - y * k)))
            depth = math.dist(middle, (0, 0, self.distance))
            drawn.append((layer, -depth, flat, self._shade(colour, normal, glow)))
        drawn.sort(key=lambda item: item[:2])

        batches: list[tuple[str, list[tuple[int, int, int, int]], list[str]]] = []
        free: dict[tuple[int, str], tuple] = {}
        for layer, _, flat, shade in drawn:
            xs, ys = [p[0] for p in flat], [p[1] for p in flat]
            extent = (min(xs), min(ys), max(xs), max(ys))
            if extent[2] - extent[0] < 3 or extent[3] - extent[1] < 3:
                if (extent[2] - extent[0]) + (extent[3] - extent[1]) < 6:
                    continue  # smaller than a pixel
            home = free.get((layer, shade))
            for batch in reversed(batches[-24:]) if home is None and layer < FREE else ():
                if batch[0] == shade:
                    home = batch
                    break
                if any(extent[0] < b[2] and extent[2] > b[0] and extent[1] < b[3] and extent[3] > b[1]
                       for b in batch[1]):
                    break  # something of another shade was painted here since: order matters
            if home is None:
                home = (shade, [], [])
                batches.append(home)
                if layer >= FREE:
                    free[layer, shade] = home
            home[1].append(extent)
            home[2].append(_relative(flat))
        return "".join(f'<path color="{shade}" d="{"".join(data)}"/>' for shade, _, data in batches)


def _relative(points: list[tuple[int, int]]) -> str:
    """Closed path data with relative segments; a minus sign doubles as a separator."""
    x, y = points[0]
    data = f"M{x} {y}l"
    numbers = []
    for px, py in points[1:]:
        numbers += [px - x, py - y]
        x, y = px, py
    text = ""
    for value in numbers:
        text += str(value) if (value < 0 or not text) else f" {value}"
    return data + text + "z"


FACET_CSS = ".fx path{fill:currentColor;stroke:currentColor;stroke-width:5;stroke-linejoin:round}"


def film(name: str, poses: list[str], x: float, y: float, width: float, height: float, seconds: float) -> tuple[str, str]:
    """Lay the poses on a strip and pull it past a window. Returns (markup, css)."""
    count = len(poses)
    cells = "".join(f'<g transform="translate({n(i * width * 10)} 0)">{pose}</g>' if i else f"<g>{pose}</g>"
                    for i, pose in enumerate(poses))
    strip = f'<g class="{name} fx" >{cells}</g>'.replace(" >", ">")
    window = tag("svg", strip, x=n(x), y=n(y), width=n(width), height=n(height),
                 viewBox=f"0 0 {n(width * 10)} {n(height * 10)}")
    css = (f"@keyframes {name}{{to{{transform:translateX({n(-width * 10 * count)}px)}}}}"
           f".{name}{{animation:{name} {n(seconds)}s steps({count}) infinite}}") if count > 1 else ""
    return window, css
