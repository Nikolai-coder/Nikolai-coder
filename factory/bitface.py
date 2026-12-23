"""FACTORY BIT: the pixel typeface of the HUD.

A 5 by 7 bitmap alphabet, stored as one number per row (the high bit is the
left column). Like FACTORY CUT it is geometry, not a font file, so the small
lettering looks the same on every device and no request ever leaves the page.
Glyphs are proportional: empty columns are trimmed, so I and 1 stay narrow.
"""

from __future__ import annotations

ROWS = 7

_RAW = """
A 0E 11 11 1F 11 11 11|B 1E 11 11 1E 11 11 1E|C 0E 11 10 10 10 11 0E|D 1E 11 11 11 11 11 1E
E 1F 10 10 1E 10 10 1F|F 1F 10 10 1E 10 10 10|G 0E 11 10 17 11 11 0E|H 11 11 11 1F 11 11 11
I 0E 04 04 04 04 04 0E|J 07 02 02 02 02 12 0C|K 11 12 14 18 14 12 11|L 10 10 10 10 10 10 1F
M 11 1B 15 15 11 11 11|N 11 11 19 15 13 11 11|O 0E 11 11 11 11 11 0E|P 1E 11 11 1E 10 10 10
Q 0E 11 11 11 15 12 0D|R 1E 11 11 1E 14 12 11|S 0F 10 10 0E 01 01 1E|T 1F 04 04 04 04 04 04
U 11 11 11 11 11 11 0E|V 11 11 11 11 11 0A 04|W 11 11 11 15 15 1B 11|X 11 11 0A 04 0A 11 11
Y 11 11 0A 04 04 04 04|Z 1F 01 02 04 08 10 1F
0 0E 11 11 15 11 11 0E|1 04 0C 04 04 04 04 0E|2 0E 11 01 06 08 10 1F|3 0E 11 01 06 01 11 0E
4 02 06 0A 12 1F 02 02|5 1F 10 1E 01 01 11 0E|6 06 08 10 1E 11 11 0E|7 1F 01 02 04 08 08 08
8 0E 11 11 0E 11 11 0E|9 0E 11 11 0F 01 02 0C
. 00 00 00 00 00 18 18|, 00 00 00 00 18 08 10|! 18 18 18 18 00 18 18|? 0E 11 01 02 04 00 04
' 10 10 20 00 00 00 00|" 14 14 00 00 00 00 00|- 00 00 00 0E 00 00 00|+ 00 04 04 1F 04 04 00
/ 01 01 02 04 08 10 10|: 00 18 18 00 18 18 00|% 18 19 02 04 08 13 03|( 04 08 10 10 10 08 04
) 10 08 04 04 04 08 10|# 0A 0A 1F 0A 1F 0A 0A|> 10 08 04 02 04 08 10|< 02 04 08 10 08 04 02
= 00 00 1F 00 1F 00 00|_ 00 00 00 00 00 00 1F|* 00 0A 04 1F 04 0A 00|& 0C 12 14 08 15 12 0D
@ 0E 11 17 15 17 10 0E|· 00 00 00 18 18 00 00|~ 00 00 08 15 02 00 00|[ 1C 10 10 10 10 10 1C
] 1C 04 04 04 04 04 1C|$ 04 0F 14 0E 05 1E 04
× 00 11 0A 04 0A 11 00|→ 00 04 02 1F 02 04 00|▶ 10 18 1C 1E 1C 18 10|★ 04 04 1F 0E 0E 1B 11
♪ 06 05 04 04 1C 1C 18|♥ 0A 1F 1F 1F 0E 04 00|■ 1F 1F 1F 1F 1F 1F 1F|♦ 04 0E 1F 1F 0E 04 00
"""


def _parse() -> dict[str, list[str]]:
    """Return {character: rows of '#' and '.'}, trimmed to the inked columns."""
    glyphs = {}
    for cell in _RAW.replace("\n", "|").split("|"):
        if not cell.strip():
            continue
        name, *rows = cell.split()
        bits = [int(row, 16) for row in rows]
        width = max(5, max(value.bit_length() for value in bits))
        grid = [f"{value:0{width}b}" for value in bits]
        inked = [x for x in range(width) if any(row[x] == "1" for row in grid)]
        glyphs[name] = [row[inked[0]:inked[-1] + 1].replace("1", "#").replace("0", ".") for row in grid]
    glyphs[" "] = ["..."] * ROWS
    return glyphs


GLYPHS = _parse()
GAP = 1  # blank columns between letters


def clean(string: str) -> str:
    """Upper-case ``string`` and drop what the face cannot set."""
    return "".join(char for char in string.upper() if char in GLYPHS)


def width(string: str) -> int:
    """Width of ``string`` in pixels of the face."""
    string = clean(string)
    return sum(len(GLYPHS[char][0]) + GAP for char in string) - GAP if string else 0


def cells(string: str) -> list[tuple[int, int]]:
    """Every lit pixel of ``string`` as (column, row)."""
    lit, x = [], 0
    for char in clean(string):
        rows = GLYPHS[char]
        lit += [(x + column, row) for row, bits in enumerate(rows) for column, bit in enumerate(bits) if bit == "#"]
        x += len(rows[0]) + GAP
    return lit


def outline(char: str) -> str:
    """Path data for one glyph, one unit per pixel, as horizontal runs."""
    data = []
    for y, bits in enumerate(GLYPHS[char]):
        x = 0
        while x < len(bits):
            if bits[x] == "#":
                start = x
                while x < len(bits) and bits[x] == "#":
                    x += 1
                data.append(f"M{start} {y}h{x - start}v1h{start - x}z")
            else:
                x += 1
    return "".join(data)
