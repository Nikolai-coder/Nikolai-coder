# How this profile is built

The profile of [@Nikolai-coder](https://github.com/Nikolai-coder) is a video game that GitHub does not know it is
running. It uses no template, no third-party widget and no script. Everything on it is made by the Python package in
this folder, in two halves:

| Half | What it makes | When it runs | Needs |
| :-- | :-- | :-- | :-- |
| **Plates** `python3 -m factory` | The SVG cards, counters, trophies and signs in [`../assets`](../assets), and the marked blocks of [`../README.md`](../README.md) | Every day, in GitHub Actions | Python 3.11+, nothing else |
| **Films** `python3 -m factory.films` | The title screen and the boss fight in [`../assets/films`](../assets/films) | By hand, when a scene changes | gcc, numpy, opencv-python, Pillow |

The plates have two inputs: [`registry.json`](registry.json), what the operator declares, and
[`data/snapshot.json`](data/snapshot.json), what the public record says. The films hold no figures, so they never go
out of date.

## The tricks

**Real 3D in an SVG.** GitHub shows SVG files but never runs code in them, so nothing can be computed on the visitor's
side. [`solid.py`](solid.py) turns each object at build time: it poses it 24 times (16 for the locked characters), lights
it, projects it and writes flat polygons. The poses sit side by side on a strip, and one CSS `steps()` animation pulls the
strip past a window, like film. Colours have four bits per channel, which gives the facets their console look and lets
neighbouring faces share a path.

**The title screen.** [`films/raster.c`](films/raster.c) is a small triangle rasterizer: z-buffer, perspective-correct
textures sampled without filtering, fog that fades into the sky behind, additive light. [`films/title.py`](films/title.py)
directs the scene. It is drawn 423 pixels wide, because a desktop README is 846 pixels wide and every pixel of the picture
then covers exactly two by two on screen. Colours are cut to five bits with ordered dither, as a 16-bit framebuffer would.

**The loop closes.** One bar at 100 BPM lasts 2.4 seconds: 48 frames at 20 per second, 12 to a beat, 3 to a sixteenth.
Every motion is a function of the position in the bar, and the road repeats after exactly one bar of driving. The snare
follows the dembow. The plates use the same tempo.

**The fight.** GitHub lets a README keep `<details>`. The fight is five films inside each other's `<details>`, with the
attack buttons as `<summary>`. An animated picture starts when it is first shown, so every move plays from its beginning.

**The lettering.** Neither face is a font file. [`typeface.py`](typeface.py) holds FACTORY CUT, stroke skeletons with
corners cut at 45 degrees, used for titles in chrome. [`bitface.py`](bitface.py) holds FACTORY BIT, a 5 by 7 pixel alphabet
for everything small. [`icons.py`](icons.py) holds the pixel icons; none of them is anybody's logo.

## What GitHub allows, and what this design does about it

| Limit of a GitHub README | Consequence here |
| :-- | :-- |
| No CSS, no JavaScript, no inline SVG in Markdown | Everything is a separate file shown through `<img>` |
| SVG inside `<img>` cannot run scripts or load fonts, images or stylesheets | Plates are self-contained: paths, gradients, one `<style>` block |
| Files are served with a policy that forbids pictures embedded in an SVG (`default-src 'none'`) | Plates are pure vector; anything with pixels is a WebP of its own |
| The sanitizer keeps `<picture>`, and on `<source>` only `media` and the first URL of `srcset` | Phones get their own layout of every plate and film through `(max-width: 600px)` |
| GitHub rewrites queries that name a colour scheme | None does. Plates are opaque, so one version suits light and dark |
| Some visitors ask for reduced motion | Films have a still, and every plate carries `@media (prefers-reduced-motion: reduce)` |
| Flashing light can hurt people | No large area flashes more than twice a second |

`python3 -m factory --check` enforces the rest: well-formed XML, no reference that leaves the file or points at nothing, at
most 120 KB per plate as downloaded and 2.6 MB per film, a phone layout and a description for every picture, no link to a
missing file or anchor.

## What every figure counts

| Figure | Definition |
| :-- | :-- |
| Version | Tag of the latest published release; drafts are ignored |
| Downloads | Sum, over all releases of a project, of the download counter of the largest file in each release |
| Releases | Published releases of the projects on the cards. `not_releases` in the registry lists tag prefixes to leave out: DIAVLOWAV also publishes engine packages (`sidecars-…`) that the app fetches for itself, and those are not versions of the app |
| XP | Downloads, against the next step of 10, 25, 50, 100, 250, 500, 1000… |
| Stars | As reported, over all public repositories that are not forks |
| Status | `SHIPPING` has a release, `SOURCE OPEN` has code, `IN ASSEMBLY` has neither yet |
| `NEW!` | The latest release is at most 21 days old |
| Trophies | Worked out in [`model.py`](model.py) from the same record. Tiers move up by themselves, and the locked ones show how far they are |
| Pips in the loadout | How many of the public projects use the component, as declared in the registry |

A figure that does not exist is not shown. A project without a release gets a loading bar that never claims a percentage.

## When something fails

- Every request is retried three times. If the record still cannot be read, the build keeps the last snapshot, prints a
  warning and exits cleanly. The page simply stays as it was.
- If the repository listing fails but single repositories answer, known repositories are refreshed one by one.
- A card whose repository is no longer public is dropped, and so are its links. A link to a file is only written if that
  file exists on the default branch.
- Nothing is written unless every plate passes inspection.
- The workflow commits as `github-actions[bot]`, only when a file changed. Those commits do not count as your contributions.

## Layout

```
README.md                  the page; generated blocks sit between "factory:" markers
assets/                    generated plates, wide and tall; never edit by hand
assets/films/              rendered films, wide and tall, each with a still
factory/
  __main__.py              the build: collect, render, inspect, write
  collect.py               GitHub API client, retries, snapshot
  model.py                 snapshot + registry -> what the plates display
  readme.py                the markup, the fight, and the README weave
  solid.py  items.py       the 3D kernel and the objects made with it
  typeface.py  bitface.py  icons.py   lettering and icons
  theme.py  parts.py  svg.py          colours and tempo, the HUD kit, SVG helpers
  plates/                  one file per plate: ticker, banner, card, move, score, trophies, loadout, locked, outro
  films/                   raster.c, engine.py, models.py, title.py, boss.py, press.py
  registry.json            what you declare
  data/snapshot.json       last good read of the public record
.github/workflows/factory.yml
archive/                   earlier profiles, kept whole
```

## Maintaining it

**Add or edit a card.** Edit `cards` in `registry.json`:

```json
{
  "repo": "repository-name",
  "name": "DIAVLO NAME",
  "title": ["DIAVLO", "NAME"],
  "field": "AUDIO",
  "art": "crate",
  "glow": "cyan",
  "claim": "One line, under 38 characters if you can",
  "summary": "One or two sentences for the README. State only what the repository shows.",
  "specs": [["Stems", "6"]],
  "stack": ["Rust", "FFmpeg"],
  "links": [{"label": "Demo", "path": "media/demo.mp4"}]
}
```

`art` is one of the objects in [`items.py`](items.py); a new one is a function that takes a position in the bar and returns
a solid. `glow` is `violet`, `pink`, `lime`, `gold`, `red` or `cyan`. A public repository with code or releases that is not
in the registry gets a supply crate automatically; list it under `ignore` to keep it off the page.

**Locked characters.** `sealed` is a list of names and objects. When one ships, delete it there and add a card.

**Text.** Anything outside the markers in `README.md` is yours.

**Run it.**

```bash
python3 -m factory --offline    # redraw from the saved snapshot
python3 -m factory              # read the API first (set GITHUB_TOKEN to avoid the anonymous rate limit)
python3 -m factory --check      # what CI runs on pull requests
python3 -m factory.films title  # render one film again: title, idle, rm, quack, reboot or ko
```

**The workflow.** [`factory.yml`](../.github/workflows/factory.yml) runs daily at 05:23 UTC, on pushes to `main` that touch
the generator, and from the Actions tab (*Factory* → *Run workflow*). It uses the repository's own `GITHUB_TOKEN`; there is
no secret to create. Only the `build` job may write, and only to this repository.

## Mantenimiento rápido (ES)

- **Cambiar textos o proyectos:** edita `factory/registry.json` y ejecuta `python3 -m factory --offline`.
- **Publicar un personaje bloqueado:** quítalo de `sealed` y añade su tarjeta en `cards` con su repositorio.
- **Proyecto nuevo sin hacer nada:** si el repo es público y tiene código o una versión, aparece solo con una caja sorpresa.
- **Cambiar la portada o el combate:** `factory/films/title.py` y `boss.py`; después, `python3 -m factory.films title`.
- **Forzar una actualización:** pestaña *Actions* → *Factory* → *Run workflow*.
- **Si el flujo falla:** la página no se rompe; se queda con la última lectura buena.
- **Volver a un perfil anterior:** están completos en [`archive/`](../archive).
