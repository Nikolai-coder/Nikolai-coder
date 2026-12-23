"""The title screen: a devil duck, a wall of speakers and a guagua that never stops.

One bar at 100 BPM is 2.4 seconds. At 20 frames per second that is 48 frames,
so a beat is 12 frames and a sixteenth note is exactly 3. Every motion in the
scene is a function of the position in the bar, which is why the loop closes.
"""

from __future__ import annotations

import math

import cv2
import numpy as np

from .. import bitface
from . import models as M
from .engine import ADD, ALPHA, OPAQUE, Canvas, Light, disc, join, lit, quads, rgb, rx, ry, rz, vec

FRAMES, FPS, BEATS = 48, 20, 4
SS = 2  # supersampling
TAU = math.tau

LAYOUTS = {
    #          size       focal  camera radius, height, aim height   logo: width, screen y, depth
    "wide": dict(size=(423, 260), focal=272, radius=10.4, eye=2.45, aim=2.55, base=.20, logo=(330, 216), press=247,
                 sun=(.055, .285), cap=1.32),
    "tall": dict(size=(240, 292), focal=262, radius=11.4, eye=2.4, aim=1.95, base=.17, logo=(218, 230), press=270,
                 sun=(.055, .285), cap=1.0),
}


def env(beat: float, decay: float = 5.0) -> float:
    """Percussive envelope: 1 on the hit, falling until the next one."""
    return math.exp(-decay * (beat % 1.0))


def ease(x: float) -> float:
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


class Clock:
    """Where we are in the bar, and how hard each drum is hitting."""

    def __init__(self, frame: int):
        self.t = frame / FRAMES  # 0..1 over the bar
        self.beat = self.t * BEATS
        self.kick = env(self.beat, 4.2)
        step = self.t * 16
        snares = (3, 6, 11, 14)  # the dembow
        self.snare = max(math.exp(-1.1 * ((step - s) % 16)) for s in snares)
        self.hat = math.exp(-2.2 * ((step * .5) % 1.0) * 2)
        self.frame = frame

    def wave(self, turns: float = 1.0, phase: float = 0.0) -> float:
        return math.sin(TAU * (self.t * turns + phase))


# -- textures made once ------------------------------------------------------------

def soft(size=32, power=2.0) -> np.ndarray:
    g = np.linspace(-1, 1, size)
    r = np.sqrt(g[None] ** 2 + g[:, None] ** 2)
    a = np.clip(1 - r, 0, 1) ** power
    return np.dstack([np.ones((size, size, 3)), a]).astype(np.float32)


def corona(size=192, seed=2) -> np.ndarray:
    """Eclipse corona: a bright rim that breaks into streamers."""
    g = (np.arange(size) + .5) / size * 2 - 1
    x, y = np.meshgrid(g, g)
    r, a = np.hypot(x, y), np.arctan2(y, x)
    rng = np.random.default_rng(seed)
    rays = sum(rng.uniform(.4, 1) * np.sin(a * k + rng.uniform(0, TAU)) for k in (5, 8, 13, 21, 34))
    rays = np.clip(.55 + .22 * rays, .08, 1.4)
    edge = .40
    d = np.clip(r - edge, 0, None)
    glow = np.exp(-d * 6.0) * .55 + np.exp(-d / (.10 * rays + .02)) * .75 + np.exp(-d * 60) * .9
    glow *= np.clip((1 - r) / .25, 0, 1)
    glow[r < edge - .005] = 0
    hot = np.exp(-d * 26)[..., None]
    col = np.array([1.0, .22, .34]) * (1 - hot) + np.array([1.0, .86, .62]) * hot
    return np.dstack([col, np.clip(glow, 0, 1.6)]).astype(np.float32)


def flame(step: int, count: int = 8) -> np.ndarray:
    """One frame of a flame jet, 40x72, nozzle at the bottom. The set of ``count`` frames loops."""
    h, w = 72, 40
    y = (np.linspace(1, 0, h)[:, None] * np.ones((1, w)))
    x = (np.linspace(-1, 1, w)[None] * np.ones((h, 1)))
    phase = step / count
    lick = np.zeros((h, w))
    for scale, amp in ((3, .55), (6, .30), (11, .15)):  # noise that rises by one full period per loop
        lick += amp * M.noise2(x * scale * .9 + 40, y * scale * 2 - phase * scale * 2, scale, wrap=scale * 2)
    wide = .12 + .66 * np.power(np.clip(y, 0, 1), .62) * (1 - np.power(np.clip(y, 0, 1), 2.2))
    side = np.abs(x + .16 * np.sin(y * 7 - phase * TAU) * y) / (wide * (.55 + .95 * lick))
    body = np.clip(1.25 - side, 0, 1) * np.clip((1.02 - y) * 3.2 * (.35 + lick), 0, 1)
    heat = np.clip(body * 1.55 - y * .72 + .10, 0, 1)
    stops = [(0, "#6A0812"), (.20, "#D9180E"), (.46, "#FF6410"), (.74, "#FFA726"), (1, "#FFE27A")]
    xs, cols = [q for q, _ in stops], np.array([rgb(q)[:3] for _, q in stops])
    col = np.stack([np.interp(heat, xs, cols[:, i]) for i in range(3)], -1)
    fade = np.clip((1 - np.abs(x)) * 6, 0, 1) * np.clip((1 - y) * 7, 0, 1)  # never touch the edge of the texture
    return np.dstack([col, np.clip(body * 3.2 - .35, 0, 1) * fade]).astype(np.float32)


def chrome(kind: str) -> np.ndarray:
    """Vertical reflection map: sky, a hard horizon, ground."""
    stops = {
        "bone": [(0, "#D9D3FF"), (.10, "#FFFFFF"), (.20, "#CFC6FF"), (.36, "#8F80EA"), (.47, "#43319C"), (.50, "#150A2C"),
                 (.545, "#2A0F3C"), (.60, "#FF9E6E"), (.72, "#FFE3BE"), (.88, "#FFFFFF"), (1, "#C9B8FF")],
        "lava": [(0, "#FFF7C4"), (.15, "#FFD65A"), (.33, "#FF8A2A"), (.47, "#E8112F"), (.50, "#3C0014"),
                 (.55, "#6B0420"), (.62, "#FF2E4D"), (.78, "#FF7A3C"), (.92, "#FFD27A"), (1, "#FF5A3C")],
    }[kind]
    y = np.linspace(0, 1, 96)
    xs = [s for s, _ in stops]
    cols = np.array([rgb(c)[:3] for _, c in stops])
    ramp = np.stack([np.interp(y, xs, cols[:, i]) for i in range(3)], 1)
    return np.dstack([ramp[:, None], np.ones((96, 1, 1))]).astype(np.float32)


def glint() -> np.ndarray:
    x = np.linspace(0, 1, 128)
    a = np.exp(-((x - .5) / .035) ** 2) + .45 * np.exp(-((x - .585) / .012) ** 2)
    return np.dstack([np.ones((1, 128, 3)), a[None, :, None]]).astype(np.float32)


TEX: dict = {}
GEO: dict = {}


def prepare(layout: str) -> None:
    """Build every mesh and texture once per process."""
    TEX.update(soft=soft(), halo=soft(48, 3.2), corona=corona(), asphalt=M.asphalt_texture(),
               flames=[flame(i) for i in range(8)], bone=chrome("bone"), lava=chrome("lava"), glint=glint(),
               moods={k: M.visor(k) for k in ("angry", "happy", "blink", "wide")})
    cap = LAYOUTS[layout]["cap"]
    face = M.Face(width=7.6, cut=1.9, weight=1.9, gap=1.05)
    GEO.update(duck=M.duck(), bus=M.bus(), volcano=M.volcano(), left=M.terrain(-1, 11), road=M.road(),
               post_l=M.lamp_post(-1), post_r=M.lamp_post(1), rail=M.guardrail(),
               trees=[M.drago(3, 1.25), M.drago(8, 1.0), M.drago(12, 1.45)],
               word=M.word("DIAVLO", cap, cap * .42, cap * .058, face),
               ink=face.measure("DIAVLO", 7.0) / (7 + face.weight) * cap)


# -- pieces of the frame ----------------------------------------------------------------

def sky(c: Canvas, k: Clock) -> np.ndarray:
    """Gradient by elevation, posterized the way a 16-bit framebuffer would show it."""
    ys = (c.t.cy - (np.arange(c.h) + .5)) / c.t.fy
    f, u = c.basis[2], c.basis[1]
    dy = f[1] + ys * u[1]
    el = np.degrees(np.arcsin(dy / np.sqrt(1 + ys ** 2)))
    stops = [(-30, "#150820"), (-3, "#2A0D34"), (-.6, "#7A1440"), (.8, "#FF6A3A"), (3.2, "#F02F55"), (8, "#A3186B"),
             (15, "#571473"), (24, "#25105A"), (36, "#0D0730"), (60, "#070318")]
    xs = [s for s, _ in stops]
    cols = np.array([rgb(h)[:3] for _, h in stops])
    ramp = np.stack([np.interp(el, xs, cols[:, i]) for i in range(3)], 1).astype(np.float32)
    ramp *= 1 + .10 * k.kick
    return np.broadcast_to(ramp[:, None], (c.h, c.w, 3)).copy()


def stars(c: Canvas, k: Clock) -> None:
    rng = np.random.default_rng(21)
    for i in range(110):
        az, el = rng.uniform(-1.0, 1.0), rng.uniform(.17, .72)
        p = c.eye + 300 * np.array([math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)])
        x, y, z = c.project(p)
        if z <= 0 or not (0 <= x < c.w - SS and 0 <= y < c.h - SS):
            continue
        x, y = int(x / SS) * SS, int(y / SS) * SS
        twinkle = .55 + .45 * math.sin(TAU * (k.t * rng.integers(1, 4) + rng.random()))
        c.rgb[y:y + SS, x:x + SS] += rgb("#E9DCFF")[:3] * twinkle * rng.uniform(.25, .95)


def eclipse(c: Canvas, k: Clock, at) -> np.ndarray:
    d = np.array([math.sin(at[0]) * math.cos(at[1]), math.sin(at[1]), math.cos(at[0]) * math.cos(at[1])])
    p = c.eye + d.astype(np.float32) * 290
    size = 112 * (1 + .035 * k.kick)
    c.sprite(p, size * 1.35, rgb("#FF2E4D", .34 + .16 * k.kick), TEX["halo"], ADD, ztest=False)
    c.sprite(p, size, rgb("#FFFFFF", .95 + .35 * k.kick), TEX["corona"], ADD, ztest=False, spin=TAU / 16 * k.wave())
    q = c.basis @ (p - c.eye)
    core = disc(q[0], q[1], q[2], size * .405, rgb("#07030C"), 40, e=1)
    c.draw(core, blend=OPAQUE, ztest=False, zwrite=False, view=True)
    return p


def backdrop(c: Canvas, k: Clock) -> None:
    rock, lava = GEO["volcano"]
    place = dict(rot=ry(-.42), t=(-88, -2.5, 205))
    lights = [Light(rgb("#FF5A2E"), .95 + .5 * k.kick, at=(-88, 76, 180), reach=90),
              Light(rgb("#FF3A5C"), .55, towards=(-.8, -.25, .3))]
    m = rock.move(**place)
    c.draw(m, lit(m, lights, np.stack([rgb("#5A1838")[:3], rgb("#4A2A78")[:3]]), eye=c.eye))
    m = lava.move(**place)
    m.c[..., :3] *= .82 + .55 * k.kick
    c.draw(m, bias=.004)
    top = vec(-88, 56, 205)
    rng = np.random.default_rng(5)
    for i in range(7):  # smoke, lit from below
        life = (k.t + i / 7) % 1.0
        s = 9 + 26 * life
        at = top + vec(-16 * life + rng.uniform(-3, 3), 2 + 40 * life, 3)
        col = rgb("#FF5A3A") * (1 - ease(life * 1.7)) + rgb("#3A1650") * ease(life * 1.7)
        col[3] = .50 * math.sin(math.pi * min(life * 1.15, 1)) ** .8
        c.sprite(at, s, col, TEX["soft"], ALPHA)
    c.sprite(top + vec(0, 3, 0), 26 + 16 * k.kick, rgb("#FF7A2E", .55 + .45 * k.kick), TEX["soft"], ADD)
    for i in range(64):  # lava bombs: launched on a beat, dead a beat later
        a, power = rng.uniform(-.95, .95), rng.uniform(.45, 1)
        life = (k.beat + rng.integers(0, 8) / 8) % 1.0
        x = math.sin(a) * power * 34 * life
        y = 44 * power * life * 1.55 - 66 * life * life * power
        heat = 1 - life
        c.sprite(top + vec(x, y, -2), .95 + .5 * heat, rgb("#FFB24A") * heat + rgb("#FF2E2E", 1) * (1 - heat), None, ADD)


def sea(c: Canvas, k: Clock, sun) -> None:
    """Dark water right of the road, with the eclipse burning a path across it."""
    far = quads([[(4.6, -1.6, 400), (420, -1.6, 400), (420, -1.6, -12), (4.6, -1.6, -12)]], rgb("#1C0A33"), e=1)
    c.draw(far)
    rng = np.random.default_rng(9)
    for i in range(170):
        z = 14 + 190 * rng.random() ** 2.0
        x = 6 + rng.random() * z * 1.25
        on = math.sin(TAU * (k.t * rng.integers(1, 4) + rng.random()))
        if on < 0:
            continue
        w = (.35 + rng.random()) * (1 + z * .022)
        glow = math.exp(-abs((x / z) - .30) * 3.2)
        col = rgb("#FF4A5E") * glow + rgb("#6A2AA8", 1) * (1 - glow)
        c.draw(quads([[(x - w, -1.55, z + .25), (x + w, -1.55, z + .25), (x + w, -1.55, z), (x - w, -1.55, z)]],
                     col * np.array([1, 1, 1, .55 + .6 * on * glow], np.float32), e=1), blend=ADD)


def coast(c: Canvas, k: Clock) -> None:
    """A headland with a lighthouse and the lights of a town, far off to starboard."""
    rng = np.random.default_rng(31)
    hill = []
    xs = np.linspace(70, 330, 15)
    hs = 5 + 11 * np.sin(np.linspace(.35, 2.6, 15)) + rng.uniform(-1.5, 2, 15)
    for i in range(14):
        hill.append([(xs[i], hs[i], 330), (xs[i + 1], hs[i + 1], 330), (xs[i + 1], -2, 330), (xs[i], -2, 330)])
    c.draw(quads(hill, rgb("#2A0F3E"), e=1))
    for i in range(46):
        x = rng.uniform(74, 326)
        y = rng.uniform(.5, max(1.0, np.interp(x, xs, hs) * .62))
        on = .55 + .45 * math.sin(TAU * (k.t * rng.integers(1, 3) + rng.random()))
        c.sprite(vec(x, y, 328), .85, (M.GOLD if rng.random() < .75 else M.CYAN) * np.array([1, 1, 1, .9 * on], np.float32),
                 None, ADD)
    foot = vec(197, 13, 300)
    shaft = M.loft([M.ring(*foot, 3.0, 3.0, 8), M.ring(foot[0], foot[1] + 25, foot[2], 1.9, 1.9, 8)], rgb("#E9DDF2"))
    c.draw(shaft, lit(shaft, [Light(rgb("#FF5A6A"), .7, towards=(.8, -.1, .2))], rgb("#6A4A8C")[:3], eye=c.eye))
    c.draw(M.box(foot[0] - 2.6, foot[1] + 25, 297, foot[0] + 2.6, foot[1] + 26, 303, rgb("#3A1A50"), e=.6))
    lamp = foot + vec(0, 28, 0)
    c.draw(M.box(foot[0] - 1.6, foot[1] + 26, 298, foot[0] + 1.6, foot[1] + 30, 302, rgb("#FFF0C0"), e=1))
    for half in (0, math.pi):
        a = TAU * k.t + half
        d = vec(math.cos(a), .02, math.sin(a))
        facing = max(0.0, -d[2])
        tip = lamp + d * 95
        wide = 7 * (1 + .6 * facing)
        col = np.array([rgb("#FFE9B0", .75)] * 4)
        col[1, 3] = col[2, 3] = 0
        c.draw(quads([[lamp + vec(0, .7, 0), tip + vec(0, wide, 0), tip - vec(0, wide, 0), lamp - vec(0, .7, 0)]], col, e=1),
               blend=ADD, ztest=False)
        c.sprite(lamp, 5 + 13 * facing ** 6, rgb("#FFF0C8", .5 + .9 * facing ** 6), TEX["soft"], ADD, ztest=False)


def world(c: Canvas, k: Clock, lights, ambient) -> None:
    shift = M.PERIOD * k.t
    tiles = [shift + M.PERIOD * n for n in (-2, -1, 0, 1, 2, 3)]
    rock, cracks = GEO["left"]
    asphalt, paint = GEO["road"]
    for z in tiles:
        m = rock.move(t=(0, 0, z))
        c.draw(m, lit(m, lights, ambient, eye=c.eye))
        m = cracks.move(t=(0, 0, z))
        m.c[..., :3] *= .75 + .6 * k.kick
        c.draw(m, bias=.003)
        m = asphalt.move(t=(0, 0, z))
        c.draw(m, lit(m, lights, ambient * 1.6, eye=c.eye), tex=TEX["asphalt"])
        c.draw(paint.move(t=(0, 0, z)), bias=.004)
        m = GEO["rail"].move(t=(0, 0, z))
        c.draw(m, lit(m, lights, ambient * 1.2, eye=c.eye))
        for off, tree, x, spin in ((9, 0, -8.6, .3), (25, 1, -6.9, 1.4), (39, 2, -11.5, 2.2)):
            m = GEO["trees"][tree].move(rot=ry(spin), t=(x, .1, z + off))
            c.draw(m, lit(m, lights, ambient * 1.35, eye=c.eye))
        for off, name in ((0, "post_r"), (24, "post_r"), (12, "post_l"), (36, "post_l")):
            pole, head = GEO[name]
            m = pole.move(t=(0, 0, z + off))
            c.draw(m, lit(m, lights, ambient * 1.6, eye=c.eye))
            m = head.move(t=(0, 0, z + off))
            c.draw(m)
            mid = m.p.reshape(-1, 3).mean(0)
            c.sprite(mid, 1.5, rgb("#FFB45A", .55), TEX["soft"], ADD)
            pool = quads([[(mid[0] - 2.6, .03, mid[2] + 2.2), (mid[0] + 2.6, .03, mid[2] + 2.2),
                           (mid[0] + 2.6, .03, mid[2] - 2.2), (mid[0] - 2.6, .03, mid[2] - 2.2)]],
                         rgb("#FFA24A", .34), e=1)
            c.draw(pool, tex=TEX["soft"], blend=ADD, bias=.006)


def beams(c: Canvas, k: Clock) -> None:
    """Club lasers fanning out from behind the speaker wall."""
    cols = [M.CYAN, M.PINK, M.LIME, M.VIOLET]
    for side in (-1, 1):
        for i in range(4):
            a = side * (.42 + i * .27 + .16 * math.sin(TAU * (k.t * (1 + i % 2) + i * .23 + (.5 if side > 0 else 0))))
            root = vec(side * 2.2, 5.0, 3.6)
            d = vec(math.sin(a), math.cos(a) * .92, .55)
            n = vec(math.cos(a), -math.sin(a), 0)
            tip = root + d * 46
            on = .16 + .30 * env(k.beat + i * .25 + (.5 if side > 0 else 0), 2.6)
            q = [root + n * .05, tip + n * 1.5, tip - n * 1.5, root - n * .05]
            col = np.array([cols[(i + (side > 0) * 2) % 4]] * 4, np.float32)
            col[0, 3] = col[3, 3] = on * 1.7
            col[1, 3] = col[2, 3] = 0.0
            c.draw(quads([q], col, e=1), blend=ADD)


def rig(c: Canvas, k: Clock, lights, ambient, bounce: float) -> None:
    """The guagua, its sound system and the driver of the whole thing."""
    bus = GEO["bus"]
    lift = vec(0, bounce, 0)
    lean = rz(.012 * k.wave(2))
    put = lambda m, **kw: m.move(**kw).move(rot=lean, t=lift)
    show = lambda m, a=1.0, **kw: c.draw(m, lit(m, lights, ambient * a, eye=c.eye), **kw)

    # light spilled on the road
    under = [M.CYAN, M.PINK, M.VIOLET, M.PINK][int(k.beat) % 4]
    glow = quads([[(-3.6, .035, 10.4), (3.6, .035, 10.4), (3.6, .035, -2.4), (-3.6, .035, -2.4)]],
                 under * np.array([1, 1, 1, .45 + .6 * k.kick], np.float32), e=1)
    c.draw(glow, tex=TEX["soft"], blend=ADD, bias=.008)
    for sx in (-1.2, 1.2):
        pool = quads([[(sx * 1.5 - 2.0, .04, .2), (sx * 1.5 + 2.0, .04, .2), (sx * 1.9 + 2.4, .04, -7.5),
                       (sx * 1.9 - 2.4, .04, -7.5)]], rgb("#FFCF8A", .50), e=1)
        c.draw(pool, tex=TEX["soft"], blend=ADD, bias=.008)

    show(put(bus["body"]))
    w = put(bus["windows"])
    party = [M.PINK, M.CYAN, M.VIOLET, M.GOLD, M.LIME]
    for i in range(len(w.c) // 2):
        w.c[2 * i:2 * i + 2, :, :3] = party[(i * 2 + int(k.beat * 2)) % 5][:3] * (.55 + .5 * k.kick)
    c.draw(w, bias=.002)
    c.draw(put(M.windscreen((k.t * 2) % 1.0)), blend=ADD, bias=.004)
    c.draw(put(bus["sign"]), tex=M.led_sign("0 DIAVLO", 64, 8), bias=.004)
    c.draw(put(bus["lamps"]), bias=.004)

    roof = M.BUS_H
    # speaker wall: two rows of four, wider than the bus, on a truss
    truss = join(M.box(-4.2, roof, 3.2, 4.2, roof + .16, 3.5, rgb("#3A2F48")),
                 M.box(-4.2, roof, 2.2, 4.2, roof + .10, 2.4, rgb("#3A2F48")))
    show(put(truss))
    trims = [M.PINK, M.CYAN, M.CYAN, M.PINK]
    for row in range(2):
        for col in range(4):
            x, y = (col - 1.5) * 1.72, roof + .14 + row * 1.42
            hit = k.kick if (row + col) % 2 == 0 else k.snare
            t = dict(rot=ry((col - 1.5) * -.10), t=(x, y, 2.35 + abs(col - 1.5) * -.10))
            trim = trims[(col + row) % 4] * (.75 + .6 * hit)
            show(put(M.cabinet(1.64, 1.36, .95, np.append(trim[:3], 1)), **t), 1.25)
            cone = M.woofer(.53, .17 * hit, np.append(trims[(col + row + 1) % 4][:3] * (.55 + .9 * hit), 1))
            show(put(cone.move(t=(0, .66, -.02)), **t), 1.5, bias=.002)

    # flame jets on beats one and three, a cough on two and four
    for sx in (-1, 1):
        base = vec(sx * 4.05, roof + 1.35, 2.3) + lift
        show(M.box(-.17, -1.3, -.17, .17, 0, .17, rgb("#6A5A7C")).move(t=base))
        b = k.beat % 1.0
        big = int(k.beat) % 2 == 0
        size = (1.0 if big else .42) * max(0.0, 1 - b * 1.25) ** .7
        if size > .02:
            h = 3.2 * size * (.70 + .5 * min(b * 6, 1))
            tex = TEX["flames"][(k.frame + (sx > 0) * 3) % 8]
            wide = 1.45 * size ** .5
            c.sprite(base + vec(0, h * .92, 0), (wide, h), rgb("#FFFFFF", 1.0), tex, ALPHA)
            c.sprite(base + vec(0, h * .80, -.05), (wide * .55, h * .8), rgb("#FF9A40", .38), tex, ADD)
            c.sprite(base + vec(0, h * .5, 0), 2.3 * size, rgb("#FF6A2A", .26), TEX["soft"], ADD)

    # booth with a working equalizer
    rng = np.random.default_rng(k.frame // 3 + 40)
    n = 16
    curve = .30 + .55 * np.exp(-np.arange(n) / 4.5) * k.kick + .45 * np.exp(-((np.arange(n) - 9) / 3) ** 2) * k.snare \
        + .22 * np.exp(-((np.arange(n) - 14) / 2) ** 2) * k.hat
    levels = np.clip((curve + .16) * (.78 + .5 * rng.random(n)), .12, 1)
    booth = M.box(-1.62, roof, .42, 1.62, roof + .80, 1.35, rgb("#1D1528"))
    show(put(booth), 1.2)
    panel = quads([[(-1.52, roof + .74, .405), (1.52, roof + .74, .405), (1.52, roof + .10, .405), (-1.52, roof + .10, .405)]],
                  np.ones(4, np.float32), e=1)
    c.draw(put(panel), tex=M.eq_panel(levels), bias=.003)

    # the duck gets its own key light: white feathers burn out under the stage rig
    duck_light = [Light(rgb("#FFF4FF"), .50, towards=(.55, -.50, .65)), Light(rgb("#FF2E78"), .62, towards=(-.8, -.1, -.55)),
                  Light(rgb("#FF8A4A"), .50, towards=(.85, -.1, -.5))] + lights[3:]
    half = k.beat / 2
    nod = env(k.beat, 3.4)
    pump = lambda phase: .62 + .52 * math.cos(TAU * (k.beat + phase)) * (.6 + .4 * k.kick)
    mood = "angry"
    if 30 <= k.frame < 36:
        mood = "happy"
    elif k.frame in (23, 24):
        mood = "blink"
    elif k.frame in (12, 13, 14, 36, 37, 38):
        mood = "wide"
    parts = M.pose(GEO["duck"], bob=.20 * nod, yaw=.42 * math.sin(TAU * half + .5) - .10, tilt=-.30 - .16 * nod,
                   jaw=.42 * k.snare, squash=.075 * k.kick - .02, wing_l=pump(0), wing_r=pump(.5),
                   sway=.45 * math.sin(TAU * half), tail=.35 * math.sin(TAU * half + 1.2),
                   lean=.045 * math.sin(TAU * half))
    for name, m in parts.items():
        m = put(m.move(s=1.36), t=(0, roof + .22, 1.70))
        if name == "eyes":
            c.draw(m, tex=TEX["moods"][mood])
        elif name == "lamps":
            m.c[..., :3] = M.CYAN[:3] * (.6 + .6 * k.kick)
            c.draw(m)
        elif name in ("chain", "pendant"):
            show(m, 2.0)
        else:
            c.draw(m, lit(m, duck_light, ambient * .92, eye=c.eye))

    for sx in (-1, 1):  # headlight flares
        p = vec(sx * 1.22, 1.02, -.3) + lift
        c.sprite(p, 1.25, rgb("#FFE2A6", .85), TEX["soft"], ADD)
        c.sprite(p, (4.6, .10), rgb("#FFB98A", .55), TEX["soft"], ADD)


def embers(c: Canvas, k: Clock) -> None:
    rng = np.random.default_rng(77)
    for i in range(90):
        life = (k.t * rng.integers(1, 3) + rng.random()) % 1.0
        x = rng.uniform(-9, 9)
        y = rng.uniform(0, 3) + 6.5 * life
        z = rng.uniform(-5, 4) + 13 * life
        s = rng.uniform(.018, .05)
        fade = math.sin(math.pi * life)
        c.sprite(vec(x + .5 * math.sin(TAU * life + i), y, z), s, rgb("#FF8A3A", 1.2 * fade), None, ADD)


def logo(c: Canvas, k: Clock, cfg: dict) -> None:
    """The title: chrome lettering floating in front of the lens."""
    width, sy = cfg["logo"]
    sy *= SS
    depth = c.t.fx * GEO["ink"] / (width * SS)
    y0 = -(sy - c.t.cy) / c.t.fy * depth
    turn = ry(.13 * k.wave()) @ rx(-.05 + .035 * k.wave(1, .25))
    punch = 1 + .055 * k.kick
    cap = cfg["cap"]
    back = quads([[(-GEO["ink"] * .66, cap * 1.25, .7), (GEO["ink"] * .66, cap * 1.25, .7),
                   (GEO["ink"] * .66, -cap * 1.25, .7), (-GEO["ink"] * .66, -cap * 1.25, .7)]], rgb("#0A0212", .92), e=1)
    c.draw(back.move(t=(0, y0, depth)), tex=TEX["soft"], blend=ALPHA, ztest=False, view=True)
    back.c[:] = rgb("#FF2440", .30 + .45 * k.kick)
    c.draw(back.move(t=(0, y0, depth)), tex=TEX["soft"], blend=ADD, ztest=False, view=True)
    c.depth[:] = 0  # the title is an overlay: it never sinks into the scene
    sweep = ((k.t * 2 + .35) % 1.0)
    for i, letter in enumerate(GEO["word"]):
        hop = .11 * cap * env(k.beat - .06 * i, 5.0)
        hot = letter["char"] in "AV"
        tex = TEX["lava" if hot else "bone"]
        place = lambda m: m.move(s=punch, pivot=(0, 0, 0)).move(rot=turn, t=(0, y0 + hop, depth), pivot=(0, 0, 0))
        side = letter["side"].copy()
        side.c[..., :3] = rgb("#7A0620" if hot else "#3A1A6A")[:3]
        s = place(side)
        shade = .55 + .45 * np.clip(s.n[..., 1:2] * .7 + .5, 0, 1)
        s.c[..., :3] *= shade * (1.15 + .5 * k.kick)
        c.draw(s, view=True)
        for part in ("bevel", "front"):
            m = place(letter[part])
            ref = letter[part]
            v = .5 - ref.p[..., 1] / cap * (.90 if part == "front" else .55)
            v = v + m.n[..., 1] * -(.0 if part == "front" else .34) + .045 * k.wave() + m.n[..., 0] * .30
            m.u[..., 0], m.u[..., 1] = 0, np.clip(v, .004, .996)
            c.draw(m, tex=tex, view=True)
            g = (ref.p[..., 0] - ref.p[..., 1] * 1.25) / (GEO["ink"] * 1.5) + .5
            m.u[..., 0], m.u[..., 1] = np.clip(g - sweep * 1.9 + .95, 0, .999), 0
            m.c[:] = rgb("#FFFFFF", .95)
            c.draw(m, tex=TEX["glint"], blend=ADD, view=True, bias=.001)


# -- frame ----------------------------------------------------------------------------

BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) / 16 - .47


def stamp(img: np.ndarray, text: str, cx: float, y: int, colour, scale=1) -> None:
    x0 = int(round(cx - bitface.width(text) * scale / 2))
    for dx, dy, col in ((scale, scale, (.03, .01, .05)), (0, 0, colour)):
        for x, yy in bitface.cells(text):
            img[y + yy * scale + dy:y + (yy + 1) * scale + dy, x0 + x * scale + dx:x0 + (x + 1) * scale + dx] = col


def finish(hdr: np.ndarray, k: Clock, cfg: dict) -> np.ndarray:
    """Bloom, grade, lettering, then 5 bits per channel with ordered dither."""
    img = cv2.resize(hdr, cfg["size"], interpolation=cv2.INTER_AREA)
    hot = np.clip(img - .78, 0, 1.6)
    bloom = sum(w * cv2.GaussianBlur(hot, (0, 0), s) for s, w in ((1.6, .42), (4.5, .40), (12, .42)))
    img = img + bloom
    h, w = img.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    v = ((xx / w - .5) / .62) ** 2 + ((yy / h - .5) / .66) ** 2
    img *= (1 - .42 * np.clip(v - .28, 0, 1))[..., None]
    img = np.clip(img, 0, 1)
    grey = img.mean(2, keepdims=True)
    img = np.clip(grey + (img - grey) * 1.12, 0, 1)
    img = img * img * (3 - 2 * img) * .35 + img * .65
    if k.frame % 24 < 17:
        stamp(img, "PRESS START", w / 2, cfg["press"], (1.0, .93, .70))
    lev = 31
    d = np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w, None]
    return (np.clip(np.round(img * lev + d * .9), 0, lev) / lev * 255).astype(np.uint8)


def render(frame: int, layout: str) -> np.ndarray:
    """One finished frame, unscaled, as 8-bit RGB."""
    if not GEO:
        prepare(layout)
    cfg = LAYOUTS[layout]
    k = Clock(frame)
    w, h = cfg["size"]
    c = Canvas(w * SS, h * SS, cfg["focal"] * SS)
    a = cfg["base"] + .062 * k.wave()
    shake = .035 * k.kick
    eye = (-math.sin(a) * cfg["radius"], cfg["eye"] + .10 * k.wave(1, .25) + shake * math.sin(k.frame * 2.4),
           -math.cos(a) * cfg["radius"])
    c.look(eye, (.15, cfg["aim"], 1.0), roll=.014 * k.wave(1, .1))
    c.begin(sky(c, k))
    stars(c, k)
    aim = math.atan2(c.basis[2][0], c.basis[2][2])
    sun = eclipse(c, k, (aim * .62 + cfg["sun"][0], cfg["sun"][1]))
    c.back[:] = c.rgb
    c.back[:] = sky(c, k)
    backdrop(c, k)
    coast(c, k)
    c.fog(26, .013)
    sea(c, k, sun)
    fire = 1.0 if int(k.beat) % 2 == 0 else .4
    flash = fire * max(0, 1 - (k.beat % 1) * 1.6)
    lights = [Light(rgb("#FFF0FF"), .74, towards=(.45, -.55, .80)),
              Light(rgb("#FF2E5A"), .80, towards=(-.75, -.25, -.65)),
              Light(rgb("#FF7A3A"), .55, towards=(.80, -.20, -.60)),
              Light(rgb("#FF8A3A"), 1.1 * flash, at=(-4.0, 6.0, .8), reach=9),
              Light(rgb("#FF8A3A"), 1.1 * flash, at=(4.0, 6.0, .8), reach=9),
              Light(M.CYAN if int(k.beat) % 2 else M.PINK, .9 * k.kick + .2, at=(0, 3.6, -.6), reach=4.2)]
    ambient = np.stack([rgb("#4A1E44")[:3], rgb("#6A5AA8")[:3]])
    world(c, k, lights[:3], ambient)
    beams(c, k)
    c.fog(26, 0)
    rig(c, k, lights, ambient, .05 * k.kick + .02 * k.wave(8))
    embers(c, k)
    logo(c, k, cfg)
    return finish(c.rgb, k, cfg)
