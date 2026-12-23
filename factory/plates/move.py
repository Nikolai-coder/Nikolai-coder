"""The moves of the boss fight, as buttons. Each one is the summary of a <details>, so pressing it works."""

from __future__ import annotations

from ..parts import begin, bits, span, wrap
from ..svg import Doc, n, plate, polygon, tag
from ..theme import BEAT, BONE, CYAN, EDGE, GOLD, LIME, NIGHT, PINK, RED, mix

MOVES = {  # name: key, what it says, its type, colour
    "rm": ("A", "RM -RF NODE_MODULES", "BRUTE FORCE", PINK),
    "quack": ("B", "EXPLAIN IT TO THE DUCK", "DEBUGGING", CYAN),
    "reboot": ("A", "RESTART AND HOPE", "SUPERSTITION", PINK),
    "ko": ("B", "WRITE THE FAILING TEST", "ENGINEERING", LIME),
}


def render(name: str, layout: str) -> str:
    key, label, kind, colour = MOVES[name]
    wide = layout == "wide"
    width, height = (778, 62) if wide else (338, 76)
    doc = Doc(width, height, f"Attack {key}: {label.lower()}", f"Type: {kind.lower()}")
    begin(doc)
    shape = plate(1.5, 1.5, width - 3, height - 7, 12)
    doc.define(tag("linearGradient", tag("stop", offset="0", stop_color=mix(colour, NIGHT, .62))
                   + tag("stop", offset=".55", stop_color=mix(colour, NIGHT, .86)) + tag("stop", offset="1", stop_color="#0C0716"), id="bg"),
               tag("clipPath", tag("polygon", points=polygon(shape)), id="in"))
    middle = (height - 5) / 2
    doc.add(tag("polygon", points=polygon([(x, y + 5) for x, y in shape]), fill=mix(colour, NIGHT, .55)),
            tag("polygon", points=polygon(shape), fill="url(#bg)"),
            tag("g", tag("rect", x="-90", y="0", width="60", height=n(height), fill=colour, opacity=".28", transform="skewX(-24)", class_="sw"),
                clip_path="url(#in)"),
            tag("polygon", points=polygon(shape), fill="none", stroke=colour, stroke_width="3"),
            tag("polygon", points=polygon(plate(14, middle - 17, 34, 34, 7)), fill=colour, class_="ky"),
            bits(doc, key, 31.5, middle - 10, 3, NIGHT, "middle", class_="ky"))
    scale = 3 if wide else 2
    rows = [label] if wide else wrap(label, width - 78, 2)
    top = middle - (len(rows) * 7 * scale + (len(rows) - 1) * 4) / 2 - (0 if wide else 9)
    for i, row in enumerate(rows):
        doc.add(bits(doc, row, 64, top + i * (7 * scale + 4), scale, BONE, shadow=NIGHT))
    if wide:
        doc.add(bits(doc, kind, width - 26, middle - 7, 2, colour, "end"))
    else:
        doc.add(bits(doc, kind, 64, top + len(rows) * 18 + 4, 2, colour))
    doc.style(f"@keyframes sw{{to{{transform:skewX(-24deg) translateX({width + 240}px)}}}}.sw{{animation:sw {n(4 * BEAT)}s linear infinite}}"
              f"@keyframes ky{{0%{{opacity:1}}55%,100%{{opacity:.55}}}}.ky{{animation:ky {n(BEAT)}s linear infinite}}")
    return doc.render()
