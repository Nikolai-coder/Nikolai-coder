"""Turn a snapshot and the registry into what the plates display.

Everything the plates print is derived here, in one place, from two inputs:
``registry.json`` (what the operator declares) and ``data/snapshot.json``
(what the public record says). No plate reads the network.
"""

from __future__ import annotations

import datetime as dt
import re

from . import bitface
from .theme import CYAN, EMBER, GOLD, LIME, PINK, RED, VIOLET
from .typeface import GLYPHS

FRESH_DAYS = 21  # how long a release counts as new
LEVELS = [step * 10 ** power for power in range(8) for step in (10, 25, 50)]  # 10, 25, 50, 100, 250...


def lettering(string: str) -> str:
    """Reduce any string to what FACTORY CUT can set."""
    cleaned = re.sub(r"[_\s]+", " ", string.upper())
    return "".join(char for char in cleaned if char in GLYPHS).strip() or "-"


def _version(tag: str) -> str:
    return re.sub(r"^[vV](?=\d)", "", tag)


def _count(number: int, noun: str) -> str:
    return f"{number} {noun}{'' if number == 1 else 's'}"


def _next(levels: list[int], value: int) -> int:
    return next((level for level in levels if level > value), value or 1)


def _shipped(entry: dict, repo: dict) -> list[dict]:
    """Releases of the project itself, newest first.

    A repository can also publish engine packages its app downloads for
    itself. Those are not versions of the app, so ``not_releases`` lists the
    tag prefixes to leave out of every figure.
    """
    skip = tuple(entry.get("not_releases", ()))
    return [{"tag": _version(release["tag"]), "date": release["published"][:10], "stamp": release["published"],
             "downloads": release["downloads"] or 0}
            for release in repo["releases"] if not (skip and release["tag"].startswith(skip))]


def _split(name: str) -> list[str]:
    head, _, tail = name.partition(" ")
    return [head, tail] if head == "DIAVLO" and tail else ["", name]


def _discovered(repos: dict[str, dict], registry: dict) -> list[dict]:
    """Public repositories that carry code or releases but are not in the registry yet.

    They get a card with a supply crate on it, so a newly published project
    shows up on the profile before anyone writes copy for it.
    """
    declared = {card["repo"] for card in registry["cards"]} | set(registry.get("ignore", [])) | {registry["login"]}
    found = []
    for name, repo in repos.items():
        if name in declared or repo["fork"] or repo["archived"] or not (repo["releases"] or repo["languages"]):
            continue
        title = lettering(name.replace("-", " "))
        found.append({
            "repo": name, "name": title, "title": _split(title), "field": "NEW ARRIVAL", "art": "crate", "glow": "cyan",
            "claim": repo["description"] or "Fresh out of the crate",
            "summary": repo["description"] or "A new public repository. No description has been written yet.",
            "specs": [], "stack": repo["languages"][:4], "links": [],
        })
    return sorted(found, key=lambda card: repos[card["repo"]]["pushed"] or "", reverse=True)


def _card(index: int, entry: dict, repo: dict, login: str, today: dt.date) -> dict:
    url = f"https://github.com/{login}/{repo['name']}"
    releases = _shipped(entry, repo)
    downloads = sum(release["downloads"] for release in releases)
    status = "SHIPPING" if releases else "SOURCE OPEN" if repo["languages"] else "IN ASSEMBLY"

    links = []
    if releases:
        links.append(("Download", f"{url}/releases/latest"))
    links.append(("Repository", url))
    links += [(link["label"], f"{url}/blob/{repo['branch']}/{link['path']}")
              for link in entry.get("links", []) if link.get("path") in repo["paths"]]

    stats, progress = [], (None, "LOADING" if status == "IN ASSEMBLY" else "NO RELEASE YET")
    if releases:
        stats.append(("VERSION", bitface.clean(releases[0]["tag"])[:9]))
        if downloads >= LEVELS[0]:
            stats.append(("DOWNLOADS", str(downloads)))
        if len(releases) >= 5:
            stats.append(("RELEASES", str(len(releases))))
        goal = _next(LEVELS, downloads)
        progress = (downloads / goal, f"XP {downloads}/{goal}")
    elif not entry.get("specs"):
        stats.append(("UPDATED", (repo["pushed"] or "-").replace("-", ".")))
    stats += [tuple(spec) for spec in entry.get("specs", [])]

    facts = [f"{entry['name']}. {entry['claim'].rstrip('.')}.", f"Status: {status.lower()}."]
    if releases:
        facts.append(f"Version {releases[0]['tag']}, released {releases[0]['date']}. {_count(downloads, 'download')} over "
                     f"{_count(len(releases), 'release')}.")
    facts += [f"{label}: {value}." for label, value in entry.get("specs", [])]
    return {
        **entry, "index": index, "url": url, "links": links, "status": status, "stats": stats, "progress": progress,
        "releases": releases, "downloads": downloads, "alt": " ".join(facts),
        "fresh": bool(releases) and (today - dt.date.fromisoformat(releases[0]["date"])).days <= FRESH_DAYS,
    }


def _busiest(dates: list[dt.date], days: int) -> int:
    """The most releases that ever fell inside one window of ``days`` days."""
    return max((sum(1 for other in dates if 0 <= (other - day).days < days) for day in dates), default=0)


def _trophies(shipped: list[dict], totals: dict, languages: list[str]) -> list[dict]:
    """Milestones with their state. Tiers move up by themselves once a level is passed."""
    def tier(levels: list[int], value: int) -> tuple[int | None, int]:
        passed = [level for level in levels if level <= value]
        return (passed[-1] if passed else None), _next(levels, value)

    out = []

    def won(name: str, detail: str, icon: str, colour: str) -> None:
        out.append({"name": name, "detail": detail, "icon": icon, "colour": colour, "done": True, "share": 1.0})

    def chase(name: str, value: int, goal: int, icon: str, colour: str) -> None:
        out.append({"name": name, "detail": f"{value}/{goal}", "icon": icon, "colour": colour, "done": False,
                    "share": min(1.0, value / goal)})

    if shipped:
        won("FIRST BLOOD", shipped[0]["date"].replace("-", "."), "drop", RED)
        rush = _busiest([dt.date.fromisoformat(item["date"]) for item in shipped], 30)
        if rush >= 10:
            won("SPEEDRUN", f"{rush} IN 30 DAYS", "bolt", GOLD)
        first = next((item for item in shipped if re.fullmatch(r"1\.0(\.0)?", item["tag"])), None)
        if first:
            won("VERSION ONE", first["date"].replace("-", "."), "one", LIME)
    ship, ship_next = tier([5, 10, 25, 50, 100, 250], totals["releases"])
    if ship:
        won(f"SHIPPED {ship}", f"{totals['releases']} RELEASES", "rocket", EMBER)
    club, club_next = tier(LEVELS[3:], totals["downloads"])
    if club:
        won(f"{club} CLUB", f"{totals['downloads']} DOWNLOADS", "gem", CYAN)
    if len(languages) >= 5:
        won("POLYGLOT", f"{len(languages)} LANGUAGES", "globe", VIOLET)
    stars, stars_next = tier([10, 25, 50, 100, 250, 500, 1000], totals["stars"])
    if stars:
        won(f"{stars} STARS", f"{totals['stars']} STARS", "star", GOLD)
    chase(f"{stars_next} STARS", totals["stars"], stars_next, "star", GOLD)
    chase(f"{club_next} CLUB", totals["downloads"], club_next, "crown", PINK)
    if len(out) % 2:
        chase(f"SHIP {ship_next}", totals["releases"], ship_next, "rocket", EMBER)
    return out


def view(snapshot: dict, registry: dict) -> dict:
    """The complete display model."""
    login = snapshot["login"]
    today = dt.date.fromisoformat(snapshot["captured"])
    repos = {repo["name"]: repo for repo in snapshot["repos"]}
    cards: list[dict] = []
    for entry in registry["cards"] + _discovered(repos, registry):
        repo = repos.get(entry["repo"])
        if repo is not None:  # no longer public: drop the card rather than link to nothing
            cards.append(_card(len(cards) + 1, entry, repo, login, today))

    shipped = sorted(({**release, "name": card["name"]} for card in cards for release in card["releases"]),
                     key=lambda release: release["stamp"])
    own = [repo for repo in snapshot["repos"] if not repo["fork"]]
    totals = {
        "releases": len(shipped),
        "downloads": sum(release["downloads"] for release in shipped),
        "stars": sum(repo["stars"] for repo in own),
        "lines": len(cards),
    }
    languages = sorted({language for repo in own for language in repo["languages"]})
    public = {card["repo"] for card in cards}
    components = [{**part, "count": len(public & set(part["repos"]))} for part in registry.get("components", [])]

    ticker = ["DIAVLO FACTORY"]
    if shipped:
        ticker.append(f"NEXT STOP: {shipped[-1]['name']} {shipped[-1]['tag']}")
    ticker += [f"{totals['releases']} RELEASES SHIPPED", f"{totals['downloads']} DOWNLOADS", f"{totals['stars']} STARS",
               "THIS PAGE RUNS AT 100 BPM", "HECHO EN CANARIAS"]
    return {
        "login": login, "captured": snapshot["captured"], "cards": cards, "shipped": shipped, "totals": totals,
        "languages": languages, "ticker": ticker,
        "components": [part for part in components if part["count"]],
        "bench": registry.get("bench", []),
        "sealed": [{**entry, "name": lettering(entry["name"])} for entry in registry.get("sealed", [])],
        "trophies": _trophies(shipped, totals, languages),
    }
