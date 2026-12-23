"""The loadout: every tool, what it is for, and how many of the public projects carry it."""

from __future__ import annotations

from .. import icons
from ..parts import TALL, WIDE, begin, bits, chrome, mount, rim, span
from ..svg import Doc, n, plate, polygon, tag
from ..theme import BAR, BEAT, BONE, CYAN, DUST, EDGE, EMBER, GLOWS, GOLD, HAZE, LIME, NIGHT, PINK, RED, VIOLET, mix

COLOURS = [EMBER, CYAN, PINK, LIME, VIOLET, GOLD]


def render(data: dict, layout: str) -> str:
    wide = layout == "wide"
    glow = GLOWS["lime"]
    parts = data["components"]
    bench = data["bench"]
    columns = 3 if wide else 1
    pad = 32 if wide else 24
    rows = -(-len(parts) // columns)
    step = 54 if wide else 50
    width = WIDE if wide else TALL
    head = 90 if wide else 104
    bench_rows = 1 if wide else -(-len(bench) // 2)
    height = head + rows * step + 38 + bench_rows * 44 + 14
    doc = Doc(width, height, "Loadout", "Tools and the public projects that use them: "
              + "; ".join(f"{part['name']} in {part['count']}" for part in parts) + ". On the bench: "
              + ", ".join(tool["name"] for tool in bench) + ".")
    begin(doc)
    mount(doc, glow)
    markup, _, _ = chrome(doc, "LOADOUT", pad, 34, 30 if wide else 26, "bone", side="#4A6A10", depth=5)
    doc.add(markup)
    note = "PIPS = PROJECTS THAT USE IT"
    doc.add(bits(doc, note, width - pad, 42, 2, HAZE, "end") if wide else bits(doc, note, pad, 76, 2, HAZE))

    cell = (width - 2 * pad) / columns
    total = len(data["cards"])
    for i, part in enumerate(parts):
        x = pad + (i % columns) * cell
        y = head + (i // columns) * step
        colour = COLOURS[i % len(COLOURS)]
        doc.add(tag("polygon", points=polygon(plate(x, y, 44, 44, 7)), fill=mix(colour, NIGHT, .80), stroke=colour, stroke_width="2"),
                tag("g", icons.draw(part["icon"], x + 4, y + 4, 3, colour), class_=f"ic i{i}"),
                bits(doc, part["name"], x + 56, y + 6, 2, BONE))
        pips = "".join(tag("rect", x=n(x + 56 + q * 14), y=n(y + 28), width="10", height="10",
                           fill=colour if q < part["count"] else EDGE, class_=None) for q in range(total))
        doc.add(pips)
        doc.style(f"@keyframes ic{{0%{{transform:translateY(-6px)}}9%,100%{{transform:none}}}}"
                  f".ic{{animation:ic {n(BAR)}s ease-out infinite}}", f".i{i}{{animation-delay:{n(BAR * i / len(parts))}s}}")
    y = head + rows * step + 6
    doc.add(tag("path", d=f"M{pad} {n(y)}H{n(width - pad)}", stroke=EDGE, stroke_width="2", stroke_dasharray="6 6"))
    y += 18
    doc.add(bits(doc, "ON THE BENCH", pad, y + (9 if wide else 0), 2, DUST))
    x = pad + 166 if wide else pad
    y += 0 if wide else 22
    slot = (width - pad - x) / (len(bench) if wide else 2)
    for i, tool in enumerate(bench):
        left = x + (i % (len(bench) if wide else 2)) * slot
        line = y + (0 if wide else (i // 2) * 44)
        doc.add(icons.draw(tool["icon"], left, line - 1, 2.75, [EMBER, HAZE, RED, LIME][i % 4]),
                bits(doc, tool["name"], left + 42, line + 9, 2, HAZE))
    rim(doc)
    return doc.render()
