"""The destination sign: amber LEDs, always on the move, always up to date."""

from __future__ import annotations

from ..parts import TALL, WIDE, begin, bits, rim, span
from ..svg import Doc, n, plate, polygon, tag
from ..theme import GLOWS, NIGHT

LED = 3  # units from one lamp to the next
SPEED = 34  # columns per second


def render(data: dict, layout: str) -> str:
    width, height = (WIDE if layout == "wide" else TALL), 51
    text = "  ★  ".join(data["ticker"]) + "  ★  "
    doc = Doc(width, height, "Destination sign", " ".join(data["ticker"]))
    begin(doc)
    outline = polygon(plate(1.5, 1.5, width - 3, height - 3, 12))
    columns = round(span(text, 1)) + 1
    doc.define(
        tag("clipPath", tag("polygon", points=polygon(plate(4, 4, width - 8, height - 8, 10))), id="in"),
        tag("pattern", tag("path", d="M0 0h3v.9H.9V3H0z", fill="#0B0604"), id="gd", width=LED, height=LED,
            patternUnits="userSpaceOnUse"),
        tag("linearGradient", tag("stop", offset="0", stop_color="#0B0604") + tag("stop", offset=".06", stop_color="#0B0604",
                                                                                 stop_opacity="0")
            + tag("stop", offset=".94", stop_color="#0B0604", stop_opacity="0") + tag("stop", offset="1", stop_color="#0B0604"),
            id="fd"),
    )
    line = bits(doc, text, 0, 15, LED, "#FFB02E")
    doc.define(tag("g", line, id="ln"))
    copies = "".join(f'<use href="#ln" x="{i * columns * LED}"/>' for i in range(2 if columns * LED > width else 4))
    doc.add(tag("polygon", points=outline, fill="#0B0604"),
            tag("g", tag("rect", width=width, height=height, fill="#2A1608") + tag("g", copies, class_="run")
                + tag("rect", width=width, height=height, fill="url(#gd)") + tag("rect", width=width, height=height, fill="url(#fd)"),
                clip_path="url(#in)"),
            tag("polygon", points=outline, fill="none", stroke="#5A3A1E", stroke_width="3"))
    doc.style(f"@keyframes run{{to{{transform:translateX({-columns * LED}px)}}}}"
              f".run{{animation:run {n(columns / SPEED)}s steps({columns}) infinite}}")
    return doc.render()
