"""Everything that lives in the title scene, built from code: no imported assets."""

from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw

from .. import bitface
from ..typeface import CAP, Face, _terminal
from .engine import Mesh, box, disc, join, loft, quads, rgb, ring, rx, ry, rz, tube

TAU = math.tau

# palette
BONE, INK = rgb("#F6EFE6"), rgb("#0B0810")
RED, HOT, GOLD = rgb("#FF2E4D"), rgb("#FF7A2F"), rgb("#FFC64A")
VIOLET, CYAN, LIME, PINK = rgb("#8B5CF6"), rgb("#2BE4FF"), rgb("#C8FF3D"), rgb("#FF3FA4")


def tint(c, k):
    out = np.array(c, np.float32)
    out[:3] *= k
    return out


# -- the duck ------------------------------------------------------------------

def visor(mood: str = "angry", wink: float = 0.0) -> np.ndarray:
    """LED visor texture, 48x14. The duck's whole facial expression lives here."""
    im = Image.new("RGB", (48, 14), (14, 9, 20))
    d = ImageDraw.Draw(im)
    for x in range(0, 48, 2):  # unlit LEDs
        for y in range(1, 13, 2):
            d.point((x, y), (34, 20, 40))
    hot, core = (255, 46, 77), (255, 214, 190)
    if mood == "angry":
        for i, x in enumerate(range(9, 20)):
            top = 3 + i // 3
            d.line([(x, top), (x, 10)], hot)
            d.line([(47 - x, top), (47 - x, 10)], hot)
        d.rectangle([14, 7, 16, 9], core)
        d.rectangle([31, 7, 33, 9], core)
    elif mood == "happy":
        for i in range(5):
            for x in (10 + i, 20 - i, 27 + i, 37 - i):
                d.line([(x, 8 - i), (x, 10 - i)], hot)
    elif mood == "blink":
        d.rectangle([9, 7, 19, 8], hot)
        d.rectangle([28, 7, 38, 8], hot)
    elif mood == "wide":
        d.rectangle([10, 3, 18, 10], hot)
        d.rectangle([29, 3, 37, 10], hot)
        d.rectangle([13, 5, 16, 8], core)
        d.rectangle([32, 5, 35, 8], core)
    out = np.asarray(im, np.float32) / 255
    return np.dstack([out, np.ones(out.shape[:2], np.float32)])


def duck() -> dict[str, Mesh]:
    """Parts of the Diavlo duck in its own space: feet at y=0, beak towards -z, about 3 units tall."""
    s = 10
    white, cream, shade = rgb("#FFFFFF"), rgb("#FFE9B8"), rgb("#E9E2F4")
    # torso and neck: one lofted silhouette, upright like the real one
    prof = [  # y, radius x, radius z, z offset
        (0.02, 0.30, 0.30, 0.10), (0.18, 0.66, 0.64, 0.04), (0.50, 0.86, 0.82, -0.04), (0.86, 0.80, 0.78, -0.08),
        (1.18, 0.60, 0.58, -0.02), (1.44, 0.37, 0.38, 0.04), (1.72, 0.29, 0.30, 0.03), (1.98, 0.31, 0.32, 0.0)]
    rings = [ring(0, y, z, a, b, s, math.pi / s) for y, a, b, z in prof]
    torso = loft(rings, white, close_end=False).smooth(50)
    # warm belly, painted per corner so it blends
    front = np.clip((-torso.p[..., 2] - 0.15) / 0.6, 0, 1) * np.clip(1 - np.abs(torso.p[..., 1] - 0.62) / 0.7, 0, 1)
    torso.c[..., :3] = white[:3] + (cream[:3] - white[:3]) * front[..., None] * 0.9

    head_prof = [(1.90, 0.32, 0.33, 0.0), (2.06, 0.45, 0.47, -0.03), (2.28, 0.50, 0.53, -0.05),
                 (2.50, 0.46, 0.49, -0.03), (2.68, 0.31, 0.34, 0.02), (2.77, 0.10, 0.12, 0.05)]
    skull = loft([ring(0, y, z, a, b, s, math.pi / s) for y, a, b, z in head_prof], white).smooth(50)

    def bill(y, h0, h1, w0, w1, reach, c, droop=0.0):
        z0 = -0.36
        pts = []
        for t in (0.0, 0.45, 0.85, 1.0):
            w = w0 + (w1 - w0) * t + 0.05 * math.sin(t * math.pi)
            w = w * (0.72 if t == 1.0 else 1)
            h = h0 + (h1 - h0) * t
            yy = y - 0.10 * math.sin(t * math.pi * 0.7) + 0.10 * t * t + droop * t
            z = z0 - reach * t
            pts.append([(-w, yy, z), (-w * .55, yy + h, z), (w * .55, yy + h, z), (w, yy, z),
                        (w * .6, yy - h * .35, z), (-w * .6, yy - h * .35, z)])
        return loft(pts, c)

    upper = bill(2.17, 0.17, 0.07, 0.25, 0.27, 0.74, rgb("#FFA51F"))
    nostril = join(box(-0.12, 2.27, -0.74, -0.07, 2.30, -0.68, rgb("#8A3A00")),
                   box(0.07, 2.27, -0.74, 0.12, 2.30, -0.68, rgb("#8A3A00")))
    lower = bill(2.08, 0.05, 0.03, 0.21, 0.21, 0.62, rgb("#E8720C"))
    tongue = bill(2.105, 0.03, 0.02, 0.12, 0.12, 0.42, rgb("#FF3355"))

    # LED visor: a band wrapped round the front of the skull
    n = 8
    a = np.linspace(-1.18, 1.18, n + 1)
    lo = np.stack([0.555 * np.sin(a), np.full(n + 1, 2.29), -0.05 - 0.60 * np.cos(a)], 1)
    hi = np.stack([0.545 * np.sin(a), np.full(n + 1, 2.575), -0.03 - 0.58 * np.cos(a)], 1)
    u = np.linspace(0, 1, n + 1)
    uv = np.stack([np.stack([u[:-1], np.zeros(n)], 1), np.stack([u[1:], np.zeros(n)], 1),
                   np.stack([u[1:], np.ones(n)], 1), np.stack([u[:-1], np.ones(n)], 1)], 1)
    eyes = quads(np.stack([hi[:-1], hi[1:], lo[1:], lo[:-1]], 1), np.ones(4, np.float32), uv, e=1.0)
    grow = lambda q, k, dy: q * np.array([k, 1, k]) + np.array([0, dy, 0])
    frame = join(
        quads(np.stack([grow(hi, 1.05, .045)[:-1], grow(hi, 1.05, .045)[1:], hi[1:], hi[:-1]], 1), rgb("#2A1F33")),
        quads(np.stack([lo[:-1], lo[1:], grow(lo, 1.05, -.045)[1:], grow(lo, 1.05, -.045)[:-1]], 1), rgb("#2A1F33")))

    def horn(side):
        path, radii, cols = [], [], []
        for i in range(6):
            t = i / 5
            path.append((side * (0.25 + 0.30 * math.sin(t * 1.9)), 2.56 + 0.62 * t, 0.02 + 0.10 * t - 0.16 * t * t))
            radii.append(0.150 * (1 - t) ** 0.8 + 0.012)
            cols.append(rgb("#FF2A3F") * (1 - t) + rgb("#5E0718") * t)
        return tube(path, radii, np.array(cols), sides=6)

    horns = join(horn(-1), horn(1))
    # the crest: this breed really does wear a pompom
    crest = loft([ring(0, y, 0.30, a, a, 7) for y, a in
                  [(2.54, 0.10), (2.62, 0.24), (2.78, 0.27), (2.92, 0.19), (3.00, 0.04)]], shade)

    arc = [(0.60 * math.sin(t), 2.36 + 0.56 * math.cos(t), 0.10) for t in np.linspace(-1.45, 1.45, 9)]
    band = tube(arc, 0.055, rgb("#1A1322"), sides=4)

    def cup(side):
        out = [ring(0, 0, 0, r, r, 10) for r in (0.22, 0.27, 0.27, 0.20)]
        placed = []
        for r, x in zip(out, (0.46, 0.50, 0.62, 0.68)):
            placed.append(np.stack([np.full(10, side * x), 2.34 + r[:, 0], 0.06 + r[:, 2]], 1))
        return loft(placed, np.array([rgb("#2B2036"), rgb("#D31B36"), rgb("#D31B36"), rgb("#2B2036")]))

    def halo(side):
        a = np.arange(11) / 10 * TAU
        o = np.stack([np.full(11, side * 0.685), 2.34 + .185 * np.cos(a), 0.06 + .185 * np.sin(a)], 1)
        i = np.stack([np.full(11, side * 0.685), 2.34 + .115 * np.cos(a), 0.06 + .115 * np.sin(a)], 1)
        return quads(np.stack([i[:-1], o[:-1], o[1:], i[1:]], 1), np.ones(4, np.float32), e=1.0)

    phones = join(band, cup(-1), cup(1))
    lamps = join(halo(-1), halo(1))

    def wing(side):
        """Shoulder at the origin, reaching out along +x (mirrored for the left)."""
        spans = [(0.00, 0.30, 0.13), (0.42, 0.36, 0.12), (0.86, 0.30, 0.08), (1.16, 0.20, 0.05), (1.36, 0.06, 0.03)]
        rings_ = []
        for x, half, thick in spans:
            drop = -0.05 - 0.10 * x
            rings_.append([(side * x, drop + half * .55, 0), (side * x, drop, -thick), (side * x, drop - half, 0),
                           (side * x, drop, thick)])
        blade = loft(rings_, white)
        feathers = []
        for x, length in ((0.30, 0.34), (0.58, 0.40), (0.86, 0.40), (1.10, 0.34)):
            y = -0.30 - 0.05 * x
            feathers.append(Mesh([[(side * (x - .15), y + .06, 0), (side * (x + .15), y + .06, 0),
                                   (side * (x + .13), y - length * .75, 0.02)]], shade))
        return join(blade, *feathers)

    # chain and pendant
    links = 16
    chain = []
    for i in range(links):
        t = i / links * TAU
        k = 0.5 + 0.5 * math.cos(t)
        x, z = 0.60 * math.sin(t), -0.02 - (0.52 + 0.20 * k) * math.cos(t)
        y = 1.34 - 0.24 * k
        chain.append(box(-.062, -.062, -.062, .062, .062, .062, rgb("#FFC93C")).move(
            ry(-t) @ rz(0.78), (x, y, z)))
    chain = join(*chain)

    def slab(points, c, depth=0.08, w=0.085):
        parts = []
        lean = lambda y: -0.80 - (1.10 - y) * 0.62  # follows the slope of the chest
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            dx, dy = x1 - x0, y1 - y0
            k = w / math.hypot(dx, dy)
            nx, ny = -dy * k, dx * k
            f = [(x, y, lean(y)) for x, y in ((x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny),
                                              (x0 - nx, y0 - ny))]
            b = [(x, y, z + depth) for x, y, z in f]
            parts.append(loft([f, b], c))
        return join(*parts)

    pendant = join(slab([(-.33, .66), (-.17, 1.02), (-.01, .66)], rgb("#FF2E4D")),
                   slab([(.01, 1.02), (.17, .66), (.33, 1.02)], rgb("#FFC93C")))

    tail_path = [(0.0, 0.35, 0.72), (0.18, 0.22, 1.02), (0.55, 0.30, 1.22), (0.98, 0.62, 1.22), (1.22, 1.08, 1.10),
                 (1.18, 1.52, 1.02)]
    tail = tube(tail_path, [0.10, 0.085, 0.075, 0.065, 0.055, 0.05], rgb("#C41230"), sides=5)
    tip = Mesh([[(1.18, 2.02, 1.0), (0.90, 1.48, 1.02), (1.18, 1.60, .92)],
                [(1.18, 2.02, 1.0), (1.18, 1.60, .92), (1.46, 1.48, 1.02)],
                [(1.18, 2.02, 1.0), (0.90, 1.48, 1.02), (1.18, 1.60, 1.12)],
                [(1.18, 2.02, 1.0), (1.18, 1.60, 1.12), (1.46, 1.48, 1.02)]], rgb("#FF2E4D"))
    fluff = loft([ring(0, .55, .75, .20, .16, 6), ring(0, .78, .98, .16, .10, 6), ring(0, .98, 1.02, .03, .03, 6)], white)
    foot = lambda sx: Mesh([[(sx * .30, .05, -.1), (sx * .08, .02, -.72), (sx * .34, .02, -.80)],
                            [(sx * .30, .05, -.1), (sx * .34, .02, -.80), (sx * .60, .02, -.70)]], rgb("#FF9417"))
    return {"torso": join(torso, fluff), "skull": skull, "upper": join(upper, nostril), "lower": join(lower, tongue),
            "eyes": eyes, "frame": frame, "horns": horns, "crest": crest, "phones": phones, "lamps": lamps,
            "wing_l": wing(-1), "wing_r": wing(1), "chain": chain, "pendant": pendant, "tail": join(tail, tip),
            "feet": join(foot(-1), foot(1))}


HEAD_PIVOT = (0, 1.72, 0.03)
JAW_PIVOT = (0, 2.12, -0.34)


def pose(parts: dict[str, Mesh], bob=0.0, yaw=0.0, tilt=0.0, jaw=0.0, squash=0.0, wing_l=0.5, wing_r=0.5,
         sway=0.0, tail=0.0, lean=0.0) -> dict[str, Mesh]:
    """Pose the duck. ``bob`` pushes the head forward like a duck does; wings are in radians above the horizon."""
    k = np.array([1 + squash * .5, 1 - squash, 1 + squash * .5], np.float32)

    def body(points):
        p = points * k
        t = np.clip((points[:, 1] - 0.9) / 1.0, 0, 1)
        t = (t * t * (3 - 2 * t))[:, None]
        p = p + np.array([[sway * .25, 0, -bob * .75]], np.float32) * t
        return p + np.stack([p[:, 1] * lean, np.zeros(len(p)), np.zeros(len(p))], 1)

    rot = ry(yaw) @ rx(tilt) @ rz(-sway * .35)

    def head(points):
        p = (points - np.array(HEAD_PIVOT)) @ rot.T + np.array(HEAD_PIVOT)
        base = np.array(HEAD_PIVOT) * k - np.array(HEAD_PIVOT)
        p = p + base + np.array([sway * .25, 0, -bob])
        return p + np.stack([p[:, 1] * lean, np.zeros(len(p)), np.zeros(len(p))], 1)

    def head_mesh(m):
        out = m.bend(head)
        out.n = out.n @ rot.T
        return out

    out = {}
    for name in ("torso", "chain", "pendant", "feet"):
        out[name] = parts[name].bend(body)
    for name in ("skull", "upper", "eyes", "frame", "horns", "crest", "phones", "lamps"):
        out[name] = head_mesh(parts[name])
    out["lower"] = head_mesh(parts["lower"].move(rx(-jaw), pivot=JAW_PIVOT))
    for name, side, angle in (("wing_l", -1, wing_l), ("wing_r", 1, wing_r)):
        w = parts[name].move(rz(side * angle) @ ry(side * -0.25))
        w = w.move(t=(side * 0.66, 1.16, 0.02))
        out[name] = w.bend(body)
    out["tail"] = parts["tail"].move(ry(tail), pivot=(0, .35, .72)).bend(body)
    return out


# -- the guagua ------------------------------------------------------------------

def led_sign(text: str, width: int, shift: int = 0, colour=(255, 176, 40)) -> np.ndarray:
    """Destination display: amber LEDs on black, scrolling by whole pixels."""
    h = 11
    im = np.zeros((h, width, 4), np.float32)
    im[..., :3] = np.array([16, 10, 8], np.float32) / 255
    im[..., 3] = 1
    im[1::2, 1::2, :3] = np.array([34, 20, 12], np.float32) / 255
    span = max(bitface.width(text) + 14, width)
    for x, y in bitface.cells(text):
        px = (x + shift) % span
        if 0 <= px < width:
            im[y + 2, px, :3] = np.array(colour, np.float32) / 255
    return im


BUS_W, BUS_H, BUS_L, FLOOR = 1.75, 2.75, 9.0, 0.35  # half width, roof height, length, skirt height


def bus() -> dict[str, Mesh]:
    """An articulated-nose city bus. Front face at z=0, looking towards -z."""
    red, dark, bone, glass = rgb("#D9132F"), rgb("#7A0A20"), BONE, rgb("#141021")
    w, h = BUS_W, BUS_H

    def section(z, inset=0.0, top=h):
        c = 0.22
        ww = w - inset
        return [(-ww, FLOOR, z), (-ww, top - c, z), (-ww + c, top, z), (ww - c, top, z), (ww, top - c, z),
                (ww, FLOOR, z)]

    shell = loft([section(0.30, 0.06), section(0.55), section(BUS_L)], red, close_start=False)
    roof = shell.p[..., 1].mean(1) > h - 0.02
    shell.c[roof] = bone
    # nose: stacked panels, each one a little further forward towards the bumper
    prof = [(h - 0.02, 0.36), (h - 0.42, 0.20), (1.32, 0.02), (1.24, 0.0), (0.78, -0.04), (0.70, -0.12), (0.36, -0.12)]
    cols = [bone, glass, bone, red, red, rgb("#221A2B")]
    faces, colours = [], []
    for (y0, z0), (y1, z1), c in zip(prof, prof[1:], cols):
        for sx in (-1, 1):  # chamfered corners
            faces.append([(sx * (w - .30), y0, z0), (sx * w, y0, z0 + .34), (sx * w, y1, z1 + .34),
                          (sx * (w - .30), y1, z1)])
            colours.append(tint(c, 0.82))
        faces.append([(-w + .30, y0, z0), (w - .30, y0, z0), (w - .30, y1, z1), (-w + .30, y1, z1)])
        colours.append(c)
    nose = quads(faces, np.array(colours)).outward((0, 1.4, 4))
    pillar = box(-0.03, 1.34, -0.02, 0.03, h - 0.44, 0.24, rgb("#2A2033"))
    wipers = join(tube([(-.9, 1.36, -.02), (-.35, 1.95, .06)], .018, INK, sides=4),
                  tube([(.35, 1.36, -.02), (.95, 1.95, .06)], .018, INK, sides=4))
    grille = join(*[box(-0.85, 0.84 + i * .085, -0.07, 0.85, 0.875 + i * .085, -0.03, rgb("#3A0712"))
                    for i in range(4)])
    plate = box(-0.42, 0.42, -0.16, 0.42, 0.62, -0.12, rgb("#FFF6D8"))
    mirrors = []
    for sx in (-1, 1):
        mirrors += [tube([(sx * 1.55, 2.62, .30), (sx * 1.98, 2.60, -.12), (sx * 2.06, 2.36, -.20)], .035, INK, sides=4),
                    box(sx * 2.06 - .12, 1.86, -.28, sx * 2.06 + .12, 2.38, -.12, rgb("#E11A38"))]
    skirt = box(-w + .04, 0.22, 0.34, w - .04, FLOOR, BUS_L, rgb("#17111E"))
    # side windows, lit from inside
    bays = 7
    windows, bays_l, bays_r = [], [], []
    for i in range(bays):
        z0, z1 = 0.75 + i * 1.17, 0.75 + i * 1.17 + 1.02
        for sx, store in ((-1, bays_l), (1, bays_r)):
            store.append([(sx * (w + .012), 2.34, z0), (sx * (w + .012), 2.34, z1), (sx * (w + .012), 1.40, z1),
                          (sx * (w + .012), 1.40, z0)])
    windows = quads(bays_l + bays_r, np.ones(4, np.float32), e=1.0)
    stripe = quads([[(sx * (w + .01), 1.02, .55), (sx * (w + .01), 1.02, BUS_L), (sx * (w + .01), .86, BUS_L),
                     (sx * (w + .01), .86, .55)] for sx in (-1, 1)], bone)
    wheels, rims = [], []
    for sx in (-1, 1):
        for z in (1.75, 7.2):
            x0, x1 = sx * (w - .28), sx * (w + .03)
            a = np.arange(10) / 10 * TAU
            hub = [np.stack([np.full(10, x), .48 + .48 * np.cos(a), z + .48 * np.sin(a)], 1) for x in (x0, x1)]
            wheels.append(loft(hub, rgb("#100C15")))
            r = [np.stack([np.full(10, sx * (w + .04)), .48 + q * np.cos(a), z + q * np.sin(a)], 1) for q in (.02, .27)]
            rims.append(loft(r, rgb("#B9AFC4"), close_start=False, close_end=False))
    lamps = join(*[disc(sx * 1.22, 1.02, -0.055, 0.175, rgb("#FFF4D0"), 10, e=1) for sx in (-1, 1)],
                 *[disc(sx * 0.98, 0.94, -0.06, 0.09, rgb("#FFD27A"), 8, e=1) for sx in (-1, 1)])
    turn = join(*[box(sx * 1.47 - .06, .92, 0.04, sx * 1.47 + .06, 1.12, 0.10, rgb("#FF8A1E"), e=1) for sx in (-1, 1)])
    sign = quads([[(-1.28, h - .07, .30), (1.28, h - .07, .30), (1.28, h - .39, .165), (-1.28, h - .39, .165)]],
                 np.ones(4, np.float32), e=1)
    sign_frame = quads([[(-1.36, h - .03, .335), (1.36, h - .03, .335), (1.36, h - .43, .185), (-1.36, h - .43, .185)]],
                       rgb("#0D0910"))
    return {"body": join(shell, nose, pillar, wipers, grille, plate, *mirrors, skirt, stripe, *wheels, *rims, sign_frame),
            "lamps": join(lamps, turn), "windows": windows, "sign": sign}


def windscreen(shift: float) -> Mesh:
    """Streaks of street light sliding over the glass."""
    y0, z0, y1, z1 = BUS_H - 0.44, 0.185, 1.33, 0.005
    out = []
    for k in range(3):
        c = ((shift + k / 3) % 1.0) * 5.2 - 2.6
        for off, wide, a in ((0, .34, .30), (.42, .10, .22)):
            q = [(c + off, y0, z0), (c + off + wide, y0, z0), (c + off + wide - .55, y1, z1), (c + off - .55, y1, z1)]
            q = [(max(-1.43, min(1.43, x)), y, z) for x, y, z in q]
            col = rgb("#B9A2FF", a)
            out.append(quads([q], col, e=1))
    return join(*out)


# -- sound system --------------------------------------------------------------------

def cabinet(w: float, h: float, d: float, trim) -> Mesh:
    """Speaker cabinet with its front at z=0, centred on x, standing on y=0."""
    c = 0.09
    face = [(-w / 2 + c, 0, 0), (-w / 2, c, 0), (-w / 2, h - c, 0), (-w / 2 + c, h, 0), (w / 2 - c, h, 0),
            (w / 2, h - c, 0), (w / 2, c, 0), (w / 2 - c, 0, 0)]
    body = loft([face, [(x, y, d) for x, y, _ in face]], rgb("#1B1424"), close_end=False)
    rail = 0.05
    rim = []
    for a, b in zip(face, face[1:] + face[:1]):
        ca, cb = [(p[0] * (1 - rail / (w / 2)), (p[1] - h / 2) * (1 - rail / (h / 2)) + h / 2, 0) for p in (a, b)]
        rim.append([(a[0], a[1], -.012), (b[0], b[1], -.012), (cb[0], cb[1], -.012), (ca[0], ca[1], -.012)])
    return join(body, quads(rim, trim, e=.55).outward((0, h / 2, 1)))


def woofer(r: float, push: float, glow) -> Mesh:
    """Cone at the origin. ``push`` moves the cone towards the listener."""
    sides = 12
    a = np.arange(sides) / sides * TAU
    circ = lambda q, z: np.stack([q * np.cos(a), q * np.sin(a), np.full(sides, z)], 1)
    surround = loft([circ(r, -.02), circ(r * .86, -.05 - push * .3)], rgb("#0D0911"), close_start=False, close_end=False)
    cone = loft([circ(r * .86, -.05 - push * .3), circ(r * .34, .12 - push)], rgb("#4A3C5A"), close_start=False,
                close_end=False)
    cap = loft([circ(r * .34, .12 - push), circ(r * .16, .04 - push)], rgb("#C7BBD6"), close_start=False)
    halo = disc(0, 0, -.022, r * 1.07, glow, 16, e=1, inner=r * .97)
    return join(surround, cone, cap, halo)


def eq_panel(levels, rows=7) -> np.ndarray:
    """LED equalizer texture: one column per level (0..1), green to red."""
    n = len(levels)
    im = np.zeros((rows * 3 + 1, n * 4 + 1, 4), np.float32)
    im[..., :3] = np.array([10, 7, 14], np.float32) / 255
    im[..., 3] = 1
    ramp = [LIME, LIME, rgb("#FFE23D"), GOLD, HOT, RED, PINK]
    for i, level in enumerate(levels):
        on = int(round(level * rows))
        for row in range(rows):
            y = (rows - 1 - row) * 3 + 1
            c = ramp[min(row, 6)][:3]
            im[y:y + 2, i * 4 + 1:i * 4 + 4, :3] = c if row < on else c * 0.10 + 0.02
    return im


# -- the island --------------------------------------------------------------------------

def noise2(x, y, seed=0, wrap=None):
    """Value noise, cheap and good enough for rock and fire. ``wrap`` makes it repeat along y."""
    def h(i, j):
        if wrap:
            j = np.mod(j, wrap)
        v = np.sin(i * 127.1 + j * 311.7 + seed * 74.7) * 43758.5453
        return v - np.floor(v)
    i, j = np.floor(x), np.floor(y)
    fx, fy = x - i, y - j
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    return (h(i, j) * (1 - fx) + h(i + 1, j) * fx) * (1 - fy) + (h(i, j + 1) * (1 - fx) + h(i + 1, j + 1) * fx) * fy


def volcano() -> tuple[Mesh, Mesh]:
    """A Teide-shaped cone and the lava that runs down it."""
    rng = np.random.default_rng(7)
    rows, cols = 9, 26
    a = np.linspace(-math.pi * .62, math.pi * .62, cols + 1)
    prof = [(1.00, 0.0), (.80, .10), (.62, .22), (.47, .37), (.34, .54), (.24, .71), (.165, .86), (.115, .97), (.085, 1.0)]
    grid = np.zeros((rows, cols + 1, 3), np.float32)
    for r, (rad, hy) in enumerate(prof):
        ridge = 1 + 0.10 * np.sin(a * 9 + r * .4) * (1 - hy) + rng.uniform(-.05, .05, cols + 1) * (r < rows - 1)
        grid[r, :, 0] = np.sin(a) * rad * 92 * ridge
        grid[r, :, 2] = -np.cos(a) * rad * 60 * ridge
        grid[r, :, 1] = hy * 58 + rng.uniform(-1.6, 1.6, cols + 1) * (0 < r < rows - 1)
    q, c = [], []
    for r in range(rows - 1):
        for k in range(cols):
            q.append([grid[r + 1, k], grid[r + 1, k + 1], grid[r, k + 1], grid[r, k]])
            c.append(rgb("#3B2450") * (0.85 + 0.3 * rng.random()))
    rock = quads(np.array(q), np.array(c)).outward((0, 10, 30))
    lava = []
    for start, drift, stop, wide in ((-.10, -.55, 0, 1.5), (.16, .42, 1, 1.9), (.02, .10, 2, 1.1), (-.32, -.95, 2, .9)):
        pts = []
        for r in range(rows - 1, stop, -1):
            t = (rows - 1 - r) / (rows - 1)
            ang = start + drift * t + .10 * math.sin(r * 2.1 + start * 9)
            base = np.array([np.interp(ang, a, grid[r, :, k]) for k in range(3)])
            pts.append(base + np.array([0, .8, -1.2]))
        for (p0, p1), k in zip(zip(pts, pts[1:]), range(99)):
            w0, w1 = wide * (1.0 + .18 * k), wide * (1.0 + .18 * (k + 1))
            fade = max(0.25, 1 - k / 9)
            lava.append(quads([[p0 + (-w0, 0, 0), p0 + (w0, 0, 0), p1 + (w1, 0, 0), p1 + (-w1, 0, 0)]],
                              rgb("#FF5A1E") * fade + rgb("#C4102A") * (1 - fade), e=1))
    return rock, join(*lava)


PERIOD = 48.0  # the world repeats after this many units, which is exactly one bar of travel


def terrain(side: int, seed: int) -> tuple[Mesh, Mesh]:
    """Lava field beside the road over one period: rock, and the glowing cracks between plates."""
    xs = np.array([4.6, 5.6, 7.2, 9.6, 13, 18, 26, 38, 56], np.float32)
    zs = np.linspace(0, PERIOD, 25)
    gx, gz = np.meshgrid(xs, zs)
    zz = np.where(np.isclose(gz, PERIOD), 0, gz)  # wrap the noise
    bump = noise2(gx * .55, zz * .42, seed) + .5 * noise2(gx * 1.3, zz * .9, seed + 5)
    rise = np.interp(gx, [4.6, 5.6, 9.6, 18, 38, 56], [0, .05, .7, 1.9, 4.6, 8.0])
    gy = rise * (0.35 + 0.8 * bump) - .02
    gy[:, 0] = -.02
    pts = np.stack([side * gx, gy, gz], -1)
    q, c = [], []
    cracks = []
    rng = np.random.default_rng(seed)
    for j in range(len(zs) - 1):
        for i in range(len(xs) - 1):
            quad = [pts[j + 1, i], pts[j + 1, i + 1], pts[j, i + 1], pts[j, i]]
            q.append(quad)
            c.append(rgb("#35203F") * (0.75 + .5 * rng.random()))
            if rng.random() < .22 and i < 6:
                a, b = pts[j, i], pts[j + 1, i + 1]
                m = (a + b) / 2 + np.array([rng.uniform(-.3, .3), .03, 0])
                w = .05 + .05 * i
                cracks.append(quads([[a + (-w, .05, 0), a + (w, .05, 0), m + (w, .05, 0), m + (-w, .05, 0)],
                                     [m + (-w, .05, 0), m + (w, .05, 0), b + (w, .05, 0), b + (-w, .05, 0)]],
                                    rgb("#FF4A1C"), e=1))
    return quads(np.array(q), np.array(c)), join(*cracks)


def road() -> tuple[Mesh, Mesh]:
    """Asphalt for one period (textured) and its paint."""
    n = 12
    z = np.linspace(0, PERIOD, n + 1)
    q = [[(-4.6, 0, z[i + 1]), (4.6, 0, z[i + 1]), (4.6, 0, z[i]), (-4.6, 0, z[i])] for i in range(n)]
    uv = np.array([[0, 1], [2, 1], [2, 0], [0, 0]], np.float32)
    asphalt = quads(q, np.ones(4, np.float32), uv)
    paint = []
    for i in range(6):
        z0 = i * 8.0
        paint.append([(-.13, .02, z0 + 4.2), (.13, .02, z0 + 4.2), (.13, .02, z0), (-.13, .02, z0)])
    for i in range(n):
        for x in (-4.05, 4.05):
            paint.append([(x - .09, .02, z[i + 1]), (x + .09, .02, z[i + 1]), (x + .09, .02, z[i]), (x - .09, .02, z[i])])
    return asphalt, quads(paint, rgb("#FFE9A8"))


def asphalt_texture() -> np.ndarray:
    rng = np.random.default_rng(3)
    base = 0.80 + 0.28 * rng.random((32, 32))
    col = np.array([0.215, 0.165, 0.265])
    im = np.ones((32, 32, 4), np.float32)
    im[..., :3] = base[..., None] * col
    return im


def lamp_post(side: int) -> tuple[Mesh, Mesh]:
    x = side * 5.0
    pole = join(tube([(x, 0, 0), (x, 5.6, 0), (x - side * .5, 6.3, 0), (x - side * 1.7, 6.5, 0)], [.10, .07, .06, .05],
                     rgb("#6E5A84"), sides=5),
                box(x - .18, 0, -.18, x + .18, .5, .18, rgb("#4A3A5C")))
    head = box(x - side * 2.25 - .42, 6.38, -.16, x - side * 2.25 + .42, 6.52, .16, rgb("#FFD79A"), e=1)
    return pole, head


def drago(seed: int, size: float = 1.0) -> Mesh:
    """Dragon tree: the umbrella-shaped tree every Canarian can draw."""
    rng = np.random.default_rng(seed)
    bark, leaf = rgb("#7A5A66"), rgb("#2FA06B")
    parts = [tube([(0, 0, 0), (.06, .9, 0), (0, 1.7, 0)], [.36, .26, .30], bark, sides=6)]
    tips = []
    for i in range(6):
        a = i / 6 * TAU + rng.uniform(-.2, .2)
        r = rng.uniform(1.1, 1.5)
        mid = (math.cos(a) * r * .5, 2.4, math.sin(a) * r * .5)
        end = (math.cos(a) * r, 3.0 + rng.uniform(-.1, .2), math.sin(a) * r)
        parts.append(tube([(0, 1.6, 0), mid, end], [.17, .12, .09], bark, sides=4))
        tips.append(end)
    tips.append((0, 3.35, 0))
    for x, y, z in tips:
        k = rng.uniform(.85, 1.15)
        parts.append(loft([ring(x, y - .10, z, .62 * k, .62 * k, 6), ring(x, y + .12, z, .74 * k, .74 * k, 6),
                           ring(x, y + .52, z, .30 * k, .30 * k, 6)], leaf * rng.uniform(.85, 1.1)))
    return join(*parts).move(s=size)


def guardrail() -> Mesh:
    """Sea-side barrier over one period."""
    q = []
    n = 12
    for i in range(n):
        z0, z1 = i * PERIOD / n, (i + 1) * PERIOD / n
        for y0, y1, c in ((.52, .66, 0), (.72, .86, 0)):
            q.append([(4.75, y1, z0), (4.75, y1, z1), (4.75, y0, z1), (4.75, y0, z0)])
    rails = quads(q, rgb("#D8CCE6"))
    posts = join(*[box(4.78, 0, i * PERIOD / n - .07, 4.92, .84, i * PERIOD / n + .07, rgb("#8E7FA6")) for i in range(n)])
    return join(rails, posts)


# -- lettering -----------------------------------------------------------------------------

def _clip(poly, flags, y, keep_above):
    """Cut a convex polygon at height ``y``; edges made by the cut are outline edges."""
    out, marks = [], []
    k = len(poly)
    inside = lambda p: (p[1] >= y - 1e-9) if keep_above else (p[1] <= y + 1e-9)
    for i in range(k):
        a, b, f = poly[i], poly[(i + 1) % k], flags[i]
        if inside(a):
            out.append(a)
            marks.append(f)
        if inside(a) != inside(b):
            t = (y - a[1]) / (b[1] - a[1])
            cut = (a[0] + (b[0] - a[0]) * t, y)
            if inside(a):  # leaving: the next edge runs along the cut
                out.append(cut)
                marks.append(True)
            else:
                out.append(cut)
                marks.append(f)
    return out, marks


def _stroke_pieces(points, closed, weight, y0, y1):
    """Split a mitred stroke into convex pieces: [(polygon, is_outline_edge)]."""
    pts = [np.array(p, float) for p in points]
    k = len(pts)
    half = weight / 2

    def normal(a, b):
        d = (b - a) / np.linalg.norm(b - a)
        return np.array([-d[1], d[0]])

    offs = []
    for i in range(k):
        prev = normal(pts[i - 1], pts[i]) if (closed or i > 0) else None
        nxt = normal(pts[i], pts[(i + 1) % k]) if (closed or i < k - 1) else None
        if prev is None or nxt is None:
            offs.append((prev if nxt is None else nxt) * half)
        else:
            m = prev + nxt
            offs.append(m / np.dot(m, m) * 2 * half)
    pieces = []
    for i in range(k if closed else k - 1):
        j = (i + 1) % k
        poly = [tuple(pts[i] + offs[i]), tuple(pts[j] + offs[j]), tuple(pts[j] - offs[j]), tuple(pts[i] - offs[i])]
        flags = [True, (not closed and j == k - 1), True, (not closed and i == 0)]
        for y, above in ((y0, True), (y1, False)):
            poly, flags = _clip(poly, flags, y, above)
        pieces.append((poly, flags))
    return pieces


def word(string: str, cap: float, depth: float, bevel: float, face: Face) -> list[dict]:
    """Extruded, bevelled lettering. Returns one dict per letter with its meshes and centre."""
    placed, ink = face.layout(string)
    scale = cap / (CAP + face.weight)
    reach = face.weight * 1.6
    top, bottom = -face.weight / 2, CAP + face.weight / 2
    b = bevel / scale
    letters = []
    for char, (gx, advance, strokes) in zip(string, placed):
        fronts, bevels, sides = [], [], []
        for points, closed in strokes:
            pts = list(points)
            if not closed and len(pts) > 1:
                pts[0] = _terminal(pts[1], pts[0], advance, face.weight, reach)
                pts[-1] = _terminal(pts[-2], pts[-1], advance, face.weight, reach)
            inner_pts = list(pts)
            if not closed:  # pull free ends in so the bevel goes all the way round
                for e, i in ((0, 1), (-1, -2)):
                    d = np.array(pts[e]) - np.array(pts[i])
                    inner_pts[e] = tuple(np.array(pts[e]) - d / np.linalg.norm(d) * b)
            outer = _stroke_pieces(pts, closed, face.weight, top, bottom)
            inner = _stroke_pieces(inner_pts, closed, face.weight - 2 * b, top + b, bottom - b)
            to3 = lambda p, z: ((gx + p[0] - ink / 2) * scale, (CAP / 2 - p[1]) * scale, z)
            for (po, fo), (pi, fi) in zip(outer, inner):
                fan = [to3(p, 0.0) for p in pi]
                fronts += [[fan[0], fan[i], fan[i + 1]] for i in range(1, len(fan) - 1)]
                if len(po) != len(pi):
                    raise ValueError(f"bevel topology differs in {char!r}")
                for i, flag in enumerate(fo):
                    if not flag:
                        continue
                    j = (i + 1) % len(po)
                    bevels.append([to3(pi[i], 0), to3(pi[j], 0), to3(po[j], bevel), to3(po[i], bevel)])
                    sides.append([to3(po[i], bevel), to3(po[j], bevel), to3(po[j], depth), to3(po[i], depth)])
        mid = ((gx + advance / 2 - ink / 2) * scale, 0, 0)
        letters.append({"char": char, "centre": mid, "front": Mesh(np.array(fronts), np.ones(4, np.float32)),
                        "bevel": quads(np.array(bevels), np.ones(4, np.float32)),
                        "side": quads(np.array(sides), np.ones(4, np.float32))})
    return letters
