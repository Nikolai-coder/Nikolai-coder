"""The HUD kit: plates, chrome lettering, pixel text, read-outs and light.

Wide plates are 846 units across because that is how many pixels GitHub gives a
profile README on a desktop. One unit is one pixel there, so the pixel type
stays razor sharp.
"""

from __future__ import annotations

import math

from . import bitface
from .svg import Doc, n, plate, polygon, tag
from .theme import BAR, BEAT, BONE, DEEP, DUST, EDGE, GOLD, Glow, HAZE, MONO, NIGHT, PANEL, RED, mix
from .typeface import Face

WIDE, TALL = 846, 366  # canvas widths: desktop, phone

TITLE = Face(width=7.0, cut=1.9, weight=1.9, gap=1.05)  # the cut used on the title screen
PLAIN = Face(width=5.6, cut=1.5, weight=1.25, gap=1.5)

# Motion is decoration. Anyone who asked their system for less of it gets none.
REDUCED_MOTION = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"


def begin(doc: Doc) -> None:
    doc.style(f"text{{font-family:{MONO};font-weight:600}}.b{{shape-rendering:crispEdges}}", REDUCED_MOTION)


# -- pixel text --------------------------------------------------------------------

def bits(doc: Doc, string: str, x: float, y: float, scale: float, fill: str, anchor: str = "start",
         shadow: str | None = None, **attributes: object) -> str:
    """Set ``string`` in FACTORY BIT with its top edge at ``y``."""
    string = bitface.clean(string)
    wide = bitface.width(string) * scale
    x -= {"start": 0, "middle": wide / 2, "end": wide}[anchor]
    placed, cursor = [], 0
    for char in string:
        if char != " ":
            name = f"b{ord(char):x}"
            if name not in doc.known:
                doc.known.add(name)
                doc.define(tag("path", id=name, d=bitface.outline(char)))
            placed.append(f'<use href="#{name}"' + (f' x="{cursor}"' if cursor else "") + "/>")
        cursor += len(bitface.GLYPHS[char][0]) + bitface.GAP
    body = "".join(placed)
    out = ""
    if shadow:
        out = tag("g", body, transform=f"translate({n(x + scale)} {n(y + scale)})scale({n(scale)})", fill=shadow, class_="b")
    attributes = {**attributes}
    kind = " ".join(filter(None, ["b", str(attributes.pop("class_", "") or "")]))
    return out + tag("g", tag("g", body, transform=f"translate({n(x)} {n(y)})scale({n(scale)})"), fill=fill, class_=kind,
                     **attributes)


def span(string: str, scale: float) -> float:
    return bitface.width(string) * scale


def wrap(string: str, limit: float, scale: float) -> list[str]:
    """Greedy word wrap by measured width."""
    rows: list[str] = []
    for word in string.split():
        if rows and span(f"{rows[-1]} {word}", scale) <= limit:
            rows[-1] += f" {word}"
        else:
            rows.append(word)
    return rows


# -- chrome lettering -------------------------------------------------------------------

CHROME = {
    "bone": ((0, "#B9AEFF"), (12, "#FFFFFF"), (30, "#B7ABF6"), (47, "#4B3AA8"), (50, "#170B30"), (55, "#3B1650"),
             (61, "#FF9E6E"), (74, "#FFE3BE"), (90, "#FFFFFF"), (100, "#C9B8FF")),
    "lava": ((0, "#FFF7C4"), (15, "#FFD65A"), (34, "#FF8A2A"), (47, "#E8112F"), (50, "#46001A"), (56, "#8A0628"),
             (62, "#FF2E4D"), (78, "#FF7A3C"), (92, "#FFD27A"), (100, "#FF5A3C")),
}


def chrome(doc: Doc, string: str, x: float, y: float, cap: float, metal: str = "bone", anchor: str = "start",
           depth: int = 6, face: Face = TITLE, side: str = "#3A1A6A", glint: float = 2 * BAR, delay: float = 0.0,
           limit: float | None = None) -> tuple[str, float, float]:
    """Extruded lettering with a horizon in it and a light that crosses it. Returns (markup, width, cap)."""
    if limit:
        cap = min(cap, cap * limit / face.measure(string, cap))
    setting = face.set(string, x, y, cap, anchor)
    name = doc.uid("w")
    band = setting.band(doc)
    half = setting.stroke / 2
    top, bottom = y - half, y + cap + half
    metal_id = doc.uid("m")
    doc.define(
        tag("g", setting.shape(), id=name, clip_path=f"url(#{band})"),
        tag("linearGradient", "".join(tag("stop", offset=f"{at}%", stop_color=c) for at, c in CHROME[metal]), id=metal_id,
            gradientUnits="userSpaceOnUse", x1="0", x2="0", y1=n(top), y2=n(bottom)),
    )
    out = []
    for step in range(depth, 0, -1):
        shade = mix(side, NIGHT, 0.55 * step / depth)
        out.append(f'<use href="#{name}" x="{step}" y="{step}" stroke="{shade}"/>')
    out.append(f'<use href="#{name}" stroke="url(#{metal_id})"/>')
    if glint:
        mask, beam = doc.uid("k"), doc.uid("g")
        wide = cap * 0.9
        doc.define(
            tag("mask", f'<use href="#{name}" stroke="#fff"/>', id=mask, maskUnits="userSpaceOnUse",
                x=n(setting.x - 8), y=n(top - 4), width=n(setting.width + 16), height=n(bottom - top + 8)),
            tag("linearGradient", tag("stop", offset="0", stop_color="#fff", stop_opacity="0")
                + tag("stop", offset=".45", stop_color="#fff", stop_opacity=".95")
                + tag("stop", offset=".55", stop_color="#fff", stop_opacity=".95")
                + tag("stop", offset="1", stop_color="#fff", stop_opacity="0"), id=beam),
        )
        travel = setting.width + 3 * wide
        move = doc.uid("sw")
        out.append(tag("g", tag("g", tag("rect", x=n(setting.x - 2 * wide), y=n(top - 4), width=n(wide * .8),
                                         height=n(bottom - top + 8), fill=f"url(#{beam})", transform="skewX(-24)"),
                                class_=move), mask=f"url(#{mask})", transform=None))
        doc.style(f"@keyframes {move}{{0%,55%{{transform:translateX(0)}}85%,100%{{transform:translateX({n(travel + bottom * .45)}px)}}}}"
                  f".{move}{{animation:{move} {n(glint)}s {n(delay)}s linear infinite}}")
    return "".join(out), setting.width, cap


# -- plates --------------------------------------------------------------------------------

def dither(doc: Doc, name: str, colour: str, level: int = 4) -> str:
    """A 4 by 4 ordered dither as a pattern of 2 unit cells; ``level`` of 16 cells are lit."""
    order = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5]
    cells = "".join(f"M{(i % 4) * 2} {(i // 4) * 2}h2v2h-2z" for i, rank in enumerate(order) if rank < level)
    doc.define(tag("pattern", tag("path", d=cells, fill=colour), id=name, width="8", height="8",
                   patternUnits="userSpaceOnUse"))
    return f"url(#{name})"


def mount(doc: Doc, glow: Glow, cut: float = 18) -> str:
    """The plate every module sits on. Returns the id of the clip path of its inner area."""
    w, h = doc.width, doc.height
    outer = polygon(plate(1.5, 1.5, w - 3, h - 3, cut))
    doc.define(
        tag("clipPath", tag("polygon", points=polygon(plate(3, 3, w - 6, h - 6, cut - 1))), id="in"),
        tag("linearGradient", tag("stop", offset="0", stop_color=PANEL) + tag("stop", offset="1", stop_color=NIGHT),
            id="pl", x1="0", y1="0", x2=".25", y2="1"),
        tag("linearGradient", tag("stop", offset="0", stop_color=glow.main) + tag("stop", offset=".45", stop_color=EDGE)
            + tag("stop", offset=".7", stop_color=EDGE) + tag("stop", offset="1", stop_color=glow.second), id="ed",
            x1="0", y1="0", x2="1", y2="1"),
    )
    doc.add(tag("polygon", points=outer, fill="url(#pl)"),
            tag("rect", x="4", y="4", width=n(w - 8), height=n(h - 8), clip_path="url(#in)",
                fill=dither(doc, "dt", mix(PANEL, EDGE, .55), 2), class_="b"))
    return "in"


def rim(doc: Doc, cut: float = 18) -> None:
    """The lit edge and the maker's mark, drawn last."""
    w, h = doc.width, doc.height
    doc.add(tag("polygon", points=polygon(plate(1.5, 1.5, w - 3, h - 3, cut)), fill="none", stroke="url(#ed)", stroke_width="3"),
            tag("path", d=f"M6 {n(cut + 11)}L{n(cut + 11)} 6", stroke=RED, stroke_width="3"))


def eclipse(doc: Doc, cx: float, cy: float, r: float, glow: Glow) -> str:
    """The sun of the title screen, in the colours of this plate. It breathes on the beat."""
    halo, ringed = doc.uid("ha"), doc.uid("co")
    doc.define(
        tag("radialGradient", tag("stop", offset=".30", stop_color=glow.main, stop_opacity=".85")
            + tag("stop", offset=".55", stop_color=glow.main, stop_opacity=".32")
            + tag("stop", offset="1", stop_color=glow.second, stop_opacity="0"), id=halo),
        tag("radialGradient", tag("stop", offset=".80", stop_color="#fff", stop_opacity="0")
            + tag("stop", offset=".86", stop_color="#fff") + tag("stop", offset=".91", stop_color=glow.main, stop_opacity=".9")
            + tag("stop", offset="1", stop_color=glow.main, stop_opacity="0"), id=ringed),
    )
    rays = []
    for i in range(16):
        a = math.tau * i / 16
        reach = r * (2.5 if i % 2 else 1.9)
        half = 0.055 if i % 2 else 0.035
        rays.append(f"M{n(cx + math.cos(a - half) * r)} {n(cy + math.sin(a - half) * r)}"
                    f"L{n(cx + math.cos(a) * reach)} {n(cy + math.sin(a) * reach)}"
                    f"L{n(cx + math.cos(a + half) * r)} {n(cy + math.sin(a + half) * r)}z")
    doc.style(f"@keyframes beat{{0%{{opacity:1;transform:scale(1.07)}}70%,100%{{opacity:.78;transform:scale(1)}}}}"
              f".beat{{animation:beat {n(BEAT)}s ease-out infinite;transform-origin:{n(cx)}px {n(cy)}px}}"
              f"@keyframes turn{{to{{transform:rotate(45deg)}}}}"
              f".turn{{animation:turn {n(2 * BAR)}s linear infinite;transform-origin:{n(cx)}px {n(cy)}px}}")
    return (tag("circle", cx=n(cx), cy=n(cy), r=n(r * 2.3), fill=f"url(#{halo})", class_="beat")
            + tag("path", d="".join(rays), fill=glow.main, opacity=".42", class_="turn")
            + tag("circle", cx=n(cx), cy=n(cy), r=n(r * 1.17), fill=f"url(#{ringed})", class_="beat")
            + tag("circle", cx=n(cx), cy=n(cy), r=n(r), fill=NIGHT))


def embers(doc: Doc, x: float, y: float, w: float, h: float, colours: list[str], count: int = 14, seed: int = 1) -> str:
    """Square sparks drifting up."""
    out = []
    spin = seed * 7919
    for i in range(count):
        spin = (spin * 1103515245 + 12345) % 2 ** 31
        px = x + (spin % 1000) / 1000 * w
        size = 2 + spin // 1000 % 3
        slot = spin // 7 % 5
        out.append(tag("rect", x=n(round(px)), y=n(y + h), width=n(size), height=n(size), fill=colours[i % len(colours)],
                       class_=f"em e{slot}", style=f"animation-delay:{n(-(spin // 31 % 1000) / 1000 * 4.8)}s"))
    doc.style(f"@keyframes em{{0%{{transform:translate(0,0);opacity:0}}15%{{opacity:1}}70%{{opacity:.9}}"
              f"100%{{transform:translate(14px,{n(-h)}px);opacity:0}}}}.em{{animation:em 4.8s linear infinite}}"
              ".e1{animation-duration:3.6s}.e2{animation-duration:6s}.e3{animation-duration:4.2s}")
    return "".join(out)


# -- read-outs -------------------------------------------------------------------------------

def stat(doc: Doc, x: float, y: float, label: str, value: str, colour: str, big: float = 3, small: float = 2) -> tuple[str, float]:
    """A figure over its label. Returns (markup, width)."""
    wide = max(span(value, big), span(label, small))
    return (bits(doc, value, x, y, big, colour, shadow=NIGHT) + bits(doc, label, x, y + 7 * big + 6, small, DUST), wide)


def meter(doc: Doc, x: float, y: float, w: float, h: float, share: float | None, colours: tuple[str, str], cells: int = 24,
          name: str = "xp") -> str:
    """A segmented bar that charges up to ``share`` and holds. The final state is what a still image shows.

    ``None`` means there is no figure to show: the bar then runs without ever claiming a percentage.
    """
    grad = doc.uid("mt")
    doc.define(tag("linearGradient", tag("stop", offset="0", stop_color=colours[0]) + tag("stop", offset="1", stop_color=colours[1]),
                   id=grad, gradientUnits="userSpaceOnUse", x1=n(x), x2=n(x + w), y1="0", y2="0"))
    pitch = w / cells
    if share is None:
        cell = "".join(f"M{n(x + i * pitch)} {n(y)}h{n(pitch - 3)}v{n(h)}h{n(3 - pitch)}z" for i in range(cells))
        comet = "".join(tag("path", d=f"M{n(x - (q + 1) * pitch)} {n(y)}h{n(pitch - 3)}v{n(h)}h{n(3 - pitch)}z",
                            fill=f"url(#{grad})" if q else "#fff", opacity=n(1 - q * .16)) for q in range(6))
        clip = doc.uid("mc")
        doc.define(tag("clipPath", tag("rect", x=n(x), y=n(y - 1), width=n(w), height=n(h + 2)), id=clip))
        steps = cells + 7
        doc.style(f"@keyframes run{{to{{transform:translateX({n(steps * pitch)}px)}}}}.run{{animation:run {n(BAR)}s steps({steps}) infinite}}")
        return tag("path", d=cell, fill=EDGE, opacity=".55") + tag("g", tag("g", comet, class_="run"), clip_path=f"url(#{clip})")
    lit = max(0, min(cells, round(share * cells)))
    back = "".join(f"M{n(x + i * pitch)} {n(y)}h{n(pitch - 3)}v{n(h)}h{n(3 - pitch)}z" for i in range(cells))
    front = "".join(f"M{n(x + i * pitch)} {n(y)}h{n(pitch - 3)}v{n(h)}h{n(3 - pitch)}z" for i in range(lit))
    clip = doc.uid("mc")
    doc.define(tag("clipPath", tag("rect", x=n(x), y=n(y - 1), width=n(w), height=n(h + 2), class_=name), id=clip))
    doc.style(f"@keyframes {name}{{0%{{transform:translateX({n(-w)}px)}}22%,100%{{transform:none}}}}"
              f".{name}{{animation:{name} {n(4 * BAR)}s cubic-bezier(.2,.7,.2,1) infinite}}")
    glow = ""
    if lit:
        glow = tag("rect", x=n(x + (lit - 1) * pitch), y=n(y), width=n(pitch - 3), height=n(h), fill="#fff", class_="tip")
        doc.style(f"@keyframes tip{{0%,100%{{opacity:.95}}50%{{opacity:.15}}}}.tip{{animation:tip {n(BEAT)}s linear infinite}}")
    return (tag("path", d=back, fill=EDGE, opacity=".55") + tag("g", tag("path", d=front, fill=f"url(#{grad})") + glow,
                                                               clip_path=f"url(#{clip})"))


def tab(doc: Doc, x: float, y: float, label: str, fill: str, ink: str = NIGHT, scale: float = 2) -> tuple[str, float]:
    """A slanted name tag. Returns (markup, width)."""
    h = 7 * scale + 12
    w = span(label, scale) + 24 + h * .5
    shape = [(x + h * .5, y), (x + w, y), (x + w - h * .5, y + h), (x, y + h)]
    return tag("polygon", points=polygon(shape), fill=fill) + bits(doc, label, x + 12 + h * .25, y + 6, scale, ink), w


def burst(doc: Doc, cx: float, cy: float, r: float, label: str, fill: str = GOLD, ink: str = NIGHT) -> str:
    """A spinning price-tag star that shouts."""
    points = []
    for i in range(24):
        k = r if i % 2 == 0 else r * .78
        points.append((cx + math.cos(math.tau * i / 24) * k, cy + math.sin(math.tau * i / 24) * k))
    name = doc.uid("bu")
    doc.style(f"@keyframes {name}{{to{{transform:rotate(360deg)}}}}.{name}{{animation:{name} {n(5 * BAR)}s linear infinite;"
              f"transform-origin:{n(cx)}px {n(cy)}px}}@keyframes {name}p{{0%{{transform:rotate(-12deg) scale(1.14)}}"
              f"60%,100%{{transform:rotate(-12deg) scale(1)}}}}.{name}p{{animation:{name}p {n(BEAT)}s ease-out infinite;"
              f"transform-origin:{n(cx)}px {n(cy)}px;transform:rotate(-12deg)}}")
    return (tag("polygon", points=polygon([(x + 4, y + 4) for x, y in points]), fill=NIGHT, opacity=".7", class_=name)
            + tag("polygon", points=polygon(points), fill=fill, class_=name)
            + tag("g", bits(doc, label, cx, cy - 7, 2, ink, "middle"), class_=f"{name}p"))
