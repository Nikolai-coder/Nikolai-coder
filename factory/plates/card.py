"""One card per public project: a game case with the object it holds spinning on its cover."""

from __future__ import annotations

from .. import items, solid
from ..parts import (PLAIN, TALL, TITLE, WIDE, begin, bits, burst, chrome, dither, eclipse, embers, meter, mount, rim, span, stat,
                     tab, wrap)
from ..svg import Doc, n, plate, polygon, tag
from ..theme import BAR, BEAT, BONE, DUST, EDGE, GLOWS, GOLD, HAZE, LIME, NIGHT, mix

POSES = 24  # poses per bar: ten a second, the frame rate of a good 1997


def _stage(doc: Doc, card: dict, box: tuple[float, float, float, float], slant: float, zoom: float) -> None:
    """The lit half of the card: sky, eclipse, floor, object."""
    x, y, w, h = box
    glow = GLOWS[card["glow"]]
    cx, cy = x + w * (.53 if slant else .5), y + h * .48
    shape = [(x + slant, y), (x + w, y), (x + w, y + h), (x, y + h)]
    doc.define(
        tag("clipPath", tag("polygon", points=polygon(shape), clip_path="url(#in)"), id="st"),
        tag("linearGradient", tag("stop", offset="0", stop_color="#140A2E") + tag("stop", offset=".45", stop_color=mix(glow.main, "#1A0830", .62))
            + tag("stop", offset=".74", stop_color=mix(glow.second, "#3A0A38", .42)) + tag("stop", offset=".745", stop_color="#12081F")
            + tag("stop", offset="1", stop_color="#07040D"), id="sky", x1="0", y1="0", x2="0", y2="1"),
    )
    floor = y + h * .745
    lines = []
    for i in range(-9, 10):  # a grid that runs to the horizon
        lines.append(f"M{n(cx + i * 12)} {n(floor)}L{n(cx + i * 74)} {n(y + h)}")
    rows = "".join(tag("path", d=f"M{n(x)} {n(floor)}h{n(w)}", class_=f"gr g{i}") for i in range(4))
    depth = y + h - floor
    doc.style("@keyframes gr{0%{transform:translateY(0);opacity:0}30%{opacity:.7}"
              f"100%{{transform:translateY({n(depth)}px);opacity:.9}}}}.gr{{animation:gr {n(BAR)}s cubic-bezier(.6,0,1,.7) infinite}}"
              + "".join(f".g{i}{{animation-delay:{n(-BEAT * i)}s}}" for i in range(4)))
    studio = solid.Studio(w, h, zoom, rim=glow.second, middle=(cx - x, cy - y))
    pose = items.OBJECTS.get(card["art"], items.crate)
    film, css = solid.film("obj", [studio.frame(pose(i / POSES)) for i in range(POSES)], x, y, w, h, BAR)
    doc.style(css, solid.FACET_CSS, "@keyframes hop{0%,100%{transform:translateY(0)}50%{transform:translateY(-7px)}}"
              f".hop{{animation:hop {n(BAR)}s ease-in-out infinite}}@keyframes sh{{0%,100%{{transform:scale(1)}}50%{{transform:scale(.86)}}}}"
              f".sh{{animation:sh {n(BAR)}s ease-in-out infinite;transform-origin:{n(cx)}px {n(y + h * .9)}px}}")
    doc.add(tag("g", "".join([
        tag("rect", x=n(x), y=n(y), width=n(w), height=n(h), fill="url(#sky)"),
        tag("rect", x=n(x), y=n(y), width=n(w), height=n(floor - y), fill=dither(doc, "ds", mix(glow.main, "#ffffff", .1), 3),
            opacity=".20", class_="b"),
        eclipse(doc, cx, cy, min(w, h) * .33, glow),
        tag("rect", x=n(x), y=n(floor), width=n(w), height=n(depth), fill="#0A0514", opacity=".72"),
        tag("g", tag("path", d="".join(lines)) + rows, stroke=glow.main, stroke_width="1.5", fill="none", opacity=".55"),
        embers(doc, x + slant, y, w - slant, h, [glow.main, glow.second, BONE], 12, card["index"] + 3),
        tag("ellipse", cx=n(cx), cy=n(y + h * .9), rx=n(h * .30), ry=n(h * .045), fill="#000", opacity=".55", class_="sh"),
        tag("g", film, class_="hop"),
    ]), clip_path="url(#st)"))
    if slant:
        doc.add(tag("path", d=f"M{n(x + slant)} {n(y)}L{n(x)} {n(y + h)}", stroke=glow.main, stroke_width="3"),
                tag("path", d=f"M{n(x + slant - 9)} {n(y)}L{n(x - 9)} {n(y + h)}", stroke=glow.second, stroke_width="2", opacity=".7"))


def render(card: dict, layout: str) -> str:
    wide = layout == "wide"
    glow = GLOWS[card["glow"]]
    width, height = (WIDE, 300) if wide else (TALL, 496)
    pad = 32 if wide else 24
    doc = Doc(width, height, card["name"], card["alt"])
    begin(doc)
    mount(doc, glow)
    if wide:
        _stage(doc, card, (470, 3, 373, height - 6), 84, 57)
        column = 448
        top = 22
    else:
        _stage(doc, card, (3, 3, width - 6, 200), 0, 41)
        doc.add(tag("path", d=f"M3 203H{width - 3}", stroke=glow.main, stroke_width="3"))
        column = width - 2 * pad
        top = 219

    number, used = tab(doc, pad, top, f"{card['index']:02d}", glow.main)
    doc.add(number, bits(doc, card["field"], pad + used + 8, top + 6, 2, HAZE))
    lamp = {"SHIPPING": LIME, "IN ASSEMBLY": GOLD}.get(card["status"], HAZE)
    if wide:
        edge = pad + column
        doc.add(bits(doc, card["status"], edge, top + 6, 2, lamp, "end"),
                tag("rect", x=n(edge - span(card["status"], 2) - 16), y=n(top + 8), width="10", height="10", fill=lamp, class_="lamp"))
        doc.style(f"@keyframes lamp{{0%,49%{{opacity:1}}50%,100%{{opacity:.2}}}}.lamp{{animation:lamp {n(2 * BEAT)}s linear infinite}}")

    small, big = card["title"]
    y = top + (40 if wide else 40)
    if small:
        doc.add(PLAIN.draw(doc, small, pad + 2, y, 15 if wide else 14, stroke=BONE))
        y += 28 if wide else 27
    markup, _, cap = chrome(doc, big, pad, y + 6, 56 if wide else 46, card.get("metal", "bone"), limit=column - 16,
                            side=mix(glow.main, "#1A0830", .55), delay=-.6 * card["index"])
    doc.add(markup)
    y += cap + 27  # a long name is set smaller, which leaves room for a second line of claim
    rows = wrap(card["claim"].upper(), column - 8, 2)
    fits = 2 if y + 34 <= height - (105 if wide else 98) else 1
    if len(rows) > fits:
        rows = rows[:fits]
        rows[-1] = wrap(rows[-1], column - 48, 2)[0].rstrip(",.;:") + "..."
    for i, row in enumerate(rows):
        doc.add(bits(doc, row, pad, y + i * 20, 2, BONE))

    cursor, y = pad, height - (95 if wide else 92)
    edge = 462 if wide else width - pad  # past this a figure would run into the picture or the frame
    for label, value in card["stats"]:
        if cursor + max(span(value, 3), span(label, 2)) > edge:
            continue
        markup, used = stat(doc, cursor, y, label, value, glow.main if label == "VERSION" else BONE)
        doc.add(markup)
        cursor += used + 26

    foot = height - 28
    share, note = card["progress"]
    if wide:
        doc.add(meter(doc, pad, foot, 230, 9, share, (glow.second, glow.main), 23),
                bits(doc, note, pad + 242, foot - 2, 2, DUST))
        doc.add(bits(doc, "OPEN", width - 48, height - 36, 2, BONE, "end", shadow=NIGHT),
                bits(doc, "▶", width - 40, height - 36, 2, glow.main, class_="lamp", shadow=NIGHT))
    else:
        doc.add(meter(doc, pad, foot - 1, column - span(note, 2) - 12, 10, share, (glow.second, glow.main), 18),
                bits(doc, note, pad + column, foot - 3, 2, DUST, "end"))
    if card.get("fresh"):
        doc.add(burst(doc, width - 62 if wide else width - 52, 58 if wide else 50, 40 if wide else 36, "NEW!"))
    rim(doc)
    return doc.render()
