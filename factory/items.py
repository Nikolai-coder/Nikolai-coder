"""The objects on the cards: one collectible per project, one shadow per sealed project.

Every function takes the position in its loop, ``t`` from 0 to 1, and returns a
solid. A loop is one bar of the page's tempo, so whatever moves here moves on
the same beat as everything else. Loops close because each motion either comes
back to where it started or turns by exactly one step of the object's symmetry.
"""

from __future__ import annotations

import math
from typing import Callable

from .solid import FREE, Solid, ball, box, lathe, lift, move, outward, prism, tube

TAU = math.tau

BONE, INK, SLATE = "#F6EFE6", "#120B1A", "#3A2C4C"
RED, EMBER, GOLD = "#FF2E4D", "#FF7A2F", "#FFC93C"
VIOLET, CYAN, LIME, PINK, BLUE = "#9B5CFF", "#2BE4FF", "#C8FF3D", "#FF3FA4", "#4F7BFF"

STEMS = [VIOLET, PINK, EMBER, GOLD, LIME, CYAN]  # one colour per source


def beat(t: float, decay: float = 4.0, per_loop: int = 4) -> float:
    """1 on every beat, falling until the next."""
    return math.exp(-decay * ((t * per_loop) % 1.0))


def wave(t: float, turns: int = 1, phase: float = 0.0) -> float:
    return math.sin(TAU * (t * turns + phase))


def cut_square(w: float, h: float, cut: float) -> list[tuple[float, float]]:
    """The Factory's plate shape, centred on the origin."""
    x, y = w / 2, h / 2
    return [(-x + cut, y), (-x, y - cut), (-x, -y + cut), (-x + cut, -y), (x - cut, -y), (x, -y + cut), (x, y - cut),
            (x - cut, y)]


def horns(spread: float, height: float, length: float, thick: float, curl: float = 0.6, z: float = 0.0,
          colours: tuple[str, str] = ("#FF2A3F", "#8E0F24")) -> Solid:
    solid: Solid = []
    steps = 4
    for side in (-1, 1):
        path, radii, tones = [], [], []
        for i in range(steps + 1):
            k = i / steps
            path.append((side * (spread + curl * length * math.sin(k * 2.1) * 0.55), height + length * k, z - 0.1 * k * k))
            radii.append(max(0.012, thick * (1 - k) ** 0.8))
            tones.append(colours[0] if k < 0.6 else colours[1])
        solid += tube(path, radii, 6, tones)
    return solid


# -- one object per project --------------------------------------------------------------

def stems(t: float) -> Solid:
    """DIAVLOWAV. A song standing in a circle, split into six coloured sources."""
    count, radius = 30, 1.62
    solid: Solid = []
    pump = beat(t, 3.2)
    for i in range(count):
        a = TAU * (i + t) / count  # each bar walks to its neighbour's place in one loop
        around = (a / TAU) % 1.0
        level = 0.42 + 0.30 * math.sin(a * 5 + 1.0) + 0.22 * math.sin(a * 11 + 2.2) + 0.16 * math.sin(a * 17)
        level = max(0.12, level) * (0.62 + 0.55 * pump) + 0.10 * math.sin(a * 3 + TAU * t)
        height = max(0.16, 0.30 + 1.05 * level)
        colour = STEMS[int(around * 6) % 6]
        bar = box(0.20, height, 0.20, colour, 0.18, at=(0, height / 2 - 0.55, radius))
        solid += move(bar, ry=a)
    plinth = lathe([(1.98, -0.55), (1.98, -0.66), (1.80, -0.80)], 30, [SLATE, "#241A32"])
    solid += lift(plinth, -1)
    gem = [(0.0, 0.62), (0.40, 0.0), (0.0, -0.62)]
    solid += move(lathe(gem, 4, [RED, "#C4102F"], 0.25), y=0.42 + 0.08 * wave(t), ry=TAU / 4 * t, s=1 + 0.16 * pump)
    return move(solid, rx=0.52, y=-0.12)


def _brain(p) -> float:
    x, y, z = p
    fold = 0.075 * math.sin(9 * y + 5 * z) + 0.06 * math.sin(11 * z - 7 * y + 3 * x)
    crease = 0.20 * math.exp(-((x / 0.16) ** 2)) * (1 if y > -0.35 else 0)
    return (1.0 + fold - crease) * (0.86 if y < -0.45 else 1.0)


_BRAIN = ball(1.0, 2, PINK, 0.12, warp=_brain,
              paint=lambda p: "#FF7DB8" if (math.sin(9 * p[1] + 5 * p[2]) + math.sin(8 * p[0])) > 0 else "#E8468F")


def loop(t: float) -> Solid:
    """DIAVLO MIND. A devil's brain inside a gyroscope; the outer ring is the seven step loop."""
    solid: Solid = []
    pump = beat(t, 3.6)
    mind = lift(move(_BRAIN, s=(0.62, 0.56, 0.72)), FREE) + lift(horns(0.26, 0.40, 0.52, 0.13), FREE + 1)
    solid += move(mind, ry=0.55 * wave(t), rx=0.18, y=0.03 * wave(t, 2), s=1 + 0.07 * pump)

    def split(ring: Solid) -> Solid:
        """The half of a ring that passes behind the brain is painted before it, the rest after."""
        return [(points, colour, glow, 0 if math.fsum(p[2] for p in points) < 0 else FREE + 2)
                for points, colour, glow, _ in ring]

    def hoop(radius: float, width: float, thick: float, colours: list[str], glow: float = 0.0) -> Solid:
        count = len(colours)
        out: Solid = []
        for i, colour in enumerate(colours):
            a0, a1 = TAU * i / count, TAU * (i + 1) / count
            ring = []
            for a in (a0, a1):
                ring.append([(math.cos(a) * r, math.sin(a) * r, z) for r, z in
                             ((radius, width / 2), (radius + thick, width / 2), (radius + thick, -width / 2),
                              (radius, -width / 2))])
            faces = [([ring[0][q], ring[0][(q + 1) % 4], ring[1][(q + 1) % 4], ring[1][q]], colour, glow, 0)
                     for q in range(4)]
            out += outward(faces, ((ring[0][0][0] + ring[1][2][0]) / 2, (ring[0][0][1] + ring[1][2][1]) / 2, 0))
        return out

    solid += split(move(hoop(1.10, 0.18, 0.08, [CYAN, CYAN, "#1690B8"] * 6), rx=TAU / 2 * t + 0.5, rz=0.4))
    solid += split(move(hoop(1.38, 0.16, 0.08, [VIOLET, VIOLET, "#5A34A8"] * 6), ry=-TAU / 2 * t + 0.9))
    now = int(t * 7) % 7
    face: Solid = hoop(1.72, 0.10, 0.05, ["#6A5490"] * 21)
    for i in range(7):
        a = math.pi / 2 - TAU * i / 7
        on = i == now
        face += move(ball(0.20 if on else 0.13, 0, EMBER if on else BONE, 0.9 if on else 0.15),
                     x=math.cos(a) * 1.745, y=math.sin(a) * 1.745)
    solid += split(move(face, ry=0.30 * wave(t, 1, 0.1), rx=-0.12))
    return solid


def _spectrum(h: float, bright: float) -> str:
    """Hue wheel as hex; ``h`` in turns."""
    out = []
    for shift in (0.0, 1 / 3, 2 / 3):
        out.append(0.5 + 0.5 * math.cos(TAU * (h + shift)))
    return "#" + "".join(f"{int(255 * min(1, (0.25 + 0.75 * c) * bright)):02x}" for c in out)


def transport(t: float) -> Solid:
    """DIAVLO PLAYER. A disc that throws rainbows and a play button you want to press."""
    solid: Solid = []
    sectors = 36
    bands = [(0.62, 1.08, 0.0), (1.08, 1.58, 0.20)]
    for i in range(sectors):
        a0, a1 = TAU * i / sectors, TAU * (i + 1) / sectors
        middle = (a0 + a1) / 2 + 0.5 * wave(t)
        fan = max(0.0, math.cos(2 * middle + 0.6)) ** 2.0
        for r0, r1, shift in bands:
            colour = _spectrum(middle * 2 / TAU + shift + t, 0.52 + 0.62 * fan)
            quad = [(math.cos(a0) * r0, math.sin(a0) * r0, 0.04), (math.cos(a0) * r1, math.sin(a0) * r1, 0.04),
                    (math.cos(a1) * r1, math.sin(a1) * r1, 0.04), (math.cos(a1) * r0, math.sin(a1) * r0, 0.04)]
            solid.append((quad, colour, 0.80, FREE))
    rim = lathe([(1.58, 0.05), (1.68, 0.05), (1.68, -0.05)], 40, BONE, 0.15, caps=False)
    solid += move(rim, rx=math.pi / 2)
    hub = [(math.cos(TAU * i / 20) * 0.62, math.sin(TAU * i / 20) * 0.62, 0.045) for i in range(20)]
    solid.append((hub, "#241634", 0.0, FREE))
    for i in range(3):  # marks on the label, so the spin is visible
        solid += lift(move(box(0.15, 0.06, 0.02, LIME, 0.8, at=(0.49, 0, 0.07)), rz=-TAU / 3 * (i + t)), FREE + 1)
    disc = move(solid, ry=-0.42 + 0.16 * wave(t), rx=0.30 + 0.10 * wave(t, 1, 0.25))
    pump = beat(t, 3.6)
    play = prism([(-0.36, 0.52), (-0.36, -0.52), (0.58, 0.0)], 0.40, LIME, 0.12, side="#6FA31A", bevel=0.09)
    play = move(play, z=0.86, x=0.04, ry=-0.30 + 0.35 * wave(t, 1, 0.1), rx=0.12, s=1.0 + 0.16 * pump)
    return disc + lift(play, FREE + 2)


def _crate(size: float, wood: str, frame: str, mark: str | None = GOLD) -> Solid:
    """A supply crate: recessed panels, bolted frame, a stencil on every side."""
    half = size / 2
    bar = size * 0.13
    solid: Solid = []
    for turn in range(4):
        side: Solid = [([(-half, half, half), (-half, -half, half), (half, -half, half), (half, half, half)], wood, 0, FREE)]
        for x0, y0, x1, y1 in ((-half, half - bar, half, half), (-half, -half, half, -half + bar),
                               (-half, -half + bar, -half + bar, half - bar), (half - bar, -half + bar, half, half - bar)):
            z = half + size * 0.035
            side.append(([(x0, y1, z), (x0, y0, z), (x1, y0, z), (x1, y1, z)], frame, 0, FREE + 1))
        if mark:  # the AV pair of the wordmark, as four slanted strokes
            m, z = size * 0.165, half + size * 0.012
            for x0, y0, x1, y1 in ((-1.75, -1, -1.0, 1), (-1.0, 1, -0.25, -1), (0.0, 1, 0.75, -1), (0.75, -1, 1.5, 1)):
                corners = [(x0, y0), (x1, y1), (x1 + 0.52, y1), (x0 + 0.52, y0)]
                side += outward([([(x * m - 0.13 * m, y * m, z) for x, y in corners], mark, 0.35, FREE + 2)], (0, 0, -9))
        solid += move(side, ry=TAU / 4 * turn)
    lid = [([(-half, half, half), (half, half, half), (half, half, -half), (-half, half, -half)], frame, 0, FREE + 1),
           ([(-half, -half, -half), (half, -half, -half), (half, -half, half), (-half, -half, half)], frame, 0, FREE)]
    return solid + lid


def drop(t: float) -> Solid:
    """DIAVLO DROP. The beat arrives by air."""
    swing = 0.20 * wave(t)
    gores = 12
    canopy: Solid = []
    profile = [(0.0, 1.0), (0.52, 0.90), (0.96, 0.62), (1.24, 0.22), (1.30, -0.06)]
    for band, ((r0, y0), (r1, y1)) in enumerate(zip(profile, profile[1:])):
        for i in range(gores):
            a0, a1 = TAU * i / gores, TAU * (i + 1) / gores
            colour = GOLD if i % 2 else "#FF5A2F"
            top = [(math.sin(a) * r0, y0, math.cos(a) * r0) for a in (a0, a1)]
            low = [(math.sin(a) * r1, y1 - (0.0 if band < 3 else 0.0), math.cos(a) * r1) for a in (a0, a1)]
            face = [top[0], low[0], low[1], top[1]] if r0 else [top[0], low[0], low[1]]
            canopy.append((face, colour, 0.12, 1))
            if band == 3:  # the inside, seen past the near edge
                canopy.append((face[::-1], "#5A1420", 0.0, -2))
    turned = move(canopy, ry=TAU / 6 * t, y=0.78)
    cords: Solid = []
    for i in range(gores):
        a = TAU * i / gores + TAU / 6 * t
        x, z = math.sin(a) * 1.30, math.cos(a) * 1.30
        foot = (0.10 * math.sin(a), -0.62, 0.10 * math.cos(a))
        w = 0.014
        cords.append(([(x - w, 0.72, z), (foot[0] - w, foot[1], foot[2]), (foot[0] + w, foot[1], foot[2]), (x + w, 0.72, z)],
                      BONE, 0.45, 0))
    crate = move(_crate(1.02, "#6B3FA8", "#3E2170"), y=-1.16, ry=0.5 + 0.45 * wave(t, 1, 0.12))
    return move(turned + cords + crate, y=0.34, rz=swing, x=-0.40 * swing, rx=0.16)


def bubble(t: float) -> Solid:
    """DIAVLOCORD. A chat bubble with horns, headphones and something to say."""
    pump = beat(t, 3.4)
    solid = prism(cut_square(2.35, 1.62, 0.36), 0.78, RED, 0.05, side="#A80F2B", bevel=0.13)
    tail = prism([(-0.62, -0.70), (-0.86, -1.28), (-0.10, -0.70)], 0.46, "#D61A38", 0.0, side="#8E0F24")
    solid += tail
    for i in range(3):  # typing
        hop = max(0.0, math.sin(TAU * (t * 2 - i * 0.13))) ** 1.5
        solid += lift(move(ball(0.17, 0, BONE, 0.35), x=(i - 1) * 0.56, y=0.02 + 0.22 * hop, z=0.50), 2)
    solid += horns(0.62, 0.74, 0.72, 0.19, 0.7, colours=(BONE, "#FFB9A8"))
    arc = [(math.sin(a) * 1.36, 0.10 + math.cos(a) * 1.02, -0.02) for a in [(-1.45 + 2.9 * i / 8) for i in range(9)]]
    solid += lift(tube(arc, 0.085, 4, "#6A5490"), -1)
    for side in (-1, 1):
        cup = lathe([(0.0, 0.20), (0.30, 0.20), (0.40, 0.10), (0.40, -0.10), (0.30, -0.18)], 10,
                    [CYAN, "#4A3568", "#4A3568", "#4A3568"], 0.12)
        solid += move(cup, x=side * 1.36, y=-0.02, rz=-side * math.pi / 2)
    return move(solid, ry=0.52 * wave(t), rx=0.10 + 0.08 * wave(t, 1, 0.25), y=0.16 * abs(math.sin(TAU * t * 2)) - 0.02,
                s=1 + 0.045 * pump)


def crate(t: float) -> Solid:
    """Anything new that has no object of its own yet."""
    return move(_crate(1.75, "#5A3A8C", "#8B5CF6"), ry=TAU / 4 * t + 0.4, rx=0.42, y=0.08 * wave(t))


def cup(t: float) -> Solid:
    """The trophy. Half a turn per bar, and it is the same from both sides."""
    bowl = [(0.0, -0.30), (0.22, -0.28), (0.52, -0.02), (0.74, 0.44), (0.82, 0.98), (0.90, 1.04)]
    solid = lathe(bowl, 14, ["#FFB01F", "#FFBE2E", "#FFCB3D", "#FFD95E", "#FFEFA8"], 0.30)
    solid = [f for f in solid if math.fsum(p[1] for p in f[0]) / len(f[0]) < 1.03]  # leave the bowl open
    solid += lift(outward(lathe([(0.84, 1.03), (0.0, 0.80)], 14, "#8A5A12", 0.1, caps=False), (0, -9, 0)), -1)
    solid += lathe([(0.16, -0.28), (0.12, -0.62), (0.34, -0.74), (0.46, -0.76)], 14, ["#FFB01F", "#FFCB3D", "#FFD95E"], 0.30, caps=False)
    solid += lathe([(0.52, -0.76), (0.52, -1.12), (0.64, -1.12), (0.64, -1.30)], 14, ["#5A2A8C", "#3E1C66", "#4A2378"], 0.0)
    for side in (-1, 1):
        solid += tube([(side * 0.80, 0.84, 0), (side * 1.22, 0.78, 0), (side * 1.26, 0.34, 0), (side * 0.90, 0.02, 0),
                       (side * 0.60, 0.06, 0)], [0.07, 0.09, 0.09, 0.08, 0.06], 5, "#FFC22E", 0.30)
    star = []
    for i in range(10):
        r = 0.32 if i % 2 == 0 else 0.14
        star.append((math.sin(TAU * i / 10) * r, 0.50 + math.cos(TAU * i / 10) * r))
    for turn in (0, math.pi):  # a star on each face, built from five kites so every piece is convex
        kites: Solid = []
        for i in range(0, 10, 2):
            kites.append(([(0, 0.50, 0.86), (*star[i - 1], 0.84), (*star[i], 0.80), (*star[(i + 1) % 10], 0.84)], "#FFFFFF", 0.65, 2))
        solid += move(outward(kites, (0, 0.5, -9)), ry=turn, rx=0.0)
    return move(solid, ry=TAU / 2 * t, rx=0.20, y=0.10 + 0.05 * wave(t), s=1.0 + 0.04 * beat(t, 3.4))


def guagua(t: float) -> Solid:
    """The bus from the title screen, seen from behind as it leaves, driver still dancing."""
    bounce = 0.035 * abs(wave(t, 2))
    back = 1.6
    solid = lift(box(1.62, 1.16, 3.2, "#D9132F", 0.05, at=(0, 0, 0)), FREE)
    solid += lift(box(1.66, 0.10, 3.24, BONE, 0.0, at=(0, 0.60, 0)), FREE + 1)

    def panel(x0: float, y0: float, x1: float, y1: float, colour: str, glow: float, layer: int, z: float = back + 0.01) -> Solid:
        return [([(x0, y1, z), (x0, y0, z), (x1, y0, z), (x1, y1, z)], colour, glow, FREE + layer)]

    solid += panel(-0.66, 0.02, 0.66, 0.40, "#1A1230", 0.2, 2)
    solid += panel(-0.60, 0.06, 0.10, 0.36, "#4B3AA8", 0.6, 3, back + 0.015)
    solid += panel(-0.36, 0.43, 0.36, 0.55, "#FFB02E", 1.0, 3)
    solid += panel(-0.78, -0.20, 0.78, -0.12, BONE, 0.2, 2)
    solid += panel(-0.80, -0.60, 0.80, -0.44, "#1A1230", 0.1, 2)
    solid += panel(-0.22, -0.40, 0.22, -0.26, "#FFF6D8", 0.4, 3)
    hit = beat(t, 3)
    for side in (-1, 1):
        x0, x1 = sorted((side * 0.76, side * 0.52))
        solid += panel(x0, -0.40, x1, -0.24, "#FF2E4D" if hit < 0.35 else "#FFB9C2", 1.0, 3)
        solid += lift(box(0.26, 0.40, 0.50, INK, 0.0, at=(side * 0.68, -0.66, 1.02)), 1)
        for i in range(5):  # windows with the party showing
            z = 1.30 - i * 0.60
            colour = [PINK, CYAN, LIME, GOLD, VIOLET][(i + int(t * 8)) % 5]
            pane = [(side * 0.82, 0.38, z), (side * 0.82, 0.02, z), (side * 0.82, 0.02, z - 0.46), (side * 0.82, 0.38, z - 0.46)]
            solid += outward([(pane, colour, 0.9, FREE + 2)], (0, 0.2, z))
        solid += lift(box(0.46, 0.62, 0.40, "#241634", 0.1, at=(side * 0.54, 0.98, -0.5)), 2)
    # the driver of the whole thing
    white = "#FFFFFF"
    duck = lathe([(0.10, 0.0), (0.34, 0.10), (0.42, 0.30), (0.33, 0.52), (0.17, 0.70), (0.15, 0.92)], 8, white, 0.22, caps=False)
    duck += move(lathe([(0.12, -0.20), (0.24, -0.04), (0.24, 0.10), (0.10, 0.24)], 8, white, 0.22), y=1.05, z=-0.02 - 0.06 * hit)
    duck += move(horns(0.12, 0.16, 0.34, 0.075), y=1.05)
    for side in (-1, 1):
        duck += move(lathe([(0.0, 0.05), (0.13, 0.05), (0.13, -0.05), (0.0, -0.05)], 8, RED, 0.2), x=side * 0.26, y=1.04, rz=math.pi / 2)
        up = 0.70 + 0.50 * math.cos(TAU * (t * 4 + (0.5 if side > 0 else 0)))
        wing = [([(0, 0.10, 0), (side * 0.62, 0.16, 0), (side * 0.70, 0.0, 0), (side * 0.10, -0.14, 0)], white, 0.25, 0)]
        duck += move(outward(wing, (0, 0, -9)), x=side * 0.28, y=0.46, z=0.05, rz=side * up)
    solid += move(lift(duck, 3), y=0.64 + 0.03 * hit, z=0.35, ry=0.35 * wave(t, 2), s=1.12)
    return move(solid, y=bounce - 0.30, ry=0.30 + 0.05 * wave(t), rx=0.10, rz=0.012 * wave(t, 2))


# -- the sealed ones: shapes without a face -----------------------------------------------------

DARK, DUSK = "#3A2856", "#281A3E"


def egg(t: float) -> Solid:
    profile = [(0.0, 1.32), (0.42, 1.16), (0.76, 0.74), (0.95, 0.18), (0.96, -0.30), (0.78, -0.76), (0.42, -1.06), (0.0, -1.16)]
    solid = lift(lathe(profile, 12, [DARK, DUSK]), FREE)
    zig: Solid = []
    for i in range(12):  # a crack with light behind it
        a0, a1, a2 = (TAU * (i + q) / 12 for q in (0, 0.5, 1))
        r = 0.985
        up, down = 0.40, 0.10
        p = [(math.sin(a) * r, y, math.cos(a) * r) for a, y in ((a0, down), (a1, up), (a2, down), (a2, down - 0.09),
                                                                (a1, up - 0.13), (a0, down - 0.09))]
        zig += [([p[0], p[5], p[4], p[1]], GOLD, 1.0, FREE + 1), ([p[1], p[4], p[3], p[2]], GOLD, 1.0, FREE + 1)]
    zig = outward(zig, (0, 0.2, 0))
    return move(solid + zig, ry=TAU / 12 * t, rz=0.14 * wave(t, 2) * beat(t, 1.2, 2), y=-0.05)


_PLANET = ball(1.0, 1, DARK, 0.0, paint=lambda p: DARK if math.sin(5 * p[0] + 3 * p[1]) > 0 else DUSK)


def planet(t: float) -> Solid:
    """Already hit once."""
    solid: Solid = [face for face in _PLANET]
    gone, kept, wound = [], [], (0.62, 0.52, 0.59)
    for points, colour, glow, layer in solid:
        facing = math.fsum(p[0] * wound[0] + p[1] * wound[1] + p[2] * wound[2] for p in points) / 3
        (gone if facing > 0.76 else kept).append((points, colour, glow, layer))
    core = ball(0.80, 1, "#FF5A2F", 1.0)
    push = 0.26 + 0.10 * beat(t, 2.0, 2)
    chunk = []
    for i, (points, colour, glow, layer) in enumerate(gone):
        far = push * (1 + 0.5 * ((i * 7) % 5) / 5)
        shifted = [tuple(p[a] + far * 1.6 * wound[a] for a in range(3)) for p in points]
        chunk += [(shifted, colour, glow, 1), (shifted[::-1], "#FF5A2F", 0.8, 1)]
    body = lift(move(core, s=0.97), FREE) + lift(kept, FREE + 1) + lift(chunk, FREE + 2)
    return move(body, s=1.16, ry=0.42 * wave(t), rx=0.15, x=-0.08, y=-0.05)


def mask(t: float) -> Solid:
    """DVLBO. All we know is that it has horns."""
    solid = prism(cut_square(1.70, 1.75, 0.50), 0.95, DARK, side=DUSK, bevel=0.16)
    blink = 0.06 if 0.46 < t < 0.52 else 1.0
    for side in (-1, 1):
        eye = [(side * 0.18, 0.02), (side * 0.62, 0.02 + 0.24 * blink), (side * 0.62, -0.16 * blink), (side * 0.26, -0.18 * blink)]
        solid.append(([(x, y, 0.50) for x, y in (eye if side < 0 else eye[::-1])], RED, 1.0, 2))
    solid = [f for f in solid if f[3] != 2] + outward([f for f in solid if f[3] == 2], (0, 0, -5))
    solid += horns(0.48, 0.78, 0.78, 0.20, 0.8, colours=(DARK, "#3A2856"))
    return move(solid, ry=0.50 * wave(t), rx=0.06, y=-0.18)


def screen(t: float) -> Solid:
    """DIAVLO VISUALS. A television left on."""
    solid = box(2.15, 1.62, 0.95, DARK, at=(0, 0, -0.1))
    tube_glass = prism(cut_square(1.46, 1.16, 0.20), 0.12, "#160E24", side=DUSK)
    solid += lift(move(tube_glass, x=-0.22, z=0.42), 1)
    bars = [VIOLET, CYAN, LIME, GOLD, PINK]
    for i, colour in enumerate(bars):
        x0 = -0.86 + i * 0.255
        top = 0.40 * (0.35 + 0.65 * abs(math.sin(TAU * (t * 2 + i * 0.21))))
        solid.append(([(x0, top, 0.50), (x0, -0.42, 0.50), (x0 + 0.21, -0.42, 0.50), (x0 + 0.21, top, 0.50)], colour, 0.95, 2))
    for y in (0.38, 0.06):
        solid.append(([(0.68, y + 0.11, 0.39), (0.68, y - 0.11, 0.39), (0.90, y - 0.11, 0.39), (0.90, y + 0.11, 0.39)],
                      "#6A5490", 0.0, 1))
    for side in (-1, 1):
        solid += tube([(0, 0.80, -0.1), (side * 0.62, 1.50, -0.2)], 0.035, 4, "#4A3568")
    return move(solid, ry=0.46 * wave(t), rx=0.12, y=-0.16)


def joystick(t: float) -> Solid:
    """DIAVLO STUDIO. Something to play with."""
    solid = prism(cut_square(2.0, 1.5, 0.34), 0.62, DARK, side=DUSK, bevel=0.10)
    solid = move(solid, rx=-math.pi / 2, y=-0.72)
    lean_x, lean_z = 0.36 * wave(t), 0.30 * wave(t, 1, 0.25)
    top = (math.sin(lean_x) * 1.25 - 0.36, 0.78, math.sin(lean_z) * 0.9)
    solid += move(lathe([(0.34, -0.40), (0.22, -0.28)], 10, "#4A3568"), x=-0.36)
    solid += lift(tube([(-0.36, -0.36, 0), top], 0.085, 5, "#6A5490"), 1)
    solid += lift(move(ball(0.36, 1, RED, 0.35), *top), 2)
    for i, (x, z) in enumerate(((0.32, 0.18), (0.66, -0.12))):
        press = 0.07 if (t * 4 + i * 0.5) % 1.0 < 0.3 else 0.0
        solid += lift(move(lathe([(0.17, 0.10), (0.17, -0.06)], 8, [CYAN, GOLD][i], 0.55), x=x, y=-0.34 - press, z=z), 1)
    return move(solid, rx=0.42, ry=0.34 * wave(t, 1, 0.4), y=0.02)


def _alien(p) -> float:
    x, y, z = p
    return 1.0 + (0.18 * y if y > 0 else 0.0) - (0.34 * (abs(y) ** 1.2) * abs(x) if y < 0 else 0.0)


_ALIEN = ball(1.0, 1, DARK, warp=_alien, paint=lambda p: DARK if p[1] > -0.1 else DUSK)


def alien(t: float) -> Solid:
    """ANOTOP. Listening."""
    solid = lift(move(_ALIEN, s=(1.02, 1.14, 0.92)), FREE)
    blink = 0.10 if 0.70 < t < 0.76 else 1.0
    eyes: Solid = []
    for side in (-1, 1):
        ring = []
        for i in range(8):
            a = TAU * i / 8
            x, y = 0.30 * math.cos(a), 0.19 * math.sin(a) * blink
            tilt = side * 0.55
            x, y = x * math.cos(tilt) - y * math.sin(tilt), x * math.sin(tilt) + y * math.cos(tilt)
            ring.append((side * 0.42 + x, -0.02 + y, 0.99 - 0.30 * abs(side * 0.42 + x)))
        eyes += outward([(ring, LIME, 1.0, FREE + 1)], (0, 0, -5))
    solid += eyes
    for side in (-1, 1):
        tip = (side * 0.74 + 0.08 * wave(t, 2), 1.74, 0)
        solid += tube([(side * 0.34, 1.10, 0), (side * 0.56, 1.48, 0), tip], 0.045, 4, "#4A3568")
        solid += move(ball(0.13, 0, LIME, 0.4 + 0.6 * beat(t + (0.125 if side > 0 else 0), 3)), *tip)
    return move(solid, ry=0.48 * wave(t), rx=0.06, y=-0.24, s=0.98)


OBJECTS: dict[str, Callable[[float], Solid]] = {
    "cup": cup, "guagua": guagua,
    "stems": stems, "loop": loop, "transport": transport, "drop": drop, "bubble": bubble, "crate": crate,
    "egg": egg, "planet": planet, "mask": mask, "screen": screen, "joystick": joystick, "alien": alien,
}
