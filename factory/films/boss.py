"""The boss fight: a rubber duck against THE BUG, on a stage called production.

Five short films. The README strings them together with nested <details>, so
the visitor really does choose the moves although GitHub runs no script:

    idle     both fighters size each other up
    rm       attack: rm -rf node_modules       -> no effect
    quack    attack: explain it to the duck    -> critical hit
    reboot   finisher: restart and hope        -> it is still there
    ko       finisher: write the test first    -> K.O.
"""

from __future__ import annotations

import math

import cv2
import numpy as np

from .. import bitface
from . import models as M
from .engine import (ADD, ALPHA, Canvas, Light, Mesh, box, disc, join, lit, loft, quads, rgb, ring, rx, ry, rz, tube, vec)
from .title import BAYER, GEO, SS, TEX, ease, env, prepare

TAU = math.tau
LAYOUTS = {
    "wide": dict(size=(423, 212), focal=262, radius=9.4, spread=2.55, eye=1.95, aim=1.72),
    "tall": dict(size=(240, 224), focal=226, radius=10.6, spread=2.05, eye=2.0, aim=1.90),
}
BIG = 1.24  # the bug at rest
SCENES = {"idle": 48, "rm": 60, "quack": 60, "reboot": 60, "ko": 84}  # length in frames of 50 ms


# -- the bug ----------------------------------------------------------------------------

def bug() -> dict[str, Mesh]:
    """A beetle the size of a van. Faces -z, stands on y=0."""
    shell, dark, belly = rgb("#1FB8A0"), rgb("#0E4A5C"), rgb("#7A3FC0")
    prof = [(-.95, .52, .42, .98), (-.70, .84, .70, 1.10), (-.20, 1.12, .98, 1.26), (.40, 1.20, 1.08, 1.36),
            (1.00, 1.06, .94, 1.34), (1.45, .70, .60, 1.24), (1.68, .22, .20, 1.16)]
    k = 14
    a = np.arange(k) / k * TAU
    rings = [np.stack([rx_ * np.sin(a), cy + ry_ * np.cos(a), np.full(k, z)], 1) for z, rx_, ry_, cy in prof]
    body = loft(rings, shell).smooth(38)
    mid = body.p.mean(1)
    top = mid[:, 1] - 1.22
    body.c[top < -.12] = belly
    seam = (np.abs(mid[:, 0]) < .16) & (top > .2)
    body.c[seam] = dark
    spots = []
    for x, z, r in ((.52, -.15, .17), (.62, .55, .21), (.42, 1.08, .14), (.86, .18, .11)):
        for s in (-1, 1):
            n = np.array([s * x / 1.2, math.sqrt(max(.05, 1 - (x / 1.25) ** 2)), 0])
            y = 1.32 + 1.03 * n[1] * (1 - .10 * abs(z - .3))
            q = np.arange(7) / 6 * TAU
            u = np.array([n[1], -n[0], 0])
            pts = np.stack([np.array([s * x, y, z]) + r * (math.cos(t) * u + math.sin(t) * np.array([0, 0, 1])) + n * .05 for t in q])
            c = np.array([s * x, y, z]) + n * .08
            spots.append(Mesh([[c, pts[i], pts[i + 1]] for i in range(6)], rgb("#C8FF3D"), e=1))
    head = loft([np.stack([rr * np.sin(a) * 1.1, 1.02 + rr * np.cos(a) * .86, np.full(k, z)], 1)
                 for z, rr in ((-.86, .50), (-1.10, .56), (-1.38, .46), (-1.56, .20))], rgb("#12606C")).smooth(40)
    eyes, glints = [], []
    for s in (-1, 1):
        c = np.array([s * .42, 1.26, -1.30])
        orb = loft([ring(0, y, 0, r, r, 8) for y, r in ((-.24, .05), (-.15, .20), (.0, .26), (.15, .20), (.24, .05))], rgb("#FF2E3F"), e=.75)
        eyes.append(orb.move(t=c))
        glints.append(disc(c[0] - .06, c[1] + .10, c[2] - .27, .06, rgb("#FFF0E0"), 6, e=1))
    jaws = []
    for s in (-1, 1):
        path = [(s * .20, .84, -1.42), (s * .46, .76, -1.72), (s * .40, .70, -2.04), (s * .10, .66, -2.20)]
        jaws.append(tube(path, [.13, .12, .09, .02], np.array([rgb("#F6C04A"), rgb("#F6C04A"), rgb("#FFE9B0"), rgb("#FFF6DA")]), sides=6))
    feelers = [tube([(s * .22, 1.46, -1.30), (s * .52, 2.10, -1.62), (s * .98, 2.42, -1.56), (s * 1.30, 2.30, -1.40)],
                    [.05, .045, .04, .035], rgb("#0B3A48"), sides=5) for s in (-1, 1)]
    bulbs = [box(-.09, -.09, -.09, .09, .09, .09, rgb("#FF3FA4"), e=1).move(rz(.7), (s * 1.32, 2.30, -1.40)) for s in (-1, 1)]
    return {"body": join(body, head), "spots": join(*spots), "eyes": join(*eyes), "glints": join(*glints), "jaw_l": jaws[0],
            "jaw_r": jaws[1], "feelers": join(*feelers), "bulbs": join(*bulbs)}


def legs(step: float, reach: float = 0.0) -> Mesh:
    """Six legs. ``step`` cycles the gait, ``reach`` lifts the front pair to strike."""
    out = []
    for s in (-1, 1):
        for i, z in enumerate((-.45, .30, 1.00)):
            wave = math.sin(TAU * (step + i / 3 + (.5 if s > 0 else 0)))
            up = max(0.0, wave) * .20
            hip = (s * .72, .98, z)
            knee = (s * (1.46 + .05 * wave), 1.52 + up, z + (i - 1) * .30)
            foot = (s * (1.86 + .06 * wave), .02 + up, z + (i - 1) * .62 + .10 * wave)
            if i == 0 and reach:
                knee = (s * 1.20, 1.60 + .7 * reach, z - .55 * reach)
                foot = (s * 1.02, .4 + 1.9 * reach + .15 * wave, z - 1.35 * reach)
            out.append(tube([hip, knee, foot], [.15, .11, .03], np.array([rgb("#12606C"), rgb("#0E4A5C"), rgb("#7FE8D4")]), sides=5))
    return join(*out)


# -- the stage ----------------------------------------------------------------------------------

def rack_texture(phase: int) -> np.ndarray:
    """A server cabinet: drawers, handles, and lights that change with ``phase``."""
    rng = np.random.default_rng(12)
    blink, busy, steady = (np.random.default_rng(n) for n in (100 + phase, 7, 8))
    im = np.zeros((72, 40, 4), np.float32)
    im[..., :3] = rgb("#1A1230")[:3]
    im[..., 3] = 1
    for row in range(8):
        y = 2 + row * 9
        im[y:y + 7, 2:38, :3] = rgb("#2A1E48")[:3]
        im[y + 6, 2:38, :3] = rgb("#0E0820")[:3]
        im[y + 2:y + 5, 26:36:2, :3] = rgb("#120A24")[:3]
        for x in range(5, 24, 3):
            tone = rng.choice(["#C8FF3D", "#2BE4FF", "#FF3FA4", "#FF7A2F"], p=[.45, .3, .15, .1])
            on = (1.0 if blink.random() < .5 else .18) if busy.random() < .22 else steady.choice([1.0, .18])
            im[y + 2:y + 4, x:x + 2, :3] = rgb(tone)[:3] * on
    return im


def neon(text: str, colour: str) -> np.ndarray:
    w = bitface.width(text) + 6
    im = np.zeros((13, w, 4), np.float32)
    for x, y in bitface.cells(text):
        im[y + 3, x + 3] = np.append(rgb(colour)[:3], 1)
    halo = cv2.GaussianBlur(im, (0, 0), 1.6)
    out = np.maximum(im, halo * .8)
    out[..., :3] = np.where(im[..., 3:] > 0, np.clip(rgb(colour)[:3] * .5 + .6, 0, 1), rgb(colour)[:3])
    return out


def crate_texture() -> np.ndarray:
    """Cardboard with a shipping label nobody reads."""
    k = 54
    im = np.zeros((k, k, 4), np.float32)
    im[..., :3], im[..., 3] = rgb("#B07A3E")[:3], 1
    im[:, 25:29, :3] = rgb("#D9B06A")[:3]
    im[0:2, :, :3] = im[-2:, :, :3] = im[:, 0:2, :3] = im[:, -2:, :3] = rgb("#7A4E22")[:3]
    im[14:40, 4:50, :3] = rgb("#FFF6E4")[:3]
    for row, line in ((18, "NODE_"), (29, "MODULES")):
        x0 = 27 - bitface.width(line) // 2
        for x, y in bitface.cells(line):
            im[row + y, x0 + x, :3] = rgb("#C4102F")[:3]
    return im


STAGE: dict = {}


def build(layout: str) -> None:
    if STAGE:
        return
    prepare("wide")
    STAGE.update(bug=bug(), racks=[rack_texture(i) for i in range(4)], sign=neon("PRODUCTION", "#FF2E4D"),
                 crate=crate_texture())


def stage(c: Canvas, beat: float, alarm: float, lights, ambient) -> None:
    """Server room: racks left and right, a neon sign, a floor that reflects the party."""
    wall = quads([[(-14, 7.5, 6.4), (14, 7.5, 6.4), (14, 0, 6.4), (-14, 0, 6.4)]], rgb("#130A26"), e=1)
    wall.c[..., :3] *= (1.0 + .5 * np.clip(1 - np.abs(wall.p[..., 0:1]) / 14, 0, 1))
    c.draw(wall)
    phase = int(beat) % 4
    for i in range(9):
        x = (i - 4) * 2.55
        depth = 5.4 - .10 * abs(i - 4)
        face = [(x - 1.12, 4.3, depth), (x + 1.12, 4.3, depth), (x + 1.12, .12, depth), (x - 1.12, .12, depth)]
        c.draw(quads([face], np.array([1.1, 1.1, 1.1, 1], np.float32), e=1), tex=STAGE["racks"][(phase + i) % 4])
        side = box(x - 1.18, 0, depth + .02, x + 1.18, 4.42, 6.3, rgb("#22163E"))
        c.draw(side, lit(side, lights, ambient, eye=c.eye))
    c.draw(quads([[(-3.1, 5.85, 5.2), (3.1, 5.85, 5.2), (3.1, 4.75, 5.2), (-3.1, 4.75, 5.2)]],
                 rgb("#FFFFFF", 1.05), e=1), tex=STAGE["sign"], blend=ADD)
    floor = quads([[(-16, 0, 6.4), (16, 0, 6.4), (16, 0, -9), (-16, 0, -9)]], rgb("#160B2C"), e=1)
    c.draw(floor)
    grid = []
    for i in range(-10, 11):
        grid.append([(i * 1.5 - .02, .01, 6.3), (i * 1.5 + .02, .01, 6.3), (i * 1.5 + .02, .01, -8), (i * 1.5 - .02, .01, -8)])
    for i in range(-5, 6):
        z = i * 1.4
        grid.append([(-15, .01, z + .025), (15, .01, z + .025), (15, .01, z - .025), (-15, .01, z - .025)])
    c.draw(quads(grid, rgb("#FF3FA4", .50), e=1), blend=ADD, bias=.002)
    for x, col in ((-6, M.CYAN), (6, M.PINK), (0, M.VIOLET)):
        c.draw(quads([[(x - 5, .02, 5.6), (x + 5, .02, 5.6), (x + 5, .02, -3.5), (x - 5, .02, -3.5)]],
                     col * np.array([1, 1, 1, .20], np.float32), e=1), tex=TEX["soft"], blend=ADD, bias=.004)
    for side in (-1, 1):  # alarm beacons
        at = vec(side * 6.4, 5.3, 4.6)
        c.sprite(at, .30, rgb("#FF6A5A", 1), TEX["soft"], ADD)
        on = int(beat) % 2 == (side > 0)
        if alarm and on:
            c.sprite(at, 1.5, rgb("#FF2E3F", .9 * alarm), TEX["soft"], ADD)

def shadow(c: Canvas, x: float, z: float, r: float, a: float = .75) -> None:
    c.draw(quads([[(x - r, .03, z + r * .6), (x + r, .03, z + r * .6), (x + r, .03, z - r * .6), (x - r, .03, z - r * .6)]],
                 rgb("#04010A", a), e=1), tex=TEX["soft"], blend=ALPHA, bias=.006)


def draw_duck(c: Canvas, x: float, y: float, z: float, lights, ambient, mood="angry", turn=-.92, spin=0.0, scale=1.12, **kw) -> np.ndarray:
    parts = M.pose(GEO["duck"], **kw)
    lights = [Light(rgb("#FFF4FF"), .50, towards=(.45, -.65, .62))] + lights[1:]  # white feathers burn out easily
    ambient = ambient * .92
    for name, m in parts.items():
        m = m.move(rot=rz(spin) @ ry(turn), s=scale, t=(x, y, z))
        if name == "eyes":
            c.draw(m, tex=TEX["moods"][mood])
        elif name == "lamps":
            m.c[..., :3] = M.CYAN[:3]
            c.draw(m)
        else:
            c.draw(m, lit(m, lights, ambient * (1.9 if name in ("chain", "pendant") else 1), eye=c.eye))
    head = np.array([0, 2.42 * scale, -.62 * scale], np.float32) @ ry(turn).T + vec(x, y, z)
    return head


def draw_bug(c: Canvas, x: float, y: float, z: float, lights, ambient, beat: float, turn=.95, pitch=-.16, scale=1.12, reach=.5,
             jaw=.0, hurt=0.0, squash=0.0) -> np.ndarray:
    parts = dict(STAGE["bug"])
    parts["legs"] = legs(beat / 2, reach)
    rot = ry(turn) @ rx(pitch)
    s = np.array([1 + squash * .5, 1 - squash, 1 + squash * .5], np.float32) * scale
    for name, m in parts.items():
        if name in ("jaw_l", "jaw_r"):
            side = -1 if name == "jaw_l" else 1
            m = m.move(ry(side * -.55 * jaw), pivot=(side * .2, .84, -1.42))
        if name in ("feelers", "bulbs"):
            m = m.move(rx(.10 * math.sin(TAU * beat / 2)), pivot=(0, 1.46, -1.3))
        m = m.move(rot=rot, s=s, t=(x, y, z), pivot=(0, .2, .4))
        colours = lit(m, lights, ambient, eye=c.eye)
        if hurt:
            colours[..., :3] = colours[..., :3] * (1 - hurt) + hurt * np.array([1.0, .92, .95], np.float32)
        c.draw(m, colours)
    return np.array([0, 1.1, -1.4], np.float32) * s @ rot.T + vec(x, y, z)


# -- screen effects and lettering --------------------------------------------------------------------

def glitch(img: np.ndarray, frame: int, x0: float, x1: float, y0: float, y1: float, power: float) -> None:
    """Tear horizontal slices of the picture around the bug and split their colours."""
    if power <= 0:
        return
    rng = np.random.default_rng(frame // 3 * 17 + 5)
    x0, x1 = int(max(0, x0)), int(min(img.shape[1], x1))
    for _ in range(int(round(2 + 5 * power))):
        h = int(rng.integers(3, 6 + int(10 * power)))
        low, high = int(max(0, y0)), int(min(img.shape[0] - h - 1, y1))
        if high <= low or x1 - x0 < 8:
            return  # the bug is too small to tear
        y = int(rng.integers(low, high))
        d = int(rng.integers(2, 4 + int(9 * power))) * (1 if rng.random() < .5 else -1)
        band = img[y:y + h, x0:x1].copy()
        for ch, k in ((0, d), (1, 0), (2, -d)):
            img[y:y + h, x0:x1, ch] = np.roll(band[..., ch], k, axis=1)


def text(img: np.ndarray, string: str, cx: float, y: int, colour, scale=1, anchor="middle", edge=True) -> None:
    w = bitface.width(string) * scale
    x0 = int(round(cx - {"middle": w / 2, "start": 0, "end": w}[anchor]))
    colour = rgb(colour)[:3] if isinstance(colour, str) else colour
    pad = max(1, scale // 2)
    marks = [(dx * pad, dy * pad, (.02, .0, .05)) for dx in (-1, 0, 1) for dy in (-1, 0, 1)] + [(pad, pad * 2, (.02, 0, .05))] if edge else []
    for dx, dy, col in marks + [(0, 0, colour)]:
        for px, py in bitface.cells(string):
            a, b = x0 + px * scale + dx, y + py * scale + dy
            if b + scale <= 0 or a + scale <= 0 or b >= img.shape[0] or a >= img.shape[1]:
                continue
            img[max(b, 0):b + scale, max(a, 0):a + scale] = col


def bar(img: np.ndarray, x: int, y: int, w: int, share: float, ghost: float, colour, flip: bool) -> None:
    """Health bar with the trailing 'you just lost this' section."""
    h = 9
    img[y - 2:y + h + 2, x - 2:x + w + 2] = rgb("#F6EFE6")[:3]
    img[y - 1:y + h + 1, x - 1:x + w + 1] = (.03, .01, .06)
    for part, col in ((ghost, np.array([1, 1, 1], np.float32)), (share, colour[:3])):
        px = int(round(w * max(0, min(1, part))))
        if px <= 0:
            continue
        a, b = (x + w - px, x + w) if flip else (x, x + px)
        img[y:y + h, a:b] = col
    img[y:y + 2, x:x + w] = img[y:y + 2, x:x + w] * .6 + .4 * (img[y:y + 2, x:x + w] > .1)
    img[y + h - 2:y + h, x:x + w] *= .62


def finish(hdr: np.ndarray, size) -> np.ndarray:
    img = cv2.resize(hdr, size, interpolation=cv2.INTER_AREA)
    hot = np.clip(img - .74, 0, 1.6)
    for s, w in ((1.4, .40), (4.5, .38), (11, .36)):
        img = img + w * cv2.GaussianBlur(hot, (0, 0), s)
    h, w = img.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    v = ((xx / w - .5) / .64) ** 2 + ((yy / h - .5) / .70) ** 2
    img = np.clip(img * (1 - .46 * np.clip(v - .26, 0, 1))[..., None], 0, 1)
    grey = img.mean(2, keepdims=True)
    return np.clip(grey + (img - grey) * 1.12, 0, 1)


def quantize(img: np.ndarray) -> np.ndarray:
    h, w = img.shape[:2]
    d = np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w, None]
    return (np.clip(np.round(img * 31 + d * .9), 0, 31) / 31 * 255).astype(np.uint8)


# -- the fight ------------------------------------------------------------------------------------------

def render(name: str, frame: int, layout: str) -> np.ndarray:
    build(layout)
    cfg = LAYOUTS[layout]
    wide = layout == "wide"
    w, h = cfg["size"]
    t = frame / 20.0
    beat = t / .6
    kick = env(beat, 4.2)
    c = Canvas(w * SS, h * SS, cfg["focal"] * SS)
    c.t.near = .3

    dx, bx = -cfg["spread"], cfg["spread"]
    duck = dict(bob=.16 * kick, yaw=-.10, tilt=-.10, jaw=0.0, squash=.06 * kick - .02, wing_l=.5 + .35 * math.cos(TAU * beat),
                wing_r=.5 + .35 * math.cos(TAU * (beat + .5)), sway=.2 * math.sin(TAU * beat / 2), tail=.4 * math.sin(TAU * beat / 2), lean=0.0)
    duck_at, duck_spin, duck_turn, mood = [dx, 0.0, 0.0], 0.0, -.92, "angry"
    foe = dict(pitch=.24 + .05 * math.sin(TAU * beat / 2), reach=.62 + .14 * math.sin(TAU * beat), jaw=.5 + .5 * math.cos(TAU * beat),
               hurt=0.0, squash=.05 * kick, scale=BIG, turn=.92)
    foe_at = [bx, 0.05 * abs(math.sin(TAU * beat / 2)), 0.3]
    show_bug, tear, alarm, shake, flash = True, .55 if 18 <= frame % 24 < 23 else 0.0, 1.0, 0.0, 0.0
    hp, ghost, start_hp = 1.0, 1.0, 1.0
    props, late = [], []

    if name == "rm":
        # wind-up, throw, crunch, burp
        throw, land = 12, 24
        k = np.clip((frame - throw) / (land - throw), 0, 1)
        if frame < throw:
            duck["lean"] = -.10 * ease(frame / throw)
            duck["wing_r"] = .3 + 1.2 * ease(frame / throw)
        elif frame < throw + 8:
            duck["lean"] = .14 * (1 - ease((frame - throw) / 8))
            duck["wing_r"] = 1.5 - 1.9 * ease((frame - throw) / 5)
        if frame < land:
            path = ease(k) if frame >= throw else 0
            pos = vec(dx + .9 + (bx - dx - 1.9) * path, 2.6 + 1.9 * math.sin(math.pi * path) * (path > 0) - .9 * path, -.4)
            if frame < throw:
                pos = vec(dx + .75, 2.55 + .1 * math.sin(frame), -.5)
            size = .62
            spin = ry(.35 * math.sin(frame * .5)) @ rx(.10) if frame < throw else ry(frame * .21) @ rx((frame - throw) * .10)
            sides = [quads([[(-size, size, -size), (size, size, -size), (size, -size, -size), (-size, -size, -size)]],
                           np.array([1, 1, 1, 1], np.float32)).move(ry(q * math.pi / 2)) for q in range(4)]
            props.append((join(*sides).move(rot=spin, t=pos), 1.7, STAGE["crate"]))
            lids = join(*[quads([[(-size, y, size), (size, y, size), (size, y, -size), (-size, y, -size)]], rgb("#A8743C")) for y in (-size, size)])
            props.append((lids.move(rot=spin, t=pos), 1.2, None))
        foe["jaw"] = 1.4 if land - 6 < frame <= land else (.5 + .5 * math.cos(frame * 1.6) if frame < land + 14 else .4)
        grow = ease((frame - land - 2) / 12)
        foe["scale"] = BIG + .18 * grow + .05 * math.sin(max(0, frame - land) * .9) * (1 - grow)
        foe["squash"] = .22 * env((frame - land) / 9, 1.4) if frame >= land else 0
        mood = "wide" if frame > land + 6 else "angry"
        late = [(land + 4, "NO EFFECT", "#B9ABD6", 3), (land + 14, "NPM INSTALL BROUGHT IT BACK", "#FFC93C", 1)]
    elif name == "quack":
        fire, hit = 12, 22
        duck["jaw"] = .75 * (1 if fire <= frame < fire + 22 else 0)
        duck["bob"] = .30 * ease((frame - fire + 4) / 4) if frame < fire + 22 else .16 * kick
        duck["tilt"] = -.22 if fire <= frame < fire + 22 else -.10
        if frame >= hit:
            back = 1 - math.exp(-(frame - hit) / 4)
            foe_at[0] += .75 * back * (1 if frame < hit + 26 else max(0, 1 - (frame - hit - 26) / 10))
            foe["pitch"] = .24 + .42 * back * max(0, 1 - (frame - hit) / 30)
            foe["hurt"] = .85 if (frame - hit) in (0, 1, 2, 10, 11) else 0  # two flashes, half a second apart
            shake = max(0, 1 - (frame - hit) / 12)
            tear = .5 + .9 * max(0, 1 - (frame - hit) / 24)
            hp = 1 - .5 * ease((frame - hit) / 4)
            ghost = 1 - .5 * ease((frame - hit - 12) / 12)
        late = [(hit + 2, "CRITICAL QUACK!", "#C8FF3D", 2)]
    elif name == "reboot":
        hp = ghost = start_hp = .5
        off, on = 10, 34
        mood = "blink" if frame < off else "wide" if frame > on + 4 else "angry"
        show_bug = not (off + 6 <= frame < on)
        if off <= frame < off + 6:
            foe["squash"] = .9 * (frame - off) / 6
            tear = 1.4
        if frame >= on:
            pop = ease((frame - on) / 5)
            foe["scale"] = BIG * (pop + .22 * math.sin(min(1, (frame - on) / 9) * math.pi))
            shake = max(0, 1 - (frame - on) / 8) * .7
            tear = 1.2 * max(.25, 1 - (frame - on) / 16)
        late = [(on + 4, "STILL THERE", "#FF3FA4", 3), (on + 14, "IT WORKS ON MY MACHINE, THOUGH", "#B9ABD6", 1)]
    elif name == "ko":
        hp = ghost = start_hp = .5
        charge, fire, boom = 4, 16, 32
        if frame < fire:
            duck["bob"] = -.14 * ease((frame - charge) / 8)
            duck["squash"] = .12 * ease((frame - charge) / 8)
        elif frame < boom + 4:
            duck["bob"] = .28
            duck["tilt"] = -.20
        else:  # victory dance
            hop = abs(math.sin(math.pi * beat))
            duck_at[1] = .85 * hop
            duck_turn = -.92 + ease((frame - boom - 6) / 10) * .72
            duck["wing_l"] = duck["wing_r"] = 1.0 + .35 * math.cos(TAU * beat)
            mood = "happy"
        if fire <= frame < boom:
            foe["hurt"] = .25 + .60 * ease((frame - fire) / (boom - fire))  # heats up instead of strobing
            foe["squash"] = .10 * math.sin(frame * 2.1)
            foe["scale"] = BIG + .30 * ease((frame - fire) / (boom - fire))
            shake, tear = .55, 1.5
            hp = .5 * (1 - ease((frame - fire) / (boom - fire - 2)))
            ghost = hp + .06
        if frame >= boom:
            show_bug, hp, ghost, tear, alarm = False, 0, 0, 0, 0
            shake = max(0, 1 - (frame - boom) / 14) * 1.5
            flash = max(0, 1 - (frame - boom) / 6) * .7

    sway = .03  # the camera holds still, so a frame only stores what moves
    jx = shake * .16 * math.sin(frame * 5.1)
    jy = shake * .12 * math.cos(frame * 6.7)
    c.look((math.sin(sway) * cfg["radius"] + jx, cfg["eye"] + jy, -math.cos(sway) * cfg["radius"]), (jx, cfg["aim"] + jy, 0))
    c.begin(np.broadcast_to(rgb("#0B0518")[:3], (h * SS, w * SS, 3)))
    lights = [Light(rgb("#FFF2FF"), .72, towards=(.40, -.70, .70)), Light(rgb("#2BE4FF"), .55, towards=(.85, -.05, -.45)),
              Light(rgb("#FF2E78"), .75, towards=(-.85, -.05, -.45))]
    ambient = np.stack([rgb("#5A2A5C")[:3], rgb("#6A5CA8")[:3]])
    stage(c, beat, alarm, lights, ambient)
    shadow(c, duck_at[0], .1, 1.5 * (1 - .35 * min(1, duck_at[1])))
    if show_bug:
        shadow(c, foe_at[0], .4, 2.9 * foe["scale"] / BIG)
        muzzle = draw_bug(c, foe_at[0], foe_at[1], foe_at[2], lights, ambient, beat, **{k: v for k, v in foe.items()})
    head = draw_duck(c, duck_at[0], duck_at[1], duck_at[2], lights, ambient, mood, duck_turn, duck_spin, **duck)
    for m, gain, tex in props:
        c.draw(m, lit(m, lights, ambient * gain, eye=c.eye), tex=tex)

    rng = np.random.default_rng(4)
    if name == "quack" and 12 <= frame < 40:
        for i in range(5):  # sound you can see
            age = (frame - 12 - i * 3) / 10
            if not 0 <= age <= 1.1:
                continue
            at = head + (vec(foe_at[0] - .8, 1.6, 0) - head) * age
            r = .25 + 1.35 * age
            hoop = disc(0, 0, 0, r, [M.LIME, M.CYAN, M.PINK][i % 3] * np.array([1, 1, 1, 1.3 * (1 - age * .7)], np.float32), 14, e=1, inner=r * .80)
            hoop = hoop.move(rot=ry(-1.15), t=at)
            c.draw(hoop, blend=ADD, ztest=False)
    if name == "ko":
        if 4 <= frame < 16:
            k = ease((frame - 4) / 12)
            c.sprite(head, .3 + 1.3 * k, rgb("#FF2E4D", .9), TEX["soft"], ADD, ztest=False)
            for i in range(18):
                a, r = i / 18 * TAU + frame * .12, (1 - k) * 2.2 + .2
                c.sprite(head + vec(math.cos(a) * r, math.sin(a) * r, 0), .05, rgb("#FFC93C", 1.4), None, ADD, ztest=False)
        if 16 <= frame < 33:  # visor beam
            aim = vec(foe_at[0] - .2, 1.55, 0)
            for width, col in ((.62, rgb("#FF1E46", .55)), (.34, rgb("#FF5A4A", .9)), (.13, rgb("#FFF4E0", 1.6))):
                k = width * (1 + .25 * math.sin(frame * 2.4))
                c.draw(quads([[head + vec(0, k * .5, 0), aim + vec(1.2, k, 0), aim + vec(1.2, -k, 0), head - vec(0, k * .5, 0)]], col, e=1),
                       blend=ADD, ztest=False)
            c.sprite(aim, 1.6 + .4 * math.sin(frame * 3), rgb("#FFB24A", 1.0), TEX["soft"], ADD, ztest=False)
            c.sprite(head, .9, rgb("#FFD0B0", 1.0), TEX["soft"], ADD, ztest=False)
        if frame >= 32:  # the bug comes apart into the cubes it was made of
            age = (frame - 32) / 20
            centre = vec(cfg["spread"], 1.5, .3)
            if age < .5:
                c.sprite(centre, 5.5 * (1 - age * 2) + .5, rgb("#FFE2A6", 1.2), TEX["soft"], ADD, ztest=False)
                for q, col in ((0, M.LIME), (.1, M.PINK)):
                    r = .4 + (age + q) * 9
                    c.draw(disc(centre[0], centre[1], centre[2] - .5, r, col * np.array([1, 1, 1, 1.2 * (1 - age * 2)], np.float32), 26, e=1,
                                inner=r * .86), blend=ADD, ztest=False)
            tones = [rgb("#1FB8A0"), rgb("#0E4A5C"), rgb("#7A3FC0"), rgb("#C8FF3D"), rgb("#FF2E3F")]
            for i in range(120):
                v = vec(rng.normal(0, 3.1), abs(rng.normal(3.6, 2.4)), rng.normal(0, 1.6))
                p = centre + vec(rng.normal(0, .6), rng.normal(0, .5), rng.normal(0, .5)) + v * age + vec(0, -4.9 * age * age, 0)
                if p[1] < .08:
                    p[1] = .08 + abs(p[1] - .08) * .18 if age < 1.2 else .08
                s = rng.uniform(.06, .19)
                m = box(-s, -s, -s, s, s, s, tones[i % 5], e=.25).move(rot=ry(age * 5 + i) @ rx(age * 4 + i), t=p)
                c.draw(m, lit(m, lights, ambient, eye=c.eye))
            if frame > 38:  # confetti
                for i in range(64):
                    life = ((frame - 38) / 46 * rng.uniform(.9, 1.5) - rng.random() * .5)
                    if not 0 < life < 1:
                        continue
                    p = vec(rng.uniform(-6, 6) + .4 * math.sin(life * 9 + i), 6.4 - 6.6 * life, rng.uniform(-2, 3))
                    s = .085
                    col = [M.PINK, M.CYAN, M.LIME, M.GOLD, M.VIOLET][i % 5]
                    flake = quads([[(-s, s * .6, 0), (s, s * .6, 0), (s, -s * .6, 0), (-s, -s * .6, 0)]], col, e=.9)
                    c.draw(flake.move(rot=ry(life * 14 + i) @ rx(life * 9 + i * 2), t=p))

    img = finish(c.rgb, (w, h))
    if show_bug and tear > 0:
        px, py, _ = c.project(vec(foe_at[0], 1.5, foe_at[2]))
        r = (64 if wide else 52) * foe["scale"] / BIG
        glitch(img, frame, px / SS - r, px / SS + r, py / SS - r * .8, py / SS + r * .8, tear)
    if flash:
        img = np.clip(img + flash * .8, 0, 1)

    # head-up display
    margin = 14 if wide else 9
    bw = 158 if wide else 92
    bar(img, margin, 21, bw, 1.0, 1.0, rgb("#7CFF5A"), False)
    low = rgb("#FF2E4D") if hp > .26 else rgb("#FF7A2F")
    bar(img, w - margin - bw, 21, bw, hp, ghost, low, True)
    text(img, "DIAVLO DUCK" if wide else "DUCK", margin - 1, 9, "#F6EFE6", 1, "start")
    text(img, "THE BUG", w - margin + 1, 9, "#F6EFE6", 1, "end")
    text(img, {"idle": "VS", "rm": "VS", "quack": "VS", "reboot": "VS", "ko": "VS"}[name], w / 2, 14, "#FFC93C", 2)

    low_y = h - 22
    if name == "idle":
        if frame % 12 < 8:
            if wide:
                text(img, "CHOOSE YOUR ATTACK", w / 2, low_y, "#FFC93C", 2)
            else:
                text(img, "CHOOSE YOUR", w / 2, low_y - 18, "#FFC93C", 2)
                text(img, "ATTACK", w / 2, low_y, "#FFC93C", 2)
    for at, line, colour, scale in late:
        if frame >= at:
            k = frame - at
            size = scale if (k > 1 or scale == 1) else scale + 1
            while size > 1 and bitface.width(line) * size > w - 16:
                size -= 1
            y = int(h * .745) if scale > 1 else low_y + 5
            if not wide and scale == 1 and bitface.width(line) > w - 8:
                words = line.split()
                cut = len(words) // 2 + len(words) % 2
                text(img, " ".join(words[:cut]), w / 2, low_y - 6, colour, 1)
                text(img, " ".join(words[cut:]), w / 2, low_y + 6, colour, 1)
            else:
                text(img, line, w / 2, y, colour, size)
    if name == "quack" and frame >= 22:
        k = frame - 22
        text(img, "-50", (w * .74 if wide else w * .72), int(h * .30 - min(14, k)), "#FFFFFF" if k < 4 else "#FF7A2F", 3 if wide else 2)
    if name == "ko" and frame >= 38:
        k = frame - 38
        size = (9 if wide else 6) if k == 0 else (7 if wide else 5) if k < 3 else (6 if wide else 4)
        text(img, "K.O.", w / 2, int(h * .30) - size, "#FFC93C" if k % 12 < 6 else "#FF7A2F", size)
        if k > 10:
            if wide:
                text(img, "TROPHY: BUG SLAYER", w / 2, low_y, "#C8FF3D", 2)
            else:
                text(img, "TROPHY:", w / 2, low_y - 18, "#C8FF3D", 2)
                text(img, "BUG SLAYER", w / 2, low_y, "#C8FF3D", 2)
    return quantize(np.clip(img, 0, 1))
