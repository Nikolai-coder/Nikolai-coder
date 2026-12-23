"""Weave the generated blocks into README.md.

Only the text between ``<!-- factory:name -->`` and ``<!-- /factory:name -->``
is rewritten. Everything else in the README is the operator's to edit.

What GitHub lets through, and how the page uses it
    <picture>   its sanitizer keeps ``media`` and the first URL of ``srcset``
                on <source>, so a phone gets its own layout and a visitor who
                asked for less motion gets a still. No query ever names a
                colour scheme: GitHub rewrites those (probed 2026-11-10), and
                the plates are opaque, so they need only one version.
    <details>   opens and closes without a script. The boss fight is five
                films inside each other's <details>.
"""

from __future__ import annotations

import html
import re

ASSETS = "assets"
FILMS = f"{ASSETS}/films"
NARROW = "(max-width: 600px)"
STILL = "(prefers-reduced-motion: reduce)"
QUERIES = {NARROW, STILL, f"{STILL} and {NARROW}"}


def _img(source: str, alt: str, width: str, align: str = "") -> str:
    place = f' align="{align}"' if align else ""
    return f'<img src="{source}" width="{width}"{place} alt="{html.escape(alt, quote=True)}">'


def plate(name: str, alt: str, width: str = "100%", align: str = "") -> str:
    """A drawn plate. Reduced motion is handled inside the SVG itself."""
    return (f'<picture><source media="{NARROW}" srcset="{ASSETS}/{name}.tall.svg">'
            + _img(f"{ASSETS}/{name}.wide.svg", alt, width, align) + "</picture>")


def film(name: str, alt: str) -> str:
    """A rendered film, with a still for visitors who prefer one."""
    return (f'<picture><source media="{STILL} and {NARROW}" srcset="{FILMS}/{name}.tall.still.webp">'
            f'<source media="{STILL}" srcset="{FILMS}/{name}.wide.still.webp">'
            f'<source media="{NARROW}" srcset="{FILMS}/{name}.tall.webp">'
            + _img(f"{FILMS}/{name}.wide.webp", alt, "100%") + "</picture>")


def block(*rows: str) -> str:
    """Rows of a raw HTML block. It opens with <p> on its own line so that GitHub's parser leaves it alone."""
    return "\n".join(['<p align="center">', *rows, "</p>"])


def link(href: str, content: str) -> str:
    return f'<a href="{html.escape(href, quote=True)}">{content}</a>'


def _card(card: dict) -> str:
    links = " · ".join(f"[{'**' + label + '**' if i == 0 else label}]({url})" for i, (label, url) in enumerate(card["links"]))
    stack = " ".join(f"`{item}`" for item in card.get("stack", []))
    return (block(link(card["url"], plate(f"card.{card['repo'].lower()}", card["alt"])))
            + f"\n\n**{card['name']}** · {card['summary']}<br>\n{links}<br>\n<sub>{stack}</sub>")


def _move(name: str, label: str, *inside: str) -> str:
    """One choice of the fight. No blank lines: the whole tree has to stay a single HTML block."""
    return "\n".join(["<details>", f"<summary>{plate(f'move.{name}', label, '92%', 'middle')}</summary>", "<br>", *inside, "</details>"])


def _fight() -> str:
    def says(text: str) -> str:
        return f'<p align="center">{text}</p>'

    ko = _move("ko", "Attack B: write the failing test first",
               film("ko", "The duck charges up and fires a beam from its visor. The bug swells, turns white and bursts into cubes. "
                          "K.O. Confetti. Trophy: Bug Slayer."),
               says("<b>K.O.</b> The test fails, the fix makes it pass, and the bug never comes back. Production is yours."))
    reboot = _move("reboot", "Attack A: restart and hope",
                   film("reboot", "The bug blinks out like a switched-off screen, then pops back bigger. Still there."),
                   says("Still there. It works on my machine, though."))
    quack = _move("quack", "Attack B: explain it to the duck",
                  film("quack", "The duck opens its beak and rings of sound hit the bug. Critical quack, minus 50. "
                                "The bug's health drops to half."),
                  says("<b>Critical quack!</b> Halfway through explaining it out loud, you saw it yourself. It is down to half. Finish it:"),
                  reboot, ko)
    rm = _move("rm", "Attack A: rm -rf node_modules",
               film("rm", "The duck throws a box labelled node modules. The bug eats it and grows. No effect: npm install brought it back."),
               says("No effect. <code>npm install</code> brought it straight back, and it looks well fed. Try the other one."))
    return "\n\n".join([
        block(film("idle", "Boss fight. On the left the Diavlo Duck, a white duck with devil horns, headphones and a red LED visor. "
                           "On the right The Bug, a beetle the size of a van. The stage is a server room with a neon sign that says "
                           "production. Choose your attack.")),
        block("<b>This page cannot run a single line of script. You can fight anyway.</b><br>", "Press a move."),
        rm, quack])


def blocks(view: dict) -> dict[str, str]:
    """All generated README blocks, keyed by marker name."""
    totals = view["totals"]
    trophies = view["trophies"]
    won = [t for t in trophies if t["done"]]
    chasing = [t for t in trophies if not t["done"]]
    login = view["login"]
    out = {
        "title": block(link("#play", film(
            "title", "DIAVLO, in chrome letters. A white duck with devil horns, headphones and a red LED visor dances on the roof of a "
                     "speeding guagua, in front of a wall of speakers and a solar eclipse. A volcano erupts on every beat. Press start.")))
        + "\n\n" + block(plate("ticker", "Destination sign: " + ". ".join(view["ticker"]) + ".")),
        "cards": "\n\n".join([block(plate("select", f"Select your game. {totals['lines']} public projects."))]
                             + [_card(card) for card in view["cards"]]),
        "fight": _fight(),
        "score": block(plate("score", f"High scores, read on {view['captured']}: {totals['releases']} releases, {totals['downloads']} "
                                      f"downloads, {totals['stars']} stars, {totals['lines']} public projects. An equalizer shows the "
                                      "downloads of every release."))
        + "\n\n" + block(plate("trophies", f"Trophies, {len(won)} of {len(trophies)} unlocked. "
                               + " ".join(f"{t['name'].capitalize()}: {t['detail'].lower()}." for t in won) + " Still locked: "
                               + ", ".join(f"{t['name'].lower()} at {t['detail']}" for t in chasing) + ".")),
        "loadout": block(plate("loadout", "Loadout. " + " ".join(
            f"{part['name']}: {part['count']} project{'s' if part['count'] != 1 else ''}." for part in view["components"])
            + " On the bench: " + ", ".join(tool["name"] for tool in view["bench"]) + ".")),
        "outro": block(link(f"https://github.com/{login}?tab=repositories", plate(
            "outro", "Continue? The guagua drives away into the sunset with the duck still dancing on the roof. All repositories."))),
    }
    out["locked"] = block(plate("locked", "Locked characters, not public yet: "
                                + ", ".join(entry["name"] for entry in view["sealed"]) + ".")) if view["sealed"] else ""
    return out


def weave(text: str, generated: dict[str, str]) -> str:
    """Replace the content of every marked block; fail loudly on a missing marker."""
    for name, content in generated.items():
        pattern = re.compile(rf"(<!-- factory:{name} -->)\n(?:.*?\n)??(<!-- /factory:{name} -->)", re.S)
        text, count = pattern.subn(lambda match: f"{match.group(1)}\n{content}\n{match.group(2)}", text)
        if count != 1:
            raise ValueError(f"README.md must contain exactly one 'factory:{name}' block, found {count}")
    return text


def references(text: str) -> list[str]:
    """Every repository-relative file the README points at."""
    found = re.findall(r'(?:src|srcset|href)="([^"]+)"', text) + re.findall(r"\]\(([^)\s]+)\)", text)
    return sorted({ref for ref in found if not re.match(r"[a-z]+:|#", ref)})


def audit(page: str) -> list[str]:
    """Check the parts of the markup that GitHub is picky about. An empty list means it is safe."""
    problems = []
    for query in set(re.findall(r'media="([^"]*)"', page)) - QUERIES:
        problems.append(f"README.md: media query {query!r} has not been proved to survive GitHub")
    for body in re.findall(r"<picture>(.*?)</picture>", page, re.S):
        wide = re.search(r'<img src="([^"]*)\.wide\.(svg|webp)"', body)
        if not wide:
            problems.append(f"README.md: a picture has no wide version: {body[:80]}")
            continue
        stem, kind = wide.groups()
        if f'media="{NARROW}" srcset="{stem}.tall.{kind}"' not in body:
            problems.append(f"README.md: {stem} has no phone layout")
        if not re.search(r'alt="[^"]{12,}"', body):
            problems.append(f"README.md: {stem} is not described for people who cannot see it")
    for name in re.findall(r'href="#([^"]+)"', page):
        if f'<a name="{name}"></a>' not in page:
            problems.append(f"README.md: #{name} leads nowhere")
    if page.count("<details>") != page.count("</details>"):
        problems.append("README.md: unbalanced <details>")
    for tree in re.findall(r"^<details>\n.*?^</details>$(?=\n\n|\n<!--)", page, re.S | re.M):
        if "\n\n" in tree:
            problems.append("README.md: a blank line inside <details> would end its HTML block")
    return problems
