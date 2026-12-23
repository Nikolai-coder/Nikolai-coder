"""Character select, for characters that cannot be selected yet."""

from __future__ import annotations

from .. import icons, items, solid
from ..parts import TALL, WIDE, begin, bits, chrome, mount, rim, span, wrap
from ..svg import Doc, n, plate, polygon, tag
from ..theme import BAR, BEAT, BONE, CYAN, DUST, EDGE, EMBER, GLOWS, GOLD, HAZE, LIME, NIGHT, PINK, RED, VIOLET, mix

LIGHTS = {"egg": GOLD, "planet": EMBER, "mask": RED, "screen": VIOLET, "joystick": CYAN, "alien": LIME, "crate": PINK}
POSES = 16


def render(data: dict, layout: str) -> str:
    wide = layout == "wide"
    glow = GLOWS["pink"]
    sealed = data["sealed"]
    columns = max(1, min(6, len(sealed))) if wide else 2
    pad = 32 if wide else 20
    gap = 10
    width = WIDE if wide else TALL
    cell = (width - 2 * pad - gap * (columns - 1)) / columns
    tall = 172 if wide else 176
    rows = -(-len(sealed) // columns)
    head = 92 if wide else 104
    height = head + rows * (tall + gap) - gap + 28
    doc = Doc(width, height, "Character select", "Declared, not public yet: " + ", ".join(entry["name"] for entry in sealed) + ".")
    begin(doc)
    mount(doc, glow)
    markup, _, _ = chrome(doc, "LOCKED CHARACTERS" if wide else "LOCKED", pad, 34, 30 if wide else 26, "bone", side="#7A1450",
                          depth=5, limit=width - 2 * pad - (206 if wide else 0))
    doc.add(markup)
    note = "NOT PUBLIC YET"
    doc.add(bits(doc, note, width - pad, 42, 2, HAZE, "end") if wide else bits(doc, note, pad, 76, 2, HAZE))

    places = []
    for i, entry in enumerate(sealed):
        x = pad + (i % columns) * (cell + gap)
        y = head + (i // columns) * (tall + gap)
        places.append((x, y))
        light = LIGHTS.get(entry["art"], PINK)
        grad = f"bk{i}"
        doc.define(tag("radialGradient", tag("stop", offset="0", stop_color=light, stop_opacity=".95")
                       + tag("stop", offset=".55", stop_color=light, stop_opacity=".28")
                       + tag("stop", offset="1", stop_color=light, stop_opacity="0"), id=grad))
        area = tall - 52
        studio = solid.Studio(cell, area, 33 if wide else 35, rim=light, middle=(cell / 2, area / 2 + 2))
        pose = items.OBJECTS[entry["art"]]
        film, css = solid.film(f"o{i}", [studio.frame(pose(q / POSES)) for q in range(POSES)], x, y + 2, cell, area, BAR)
        doc.style(css, solid.FACET_CSS)
        frame = polygon(plate(x, y, cell, tall, 10))
        doc.define(tag("clipPath", tag("polygon", points=frame), id=f"cl{i}"))
        doc.add(tag("polygon", points=frame, fill="#0C0716"),
                tag("g", tag("circle", cx=n(x + cell / 2), cy=n(y + area / 2 + 2), r=n(area * .62), fill=f"url(#{grad})",
                             class_=f"bk k{i % 4}") + film, clip_path=f"url(#cl{i})"),
                tag("rect", x=n(x), y=n(y + area + 2), width=n(cell), height=n(tall - area - 2), fill="#05030A",
                    clip_path=f"url(#cl{i})"),
                tag("polygon", points=frame, fill="none", stroke=EDGE, stroke_width="2"),
                icons.draw("lock", x + cell - 30, y + 8, 1.75, HAZE))
        names = wrap(entry["name"], cell - 8, 2)[:2]
        top = y + area + (18 if len(names) == 1 else 9)
        for q, row in enumerate(names):
            doc.add(bits(doc, row, x + cell / 2, top + q * 18, 2, BONE, "middle"))
        doc.style(f"@keyframes bk{{0%{{opacity:1}}100%{{opacity:.55}}}}.bk{{animation:bk {n(2 * BEAT)}s ease-out infinite}}",
                  f".k{i % 4}{{animation-delay:{n(-BEAT / 2 * (i % 4))}s}}")
    # player one's cursor cannot make up its mind
    if places:
        stops = []
        order = [0, 1, 2, 4, 3, 5, 4, 1][:max(1, len(places) + 2)]
        order = [q for q in order if q < len(places)]
        for q, spot in enumerate(order):
            a, b = 100 * q / len(order), 100 * (q + 1) / len(order) - .01
            dx, dy = places[spot][0] - places[0][0], places[spot][1] - places[0][1]
            stops.append(f"{n(a)}%,{b:.2f}%{{transform:translate({n(dx)}px,{n(dy)}px)}}")
        doc.style(f"@keyframes cu{{{''.join(stops)}}}.cu{{animation:cu {n(BEAT * 2 * len(order))}s linear infinite}}"
                  f"@keyframes fl{{0%,60%{{opacity:1}}61%,100%{{opacity:.35}}}}.fl{{animation:fl {n(BEAT)}s linear infinite}}")
        x, y = places[0]
        doc.add(tag("g", tag("g", tag("polygon", points=polygon(plate(x, y, cell, tall, 10)), fill="none", stroke=GOLD, stroke_width="4")
                             + tag("path", d=f"M{n(x + 6)} {n(y - 9)}h34v20h-34z", fill=GOLD) + bits(doc, "1P", x + 13, y - 6, 2, NIGHT),
                             class_="fl"), class_="cu"))
    rim(doc)
    return doc.render()
