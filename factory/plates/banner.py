"""A section title, chrome on a racing stripe."""

from __future__ import annotations

from ..parts import TALL, WIDE, begin, bits, chrome, mount, rim
from ..svg import Doc, n, tag
from ..theme import BEAT, GLOWS, HAZE, mix


def render(title: str, notes: tuple[str, str], glow_name: str, layout: str, metal: str = "bone") -> str:
    """``notes`` holds the line under the title for desktops and a shorter one for phones."""
    wide = layout == "wide"
    note = notes[0 if wide else 1]
    glow = GLOWS[glow_name]
    width, height = (WIDE, 104) if wide else (TALL, 92)
    doc = Doc(width, height, title, note)
    begin(doc)
    mount(doc, glow, 16)
    stripes = "".join(f"M{x} 0h26l-{height * .6:g} {height}h-26z" for x in range(-40, width + 160, 52))
    doc.define(
        tag("linearGradient", tag("stop", offset="0", stop_color=glow.main, stop_opacity=".62")
            + tag("stop", offset=".28", stop_color=glow.main, stop_opacity=".10")
            + tag("stop", offset=".72", stop_color=glow.second, stop_opacity=".10")
            + tag("stop", offset="1", stop_color=glow.second, stop_opacity=".62"), id="sp",
            gradientUnits="userSpaceOnUse", x1="0", x2=n(width), y1="0", y2="0"),
        tag("mask", tag("g", tag("path", d=stripes, fill="#fff"), class_="mv"), id="ms", maskUnits="userSpaceOnUse", x="0", y="0",
            width=n(width), height=n(height)),
    )
    doc.add(tag("g", tag("rect", width=n(width), height=n(height), fill="url(#sp)", mask="url(#ms)"), clip_path="url(#in)"))
    doc.style(f"@keyframes mv{{to{{transform:translateX(52px)}}}}.mv{{animation:mv {n(BEAT)}s linear infinite}}")
    markup, _, _ = chrome(doc, title, width / 2, 27 if wide else 26, 30 if wide else 24, metal, "middle", depth=5,
                          limit=width - (190 if wide else 56), side=mix(glow.main, "#1A0830", .5))
    doc.add(markup, bits(doc, note, width / 2, height - 28 if wide else height - 27, 2, HAZE, "middle"))
    rim(doc, 16)
    return doc.render()
