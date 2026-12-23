"""CONTINUE? The guagua drives off, the clock runs down, and the last slot takes one coin."""

from __future__ import annotations

from .. import items, solid
from ..parts import TALL, TITLE, WIDE, begin, bits, chrome, dither, eclipse, embers, mount, rim, span
from ..svg import Doc, n, polygon, tag
from ..theme import BAR, BEAT, BONE, EMBER, GLOWS, GOLD, HAZE, LIME, NIGHT, PINK, VIOLET


def _approach(doc: Doc, name: str, cx: float, cy: float, seconds: float) -> None:
    """Keyframes for something that comes down the road: scaling about the vanishing point is perspective."""
    near, far, points = 0.85, 9.0, []
    for at in (0, 15, 30, 45, 58, 70, 80, 87, 92, 96, 98.5, 100):
        depth = far + (near - far) * at / 100
        points.append(f"{at}%{{transform:translate({n(cx)}px,{n(cy)}px) scale({1 / depth:.4f})}}")
    doc.style(f"@keyframes {name}{{{''.join(points)}}}.{name}{{animation:{name} {n(seconds)}s linear infinite}}")


def render(data: dict, layout: str) -> str:
    wide = layout == "wide"
    glow = GLOWS["red"]
    width, height = (WIDE, 292) if wide else (TALL, 330)
    pad = 32 if wide else 24
    doc = Doc(width, height, "Continue?", "The guagua drives away along the coast. The countdown starts again by itself.")
    begin(doc)
    mount(doc, glow)
    cx = width * (.70 if wide else .5)
    sky = height * .60 if wide else height * .66
    doc.define(tag("linearGradient", "".join(tag("stop", offset=at, stop_color=c) for at, c in (
        ("0", "#0D0730"), (".34", "#4A1270"), (".66", "#A3186B"), (".88", "#F02F55"), ("1", "#FF6A3A"))), id="sk", x1="0", y1="0", x2="0", y2="1"))

    doc.define(tag("radialGradient", tag("stop", offset="0", stop_color="#FFC060", stop_opacity=".95")
                   + tag("stop", offset="1", stop_color=EMBER, stop_opacity="0"), id="lg"))
    ground = height - sky
    road = [(cx - 3, sky), (cx + 3, sky), (cx + ground * 1.75, height), (cx - ground * 1.75, height)]
    volcano = [(cx - 250, sky), (cx - 170, sky - 40), (cx - 124, sky - 78), (cx - 108, sky - 78), (cx - 64, sky - 38), (cx + 20, sky)] \
        if wide else [(-20, sky), (40, sky - 40), (70, sky - 66), (84, sky - 66), (118, sky - 34), (170, sky)]
    peak = ((volcano[2][0] + volcano[3][0]) / 2, volcano[2][1])
    count = 7
    dashes = "".join(f'<g class="dash d{i}"><path d="M-6 {n(ground * .66)}h12l5 {n(ground * .34)}h-22z" fill="#FFE9A8"/></g>' for i in range(count))
    posts = "".join(
        f'<g class="dash d{i}"><path d="M{n(side * ground * 1.95)} {n(ground)}v{n(-ground * 1.75)}h{n(-side * ground * .34)}v5h{n(side * ground * .28)}'
        f'v{n(ground * 1.75 - 5)}z" fill="#8A6AB8"/><path d="M{n(side * ground * 1.61)} {n(-ground * .75)}h{n(side * ground * .2)}v9h{n(-side * ground * .2)}z" '
        'fill="#FFD79A"/></g>' for i, side in ((0, -1), (1, 1), (3, -1), (4, 1), (5, -1)))
    grid = "".join(f"M{n(cx + i * 5)} {n(sky)}L{n(cx + i * ground * .62)} {n(height)}" for i in range(-24, 25) if abs(i) > 2)
    _approach(doc, "dash", cx, sky, BAR * 1.5)
    doc.style("".join(f".d{i}{{animation-delay:{n(-BAR * 1.5 * i / count)}s}}" for i in range(count)))

    w, h = (300, 200) if wide else (240, 170)
    lane = 44 if wide else 34  # keep right
    x, y = cx + lane - w / 2, height - h - (6 if wide else 10)
    studio = solid.Studio(w, h, 48 if wide else 40, rim=EMBER, middle=(w / 2, h * .62))
    film, css = solid.film("obj", [studio.frame(items.guagua(i / 24)) for i in range(24)], x, y, w, h, BAR)
    doc.style(css, solid.FACET_CSS)
    doc.add(tag("g", "".join([
        tag("rect", width=n(width), height=n(sky), fill="url(#sk)"),
        tag("rect", width=n(width), height=n(sky), fill=dither(doc, "ds", "#FF9AC0", 3), opacity=".16", class_="b"),
        eclipse(doc, cx, sky - (46 if wide else 40), 58 if wide else 50, GLOWS["red"]),
        tag("circle", cx=n(peak[0]), cy=n(peak[1] - 2), r="44", fill="url(#lg)", class_="lv"),
        tag("polygon", points=polygon(volcano), fill="#2A0F3E"),
        tag("path", d=f"M{n(peak[0] - 6)} {n(peak[1])}l-14 30l-20 22l8 0l20 -20l12 -32zM{n(peak[0] + 3)} {n(peak[1])}l10 26l22 30l-9 0l-20 -28l-8 -28z",
            fill="#FF5A1E", class_="lv"),
        embers(doc, peak[0] - 16, peak[1] - 50, 32, 50, ["#FFB24A", "#FF5A1E"], 8, 9),
        tag("rect", y=n(sky), width=n(width), height=n(ground), fill="#160A26"),
        tag("path", d=grid, stroke="#8A2A6A", stroke_width="1.5", opacity=".5"),
        tag("path", d=f"M0 {n(sky)}H{n(width)}", stroke="#FF6A3A", stroke_width="2"),
        tag("polygon", points=polygon(road), fill="#2A1C3A"),
        tag("path", d=f"M{n(road[0][0])} {n(sky)}L{n(road[3][0])} {n(height)}M{n(road[1][0])} {n(sky)}L{n(road[2][0])} {n(height)}",
            stroke="#FFE9A8", stroke_width="2.5"),
        dashes, posts,
        tag("ellipse", cx=n(cx + lane), cy=n(height - (22 if wide else 26)), rx=n(w * .27), ry="9", fill="#000", opacity=".5"),
        film,
    ]), clip_path="url(#in)"))
    doc.style(f"@keyframes lv{{0%{{opacity:1}}100%{{opacity:.55}}}}.lv{{animation:lv {n(BEAT)}s ease-out infinite}}")

    cap = 40 if wide else 32
    left, top = pad, 44 if wide else 36
    markup, used, _ = chrome(doc, "CONTINUE", left, top, cap, "lava", side="#7A0620", limit=(width * .44 if wide else width - 2 * pad - 60))
    doc.add(markup)
    # the question mark is not in FACTORY CUT, so the pixel face lends one
    doc.add(bits(doc, "?", left + used + 14, top - 2, 6 if wide else 5, GOLD, shadow=NIGHT))
    # ten figures on a strip, one per beat
    big = 72 if wide else 0
    if wide:
        cells = []
        for i in range(10):
            digit, _, _ = chrome(doc, str(9 - i), 60 + i * 130, 0, big, "bone", "middle", side="#3A1A6A", glint=0)
            cells.append(digit)
        doc.define(tag("clipPath", tag("rect", x=n(left - 6), y=n(top + 62), width="130", height=n(big + 34)), id="cd"))
        doc.add(tag("g", tag("g", tag("g", "".join(cells), transform=f"translate({n(left - 6)} {n(top + 76)})"), class_="cn"), clip_path="url(#cd)"))
        doc.style(f"@keyframes cn{{to{{transform:translateX(-1300px)}}}}.cn{{animation:cn {n(BEAT * 10)}s steps(10) infinite}}")
        doc.add(bits(doc, "INSERT COIN", left + 140, top + 94, 3, BONE, class_="ic", shadow=NIGHT),
                bits(doc, "ALL REPOSITORIES ▶", left + 140, top + 128, 2, LIME))
    else:
        doc.add(bits(doc, "INSERT COIN", width - pad, top + 52, 2, BONE, "end", class_="ic", shadow=NIGHT),
                bits(doc, "ALL REPOS ▶", pad, top + 52, 2, LIME, shadow=NIGHT))
    doc.add(bits(doc, "DIAVLO FACTORY · HECHO EN CANARIAS" if wide else "DIAVLO FACTORY", pad, height - 32, 2, HAZE, shadow=NIGHT))
    doc.style(f"@keyframes ic{{0%,60%{{opacity:1}}61%,100%{{opacity:0}}}}.ic{{animation:ic {n(2 * BEAT)}s linear infinite}}")
    rim(doc)
    return doc.render()
