"""Trophies: milestones worked out from the public record. The locked ones say how far away they are."""

from __future__ import annotations

from .. import icons, items, solid
from ..parts import TALL, WIDE, begin, bits, chrome, eclipse, embers, mount, rim, span
from ..svg import Doc, n, plate, polygon, tag
from ..theme import BAR, BEAT, BONE, DUST, EDGE, EMBER, GLOWS, GOLD, HAZE, NIGHT, PANEL, mix


def render(data: dict, layout: str) -> str:
    wide = layout == "wide"
    glow = GLOWS["gold"]
    trophies = data["trophies"]
    won = sum(1 for trophy in trophies if trophy["done"])
    columns = 2 if wide else 1
    rows = -(-len(trophies) // columns)
    pad = 32 if wide else 24
    step = 62
    head = 92 if wide else 262
    width, height = WIDE if wide else TALL, head + rows * step + 18
    doc = Doc(width, height, "Trophies", f"{won} of {len(trophies)} unlocked. "
              + " ".join(f"{t['name']}: {t['detail']}{'' if t['done'] else ' (locked)'}." for t in trophies))
    begin(doc)
    mount(doc, glow)

    # the cup, on its own little stage
    w, h = (216, height - 6) if wide else (width - 6, 176)
    x, y = (width - w - 3, 3) if wide else (3, 84)
    cx, cy, r = x + w / 2, y + h * (.47 if wide else .52), 78 if wide else 64
    studio = solid.Studio(w, h, 62 if wide else 52, rim="#FF7A2F", middle=(cx - x, cy - y + 4))
    film, css = solid.film("obj", [studio.frame(items.cup(i / 24)) for i in range(24)], x, y, w, h, BAR)
    doc.style(css, solid.FACET_CSS)
    doc.add(tag("g", eclipse(doc, cx, cy, r, glow) + embers(doc, x, y, w, h, [GOLD, EMBER, BONE], 14, 5) + film, clip_path="url(#in)"))

    markup, _, _ = chrome(doc, "TROPHIES", pad, 34, 30 if wide else 26, "lava", side="#8A4A06", depth=5,
                          limit=None if wide else width - 2 * pad - 74)
    doc.add(markup)
    count = f"{won}/{len(trophies)}"
    doc.add(bits(doc, count, width - 250 if wide else width - pad, 36, 3, GOLD, "end", shadow=NIGHT))

    span_x = (width - pad - 236) / 2 if wide else width - 2 * pad
    for i, trophy in enumerate(trophies):
        left = pad + (i % columns) * span_x
        line = head + (i // columns) * step
        done = trophy["done"]
        colour = trophy["colour"] if done else "#5A4A78"
        doc.add(tag("polygon", points=polygon(plate(left, line, 50, 50, 8)), fill=mix(trophy["colour"], NIGHT, .78) if done else "#0C0716",
                    stroke=colour, stroke_width="2"),
                icons.draw(trophy["icon"] if done else "lock", left + 7, line + 7, 3, colour))
        doc.add(bits(doc, trophy["name"], left + 62, line + 7, 2, BONE if done else HAZE))
        if done:
            doc.add(bits(doc, trophy["detail"], left + 62, line + 29, 2, trophy["colour"]),
                    tag("rect", x=n(left + 1), y=n(line + 1), width="14", height="48", fill="#fff", opacity="0", class_=f"sh s{i}"))
            doc.style("@keyframes sh{0%{transform:translateX(0) skewX(-18deg);opacity:0}4%{opacity:.75}14%{transform:translateX(36px) "
                      f"skewX(-18deg);opacity:0}}100%{{opacity:0}}}}.sh{{animation:sh {n(2 * BAR)}s linear infinite;transform-box:fill-box}}",
                      f".s{i}{{animation-delay:{n(BEAT / 2 * i)}s}}")
        else:
            bar = min(150, span_x - 80)
            fill = round(bar * trophy["share"])
            doc.add(tag("rect", x=n(left + 62), y=n(line + 30), width=n(bar), height="12", fill="#0C0716", stroke=EDGE, stroke_width="2"),
                    tag("rect", x=n(left + 64), y=n(line + 32), width=n(max(0, fill - 4)), height="8", fill=trophy["colour"], class_="pl"),
                    bits(doc, trophy["detail"], left + 62 + bar + 8, line + 29, 2, trophy["colour"]))
            doc.style(f"@keyframes pl{{0%,100%{{opacity:1}}50%{{opacity:.45}}}}.pl{{animation:pl {n(2 * BEAT)}s linear infinite}}")
    rim(doc)
    return doc.render()
