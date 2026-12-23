"""High scores: four counters that spin up like a fruit machine, and every release as a bar of an equalizer."""

from __future__ import annotations

from .. import bitface
from ..parts import TALL, WIDE, begin, bits, chrome, mount, rim, span
from ..svg import Doc, n, plate, polygon, tag
from ..theme import BAR, BEAT, BONE, CYAN, DUST, EDGE, EMBER, GLOWS, GOLD, HAZE, LIME, NIGHT, PINK, RED, VIOLET

RAMP = [LIME, LIME, LIME, "#FFE23D", GOLD, EMBER, RED, PINK]


def _reel(doc: Doc, x: float, y: float, digits: str, scale: float, colour: str, start: int) -> str:
    """Digits on drums. The final figure sits at rest, so it is also what a still image shows."""
    out = []
    cell, tall = 6 * scale + 4, 7 * scale + 16
    for i, digit in enumerate(digits):
        left = x + i * (cell + 4)
        clip = doc.uid("rl")
        doc.define(tag("clipPath", tag("rect", x=n(left), y=n(y), width=n(cell), height=n(tall)), id=clip))
        order = [digit] + [str((int(digit) + 3 * q + 7 * (i + 1)) % 10) for q in range(1, 9)]
        drum = "".join(bits(doc, d, left + cell / 2 - span(d, scale) / 2, y + 8 + q * tall, scale, colour) for q, d in enumerate(order))
        name = f"r{start + i}"
        stop = 7 + 3 * i  # each drum stops a little after the one before
        doc.style(f"@keyframes {name}{{0%{{transform:translateY({n(-8 * tall)}px)}}{stop}%{{transform:translateY(3px)}}"
                  f"{stop + 2}%,100%{{transform:none}}}}.{name}{{animation:{name} {n(4 * BAR)}s cubic-bezier(.1,.6,.3,1) infinite}}")
        out.append(tag("polygon", points=polygon(plate(left, y, cell, tall, 5)), fill="#05030A", stroke=EDGE, stroke_width="2")
                   + tag("g", tag("g", drum, class_=name), clip_path=f"url(#{clip})")
                   + tag("path", d=f"M{n(left + 3)} {n(y + tall / 2)}h{n(cell - 6)}", stroke=NIGHT, stroke_width="2", opacity=".55"))
    return "".join(out)


def _equalizer(doc: Doc, data: dict, x: float, y: float, w: float, h: float, wide: bool) -> None:
    releases = data["shipped"][-(40 if wide else 28):]
    if not releases:
        doc.add(bits(doc, "NO RELEASE ON RECORD YET", x, y + h / 2, 2, DUST))
        return
    peak = max(item["downloads"] for item in releases) or 1
    pitch = w / len(releases)
    bar = min(22, pitch - (4 if wide else 3))
    unit, cells = 6, int(h // 6)
    floor = y + h
    back, lit, caps = [], {c: [] for c in RAMP}, []
    for i, release in enumerate(releases):
        left = round(x + i * pitch + (pitch - bar) / 2)
        level = max(1, round(cells * release["downloads"] / peak))
        back.append("".join(f"M{left} {n(floor - (q + 1) * unit)}h{n(bar)}v4h{n(-bar)}z" for q in range(cells)))
        for q in range(level):
            lit[RAMP[min(len(RAMP) - 1, q * len(RAMP) // cells)]].append((i, f"M{left} {n(floor - (q + 1) * unit)}h{n(bar)}v4h{n(-bar)}z"))
        caps.append(f"M{left} {n(floor - level * unit - 5)}h{n(bar)}v3h{n(-bar)}z")
    doc.add(tag("path", d="".join(back), fill=EDGE, opacity=".38"))
    # four groups of bars bounce against each other; the white caps never move and mark the real figure
    for group in range(4):
        body = "".join(tag("path", d="".join(d for i, d in items if i % 4 == group), fill=colour)
                       for colour, items in lit.items() if any(i % 4 == group for i, _ in items))
        doc.add(tag("g", body, class_=f"eq q{group}"))
    doc.add(tag("path", d="".join(caps), fill="#fff"))
    doc.style(f"@keyframes eq{{0%{{transform:scaleY(1)}}100%{{transform:scaleY(.46)}}}}"
              f".eq{{animation:eq {n(BEAT)}s cubic-bezier(.3,.1,.4,1) infinite;transform-origin:0 {n(floor)}px}}"
              + "".join(f".q{g}{{animation-delay:{n(-BEAT * d)}s}}" for g, d in enumerate((0, .5, .25, .75))))
    count = len(releases)
    doc.define(tag("linearGradient", tag("stop", offset="0", stop_color="#fff", stop_opacity="0")
                   + tag("stop", offset="1", stop_color="#fff", stop_opacity=".55"), id="hd"))
    doc.add(tag("rect", x=n(x), y=n(y - 6), width=n(pitch), height=n(h + 6), fill="url(#hd)", class_="hd"))
    doc.style(f"@keyframes hd{{to{{transform:translateX({n(w)}px)}}}}.hd{{animation:hd {n(count * BEAT / 4)}s steps({count}) infinite}}")
    marks = [(0, releases[0]["tag"])] + [(i, r["tag"]) for i, r in enumerate(releases) if r["tag"] == "1.0.0"] + \
        [(count - 1, releases[-1]["tag"])]
    for i, label in marks:
        centre = x + (i + .5) * pitch
        half = span(label, 2) / 2
        doc.add(bits(doc, label, min(max(centre, x + half), x + w - half), floor + 9, 2,
                     LIME if i == count - 1 else HAZE, "middle"))


def render(data: dict, layout: str) -> str:
    wide = layout == "wide"
    glow = GLOWS["cyan"]
    width, height = (WIDE, 392) if wide else (TALL, 584)
    pad = 32 if wide else 24
    totals = data["totals"]
    doc = Doc(width, height, "High scores",
              f"{totals['releases']} releases, {totals['downloads']} downloads, {totals['stars']} stars, {totals['lines']} public "
              f"projects. Read on {data['captured']}.")
    begin(doc)
    mount(doc, glow)
    markup, used, _ = chrome(doc, "HIGH SCORES", pad, 34, 30 if wide else 26, "bone", limit=width - 2 * pad, side="#0E5A78", depth=5)
    doc.add(markup)
    stamp = f"READ {data['captured'].replace('-', '.')}"
    doc.add(bits(doc, stamp, width - pad, 42, 2, HAZE, "end") if wide else bits(doc, stamp, pad, 78, 2, HAZE))

    cells = [("RELEASES", totals["releases"], CYAN), ("DOWNLOADS", totals["downloads"], LIME), ("STARS", totals["stars"], GOLD),
             ("PROJECTS", totals["lines"], PINK)]
    order = 0
    for i, (label, value, colour) in enumerate(cells):
        if wide:
            x, y, scale = pad + i * (width - 2 * pad) / 4, 92, 5
        else:
            x, y, scale = pad + (i % 2) * (width - 2 * pad) / 2 + (i % 2) * 6, 112 + (i // 2) * 92, 5
        text = str(value)
        doc.add(_reel(doc, x, y, text, scale, colour, order), bits(doc, label, x, y + 60, 2, HAZE))
        order += len(text)
    top = 206 if wide else 330
    doc.add(bits(doc, "EVERY BAR IS A REAL RELEASE" if wide else "EVERY BAR IS A RELEASE", pad, top, 2, BONE),
            bits(doc, f"PEAK {max((r['downloads'] for r in data['shipped']), default=0)} DOWNLOADS", width - pad, top, 2, GOLD, "end")
            if wide else "")
    _equalizer(doc, data, pad, top + 28, width - 2 * pad, 120 if wide else 180, wide)
    rim(doc)
    return doc.render()
