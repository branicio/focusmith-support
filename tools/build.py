#!/usr/bin/env python3
"""Builds the support site: the home page in six languages, its pictures and fonts, and the head,
navigation and footer that all pages share.

    python3 tools/build.py assets     # img/, fonts/, app-icon.png, from the app's own art and captures
    python3 tools/build.py pages      # index.html; head, nav and footer of the three legal pages
    python3 tools/build.py check      # texts complete, no dashes, every link and picture there

This repository lies inside the checkout of the iOS app, and `assets` and `pages` read from it: the
paintings, the store captures (Screenshots/captures), and from the String Catalog everything the app
says itself (places, letter, levels), so that the site cannot drift from it. The page's own texts are
`tools/home.<language>.json`. The legal texts are written by hand in their pages and never touched here.
"""
from __future__ import annotations

import html
import json
import math
import re
import sys
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent
APP = SITE.parent
IMG = SITE / "img"
sys.path.insert(0, str(APP / "Art/Valley"))

# language of the app and of `lang`, the site's own short name, its fragment
LANGUAGES = [("en", "en", "top"), ("pt-BR", "pt", "portugues"), ("es", "es", "espanol"),
             ("fr", "fr", "francais"), ("it", "it", "italiano"), ("de", "de", "deutsch")]
ENDONYMS = {"en": "English", "pt": "Português (Brasil)", "es": "Español", "fr": "Français", "it": "Italiano", "de": "Deutsch"}

APP_STORE = "https://apps.apple.com/app/focusmith/id6758998919"
PLAY = "https://play.google.com/store/apps/details?id=com.branicio.focusmith"
MAIL = "braniapps@gmail.com"
ADDRESS = "https://branicio.github.io/focusmith-support/"

PLACES = {"village": "Hearth Village", "watermill": "The Watermill", "orchard": "The Orchard", "bridge": "The Stone Bridge",
          "forest": "The Pine Forest", "pass": "The Mountain Pass", "lake": "The Quiet Lake", "lighthouse": "The Lighthouse",
          "greenhouse": "The Glass Garden", "observatory": "The Star Tower", "rooftops": "The Snowy Rooftops",
          "aurora": "The Northern Lights", "sunrise": "Sunrise over the Valley"}
FREE_PLACES = 3

SCALE = 1.3                       # of the painting `wide-b.png`, 1536 across
CROP = (112, 970)                 # the part of the scene that is shown: from the beam to the edge of the bench

# What all pages share: nav and footer.
SHARED = {
    "skip": {"en": "Skip to content", "pt": "Ir para o conteúdo", "es": "Ir al contenido", "fr": "Aller au contenu", "it": "Vai al contenuto", "de": "Zum Inhalt springen"},
    "home": {"en": "Home", "pt": "Início", "es": "Inicio", "fr": "Accueil", "it": "Home", "de": "Start"},
    "privacy": {"en": "Privacy", "pt": "Privacidade", "es": "Privacidad", "fr": "Confidentialité", "it": "Privacy", "de": "Datenschutz"},
    "terms": {"en": "Terms", "pt": "Termos", "es": "Términos", "fr": "Conditions", "it": "Termini", "de": "Nutzungsbedingungen"},
    "tagline": {"en": "Habit tracker and focus timer", "pt": "Hábitos e timer de foco", "es": "Hábitos y temporizador de enfoque", "fr": "Suivi d’habitudes et minuteur focus", "it": "Abitudini e timer per concentrarsi", "de": "Habit-Tracker und Fokus-Timer"},
    "privacy.long": {"en": "Privacy Policy", "pt": "Política de Privacidade", "es": "Política de Privacidad", "fr": "Politique de confidentialité", "it": "Informativa sulla privacy", "de": "Datenschutzerklärung"},
    "terms.long": {"en": "Terms of Use", "pt": "Termos de Uso", "es": "Términos de Uso", "fr": "Conditions d’utilisation", "it": "Termini di utilizzo", "de": "Nutzungsbedingungen"},
    "imprint": {"en": "Legal notice", "pt": "Aviso legal", "es": "Aviso legal", "fr": "Mentions légales", "it": "Note legali", "de": "Impressum"},
    "contact": {"en": "Contact", "pt": "Contato", "es": "Contacto", "fr": "Contact", "it": "Contatti", "de": "Kontakt"},
    "rights": {"en": "© 2026 Focusmith. All rights reserved.", "pt": "© 2026 Focusmith. Todos os direitos reservados.", "es": "© 2026 Focusmith. Todos los derechos reservados.", "fr": "© 2026 Focusmith. Tous droits réservés.", "it": "© 2026 Focusmith. Tutti i diritti riservati.", "de": "© 2026 Focusmith. Alle Rechte vorbehalten."},
    "nothing": {"en": "No data collected", "pt": "Nenhum dado coletado", "es": "No se recopilan datos", "fr": "Aucune donnée collectée", "it": "Nessun dato raccolto", "de": "Keine Daten erfasst"},
}
RANGES = {
    "en": ("90% or more", "70 to 89%", "50 to 69%", "0 to 49%"),
    "pt": ("90% ou mais", "70 a 89%", "50 a 69%", "0 a 49%"),
    "es": ("90% o más", "70 a 89%", "50 a 69%", "0 a 49%"),
    "fr": ("90\u202f% ou plus", "70 à 89\u202f%", "50 à 69\u202f%", "0 à 49\u202f%"),
    "it": ("90% o più", "dal 70 all’89%", "dal 50 al 69%", "dallo 0 al 49%"),
    "de": ("ab 90\u00a0%", "70 bis 89\u00a0%", "50 bis 69\u00a0%", "0 bis 49\u00a0%"),
}


# ---------------------------------------------------------------------------- pictures and fonts

def assets() -> None:
    from fontTools.ttLib import TTFont
    from PIL import Image, ImageChops, ImageDraw, ImageEnhance
    from wide_scene import ART, Wide, fitted, trimmed

    def save(picture: Image.Image, name: str, quality: int = 82) -> None:
        path = IMG / name
        path.parent.mkdir(parents=True, exist_ok=True)
        picture.save(path, quality=quality, method=6)
        print(f"  {name:30} {picture.width} x {picture.height}  {path.stat().st_size // 1024} KB")

    def rounded(picture: Image.Image, radius: int) -> Image.Image:
        mask = Image.new("L", (picture.width * 3, picture.height * 3), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, mask.width - 1, mask.height - 1], radius * 3, fill=255)
        out = picture.convert("RGBA")
        out.putalpha(mask.resize(picture.size, Image.LANCZOS))
        return out

    # The workshop with the window finished. The dark panes lie over it, one by one, until they are lit.
    wide = Wide(SCALE)
    save(wide.scene(letter=False), "workshop.webp", 80)
    side = wide.glass().width
    valley = APP / "Focusmith/Resources/Assets.xcassets/Valley"
    frost = Image.open(valley / "valley-lighthouse-frost.imageset/valley-lighthouse-frost.jpg").convert("RGB")
    frost = ImageEnhance.Color(frost).enhance(0.45)
    frost = ImageChops.multiply(frost, Image.new("RGB", frost.size, (237, 237, 237)))
    save(Image.blend(frost, Image.new("RGB", frost.size, (34, 38, 66)), 0.55).resize((side, side), Image.LANCZOS), "frost.webp", 70)
    save(fitted(trimmed(Image.open(valley / "prop-envelope.imageset/prop-envelope.png").convert("RGBA")), 150), "envelope.webp")
    for place in PLACES:
        save(trimmed(Image.open(ART / f"window-{place}-7.png").convert("RGBA")).resize((320, 320), Image.LANCZOS), f"windows/{place}.webp", 80)

    # Real screens, each in its language.
    for language, short, _ in LANGUAGES:
        captures = APP / "Screenshots/captures" / language
        if not (captures / "session.png").exists():
            print(f"  {language}: no captures yet (Screenshots/store_frames.py capture {language} --iphone)")
            continue
        def shot(name: str) -> tuple[Image.Image, dict, float]:
            picture = Image.open(captures / f"{name}.png").convert("RGB")
            facts = json.loads((captures / f"{name}.json").read_text())
            return picture, facts["frames"], picture.width / facts["window"][0]
        def cut(picture: Image.Image, box: list[float], scale: float) -> Image.Image:
            x, y, w, h = box
            return picture.crop((round(x * scale), round(y * scale), round((x + w) * scale), round((y + h) * scale)))

        picture, frames, scale = shot("session")
        # To just above the pick-up note.
        save(cut(picture, [0, 56, 440, 694], scale).resize((880, 1388), Image.LANCZOS), f"{short}/session.webp", 80)

        picture, frames, scale = shot("widgets")
        # Without the name under it, and without the two points of wallpaper that the element's frame includes.
        boxes = [[x + 2, y + 2, w - 4, 170] for x, y, w, _ in frames["widget"]]
        left, top = min(b[0] for b in boxes), min(b[1] for b in boxes)
        board = Image.new("RGBA", (364 * 2, (170 + 22 + 170) * 2), (0, 0, 0, 0))
        for index, box in enumerate(sorted(boxes, key=lambda b: (b[1], b[0]))):
            piece = cut(picture, box, scale).resize((round(box[2] * 2), 340), Image.LANCZOS)
            board.alpha_composite(rounded(piece, 52), (round((box[0] - left) * 2), 0 if index < 2 else (170 + 22) * 2))
        save(board, f"{short}/widgets.webp", 84)

        picture, frames, scale = shot("journal")
        letter = cut(picture, frames["week-letter"][0], scale)
        save(rounded(letter.resize((808, round(808 * letter.height / letter.width)), Image.LANCZOS), 36), f"{short}/letter.webp", 86)

    # The picture a link to the page carries: the banner of the store listing.
    Image.open(APP / "Screenshots/Screenshots-3.0.0/en/feature-graphic.png").convert("RGB").save(IMG / "share.jpg", quality=86, optimize=True)

    icon = Image.open(APP / "Focusmith/Resources/Assets.xcassets/AppIcon.appiconset/icon-1024.png").convert("RGB")
    icon.resize((256, 256), Image.LANCZOS).quantize(255, dither=Image.Dither.FLOYDSTEINBERG).save(SITE / "app-icon.png", optimize=True)
    print(f"  app-icon.png  {(SITE / 'app-icon.png').stat().st_size // 1024} KB")

    for name in ("Fraunces-Display", "Fraunces-Text", "Fraunces-TextItalic"):
        font = TTFont(APP / f"Focusmith/Resources/Fonts/{name}.ttf")
        font.flavor = "woff2"
        font.save(SITE / f"fonts/{name}.woff2")
        print(f"  fonts/{name}.woff2  {(SITE / f'fonts/{name}.woff2').stat().st_size // 1024} KB")


# ------------------------------------------------------------------------------------------ pages

class Words:
    """The texts of one language: the page's own, and the app's from its catalog."""
    catalog = None

    def __init__(self, language: str):
        self.language = language
        self.page = json.loads((SITE / f"tools/home.{language}.json").read_text())
        if Words.catalog is None:
            Words.catalog = json.loads((APP / "Focusmith/Resources/Localizable.xcstrings").read_text())["strings"]

    def __getitem__(self, key: str) -> str:
        return html.escape(self.page[key], quote=False)

    def attribute(self, key: str) -> str:
        return html.escape(self.page[key], quote=True)

    def app(self, key: str) -> str:
        here = Words.catalog[key].get("localizations", {}).get(self.language)
        return html.escape(here["stringUnit"]["value"] if here else key, quote=False)


def translated(key: str, tag: str = "span", attributes: str = "") -> str:
    texts = SHARED[key]
    marks = " ".join(f'data-i18n-{short}="{html.escape(texts[short], quote=True)}"' for _, short, _ in LANGUAGES)
    return f"<{tag}{' ' + attributes if attributes else ''} {marks}>{html.escape(texts['en'], quote=False)}</{tag}>"


def head(title: str, description: str, more: str = "") -> str:
    return f"""<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<meta name="description" content="{description}">
<meta name="color-scheme" content="light dark">
{more}<link rel="icon" href="app-icon.png">
<link rel="preload" href="fonts/Fraunces-Display.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="fonts/fonts.css">
<link rel="stylesheet" href="styles.css">
<script src="site.js" defer></script>
</head>"""


def header(active: str) -> str:
    def link(page: str, key: str) -> str:
        return "        " + translated(key, "a", f'href="{page}"' + (' class="active" aria-current="page"' if page == active else ""))
    help_marks = " ".join(f'data-i18n-{short}="{Words(language).attribute("nav.help")}"' for language, short, _ in LANGUAGES)
    tabs = "\n".join(f'        <button role="tab" class="langtab" data-lang-target="{short}" aria-label="{ENDONYMS[short]}">{short.upper()}</button>'
                     for _, short, _ in LANGUAGES)
    return f"""<header>
  <div class="nav">
    <a class="brand" href="index.html"><img src="app-icon.png" width="34" height="34" alt=""><b>Focusmith</b></a>
    <div class="nav-right">
      <nav class="nav-links">
{link("index.html", "home")}
        <a href="index.html#help-en" data-help {help_marks}>Help</a>
{link("privacy.html", "privacy")}
{link("terms.html", "terms")}
      </nav>
      <div class="langtabs" role="tablist" aria-label="Language">
{tabs}
      </div>
    </div>
  </div>
</header>"""


def footer() -> str:
    return f"""<footer>
  <div class="wrap">
    <div class="foot-top">
      <div class="foot-brand">
        <img src="app-icon.png" width="40" height="40" alt="">
        <div>
          <b>Focusmith</b>
          {translated("tagline")}
        </div>
      </div>
      <nav class="foot-links">
        {translated("home", "a", 'href="index.html"')}
        {translated("privacy.long", "a", 'href="privacy.html"')}
        {translated("terms.long", "a", 'href="terms.html"')}
        {translated("imprint", "a", 'href="impressum.html"')}
        {translated("contact", "a", f'href="mailto:{MAIL}"')}
      </nav>
    </div>
    <div class="foot-bottom">
      {translated("rights")}
      {translated("nothing", "span", 'class="privacy-badge"')}
    </div>
  </div>
</footer>"""


def pane_paths(cx: float, cy: float, radius: float) -> list[str]:
    """The seven panes as in `Shared/WindowGlass.swift`: six sectors clockwise from the top, then the middle."""
    inner = radius * 0.42
    def at(r: float, degrees: float) -> str:
        a = math.radians(degrees)
        return f"{cx + r * math.cos(a):.1f} {cy + r * math.sin(a):.1f}"
    paths = []
    for index in range(6):
        a = -120 + 60 * index
        paths.append(f"M{at(radius, a)}A{radius:.1f} {radius:.1f} 0 0 1 {at(radius, a + 60)}L{at(inner, a + 60)}"
                     f"A{inner:.1f} {inner:.1f} 0 0 0 {at(inner, a)}Z")
    paths.append(f"M{at(inner, 0)}A{inner:.1f} {inner:.1f} 0 1 1 {at(inner, 180)}A{inner:.1f} {inner:.1f} 0 1 1 {at(inner, 0)}Z")
    return paths


def scene(short: str, words: Words) -> str:
    """The workshop: the painting, seven dark panes over its window, and the tag on the bench."""
    # The numbers of `Wide(SCALE)`, so that `pages` needs no pictures: opening 812..1285 by 150..637.
    squeeze = (1285 - 812) / (637 - 150)
    cx, cy = (812 + 1285) / 2 * SCALE, (150 + 637) / 2 * squeeze * SCALE
    opening = (1285 - 812) / 2 * SCALE
    glass = opening * 1.014 * 688 / 600             # half the exported picture of the window
    disc = opening * 1.014
    width, height = 1997, 1293
    top, tall = CROP
    lead = disc * 2 * 0.016
    panes = pane_paths(cx, cy, disc)
    clips = "".join(f'<clipPath id="{short}-pane-{i}"><path d="{d}"/></clipPath>' for i, d in enumerate(panes))
    dark = "".join(
        f'<g class="pane" clip-path="url(#{short}-pane-{i})"><image href="img/frost.webp" x="{cx - glass:.1f}" y="{cy - glass:.1f}" '
        f'width="{2 * glass:.1f}" height="{2 * glass:.1f}"/></g>' for i in range(7))
    flash = "".join(f'<path class="flash" d="{d}"/>' for d in panes)
    inner = disc * 0.42
    spokes = "".join(
        f"M{cx + inner * math.cos(a):.1f} {cy + inner * math.sin(a):.1f}L{cx + disc * math.cos(a):.1f} {cy + disc * math.sin(a):.1f}"
        for a in (math.radians(-60 + 60 * i) for i in range(6)))
    letter = words.app("valley.letter.lighthouse").split("\n\n")
    paragraphs = "\n".join(f"        <p>{p}</p>" for p in letter)
    return f"""  <div class="scene" data-window>
    <div class="stage">
      <svg viewBox="0 {top} {width} {tall}" aria-hidden="true" focusable="false">
        <defs>{clips}</defs>
        <image href="img/workshop.webp" width="{width}" height="{height}"/>
        <g class="night">{dark}<g class="leads" fill="none" stroke="#261914" stroke-width="{lead:.1f}"><circle cx="{cx:.1f}" cy="{cy:.1f}" r="{inner:.1f}"/><path d="{spokes}"/></g>{flash}</g>
        <rect class="dusk" y="{top}" width="{width}" height="{tall}"/>
      </svg>
      <button type="button" class="glass" aria-label="{words.attribute("hero.window")}" data-days="{words.attribute("hero.days")}"></button>
      <div aria-live="polite">
        <p class="tag">{words["hero.tap"]}</p>
        <button type="button" class="tag post" hidden><img src="img/envelope.webp" width="58" height="40" alt=""><span>{words["hero.whole"]}<b>{words.app("Open the letter")}</b></span></button>
      </div>
    </div>
    <dialog class="letter" aria-label="{words.app("The Lighthouse")}">
      <img src="img/windows/lighthouse.webp" width="96" height="96" alt="">
{paragraphs}
      <p class="sender">{words.app("Tomas, the lighthouse keeper")}</p>
      <form method="dialog"><button class="button">{words.app("Close")}</button></form>
    </dialog>
  </div>"""


def ring(share: float) -> str:
    around = 2 * math.pi * 26
    return (f'<svg viewBox="0 0 64 64" width="64" height="64" aria-hidden="true"><circle class="ring-well" cx="32" cy="32" r="26"/>'
            f'<circle class="ring-fill" cx="32" cy="32" r="26" stroke-dasharray="{around * share:.1f} {around:.1f}" transform="rotate(-90 32 32)"/></svg>')


def home(language: str, short: str, fragment: str) -> str:
    w = Words(language)
    levels = "\n".join(
        f"        <li>{ring(share)}<div><b>{w.app(name)}</b><span>{html.escape(label)}</span></div></li>"
        for name, share, label in zip(("Excellent", "Good", "Building", "Starting"), (0.9, 0.78, 0.58, 0.28), RANGES[short]))
    places = "\n".join(
        f'        <li><img src="img/windows/{place}.webp" width="160" height="160" loading="lazy" alt=""><b>{w.app(name)}</b>'
        + (f'<span>{w["plans.free"]}</span>' if index < FREE_PLACES else "") + "</li>"
        for index, (place, name) in enumerate(PLACES.items()))
    def plan(name: str, count: int) -> str:
        items = "\n".join(f'          <li>{w[f"plans.{name}.{i}"]}</li>' for i in range(1, count + 1))
        return f"""      <div class="plan {name}">
        <h3>{w[f"plans.{name}"]}</h3>
        <ul>
{items}
        </ul>
      </div>"""
    def questions(group: str, names: tuple[str, ...]) -> str:
        items = "\n".join(
            f'          <details id="{name}-{short}"><summary>{w[f"help.{name}.q"]}</summary><p>{w[f"help.{name}.a"]}</p></details>' for name in names)
        return f"""      <div class="help-group">
        <h3>{w[f"help.{group}"]}</h3>
        <div>
{items}
        </div>
      </div>"""
    return f"""<section data-lang="{short}" id="{fragment}" lang="{language}" data-title="{w.attribute("title")}">

<div class="opening">
  <div class="opening-text">
    <h1>{w["hero.title"]}</h1>
    <p>{w["hero.sub"]}</p>
    <p class="stores"><a class="button" href="{APP_STORE}">App Store</a><a class="button" href="{PLAY}">Google Play</a></p>
    <p><a class="plain" href="#help-{short}">{w["hero.help"]}</a></p>
  </div>
{scene(short, w)}
</div>

<div class="band-page">
  <div class="wrap">
    <h2>{w["what.title"]}</h2>
    <p class="lead">{w["what.text"]}</p>
    <div class="tour">
      <figure class="tour-session"><img src="img/{short}/session.webp" width="440" height="694" loading="lazy" alt="{w.attribute("focus.alt")}"></figure>
      <div class="tour-focus">
        <h3>{w["focus.title"]}</h3>
        <p>{w["focus.text"]}</p>
      </div>
      <div class="tour-widgets">
        <img src="img/{short}/widgets.webp" width="364" height="362" loading="lazy" alt="{w.attribute("widgets.alt")}">
        <div>
          <h3>{w["widgets.title"]}</h3>
          <p>{w["widgets.text"]}</p>
        </div>
      </div>
    </div>
    <div class="tour-journal">
      <div>
        <h3>{w["journal.title"]}</h3>
        <p>{w["journal.text"]}</p>
        <dl>
          <div><dt>{w["ember.title"]}</dt><dd>{w["ember.text"]}</dd></div>
          <div><dt>{w["learn.title"]}</dt><dd>{w["learn.text"]}</dd></div>
          <div><dt>{w["private.title"]}</dt><dd>{w["private.text"]}</dd></div>
        </dl>
      </div>
      <img src="img/{short}/letter.webp" width="404" height="401" loading="lazy" alt="{w.attribute("journal.alt")}">
    </div>
  </div>
</div>

<div class="band-night">
  <div class="wrap">
    <h2>{w["valley.title"]}</h2>
    <p class="lead">{w["valley.text"]}</p>
    <ul class="album">
{places}
    </ul>
  </div>
</div>

<div class="band-page">
  <div class="wrap score">
    <div>
      <h2>{w["score.title"]}</h2>
      <p class="lead">{w["score.text"]}</p>
    </div>
    <ul class="levels">
{levels}
    </ul>
  </div>
  <div class="wrap">
    <h2>{w["plans.title"]}</h2>
    <div class="plans">
{plan("free", 7)}
{plan("premium", 6)}
    </div>
    <p class="note">{w["plans.note"]}</p>
  </div>
</div>

<div class="band-well">
  <div class="wrap help" id="help-{short}">
    <h2>{w["help.title"]}</h2>
{questions("window", ("new", "pane", "missed", "pause", "reminder", "widget"))}
{questions("sessions", ("blocked", "stop", "needed", "short"))}
{questions("plan", ("cancel", "restore", "lapse", "move"))}
    <div class="contact">
      <div>
        <h2>{w["contact.title"]}</h2>
        <p>{w["contact.text"]}</p>
      </div>
      <p><a class="button" href="mailto:{MAIL}">{w["contact.button"]}</a><span>{MAIL}</span></p>
    </div>
  </div>
</div>

</section>"""


def pages() -> None:
    english = Words("en")
    card = "".join(f'<meta {kind}="{name}" content="{value}">\n' for kind, name, value in (
        ("property", "og:type", "website"), ("property", "og:url", ADDRESS), ("property", "og:title", english.attribute("title")),
        ("property", "og:description", english.attribute("description")), ("property", "og:image", ADDRESS + "img/share.jpg"),
        ("name", "twitter:card", "summary_large_image"))) + '<link rel="preload" href="img/workshop.webp" as="image">\n'
    skip = translated("skip", "a", 'class="skip-link" href="#top"')
    sections = "\n\n".join(home(*language) for language in LANGUAGES)
    (SITE / "index.html").write_text(f"""<!DOCTYPE html>
<html lang="en">
{head(english["title"], english.attribute("description"), card)}
<body class="home">

{skip}

{header("index.html")}

<main>
{sections}
</main>

{footer()}

</body>
</html>
""")
    for name in ("privacy.html", "terms.html", "impressum.html"):
        path = SITE / name
        text = path.read_text()
        title = re.search(r"<title>(.*?)</title>", text, re.S)[1].replace(" — ", " | ")
        description = re.search(r'<meta name="description" content="(.*?)">', text, re.S)[1]
        extra = "".join(re.findall(r'<meta name="robots"[^>]*>\n', text))
        text = re.sub(r"<head>.*?</head>", lambda _: head(title, description, extra), text, count=1, flags=re.S)
        text = re.sub(r"<header>.*?</header>", lambda _: header(name), text, count=1, flags=re.S)
        text = re.sub(r"<footer>.*?</footer>", lambda _: footer(), text, count=1, flags=re.S)
        path.write_text(text)
    print("index.html, and head, navigation and footer of privacy.html, terms.html and impressum.html")


# ------------------------------------------------------------------------------------------ check

def check() -> None:
    problems = []
    keys = list(json.loads((SITE / "tools/home.en.json").read_text()))
    for language, _, _ in LANGUAGES:
        path = SITE / f"tools/home.{language}.json"
        if not path.exists():
            problems.append(f"{path.name} is missing")
            continue
        page = json.loads(path.read_text())
        if list(page) != keys:
            problems.append(f"{path.name}: other keys than the English: {sorted(set(keys) ^ set(page)) or 'another order'}")
        problems += [f"{path.name}: {key}: a dash" for key, text in page.items() if re.search("[–—]", text)]
        problems += [f"{path.name}: {key}: empty" for key, text in page.items() if not text.strip()]
        if "{n}" not in page.get("hero.days", ""):
            problems.append(f"{path.name}: hero.days lacks {{n}}")
    ids = {}
    for name in ("index.html", "privacy.html", "terms.html", "impressum.html"):
        text = (SITE / name).read_text()
        found = re.findall(r'\sid="([^"]+)"', text)
        problems += [f"{name}: the id {i} stands twice" for i in {i for i in found if found.count(i) > 1}]
        ids[name] = set(found)
    for name in ids:
        text = (SITE / name).read_text()
        for target in re.findall(r'(?:src|href)="([^"]+)"', text):
            if re.match(r"(https?:|mailto:|tel:|data:)", target):
                continue
            file, _, anchor = target.partition("#")
            if file and not (SITE / file).exists():
                problems.append(f"{name}: {target} is not there")
            elif anchor and (file or name) in ids and anchor not in ids[file or name] | {f for _, _, f in LANGUAGES}:
                problems.append(f"{name}: nothing is called #{anchor}")
    for font in re.findall(r"url\(([^)]+)\)", (SITE / "fonts/fonts.css").read_text()):
        if not (SITE / "fonts" / font).exists():
            problems.append(f"fonts.css: {font} is not there")
    print("\n".join(problems) or "Everything is there.")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    steps = {"assets": assets, "pages": pages, "check": check}
    if len(sys.argv) < 2 or any(a not in steps for a in sys.argv[1:]):
        raise SystemExit(__doc__)
    for step in sys.argv[1:]:
        steps[step]()
