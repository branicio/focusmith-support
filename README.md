# Focusmith Support

Support website for the [Focusmith](https://apps.apple.com/app/focusmith) app (iOS and Android).

## Pages

| Page | URL |
|------|-----|
| **Support Home** | https://branicio.github.io/focusmith-support/ |
| **Privacy Policy** | https://branicio.github.io/focusmith-support/privacy.html |
| **Terms of Use** | https://branicio.github.io/focusmith-support/terms.html |
| **Impressum / Legal notice** (one section per language, switched by the language bar like the other pages; all stacked without JS) | https://branicio.github.io/focusmith-support/impressum.html |

Headings are set in Fraunces, the typeface of the app since 3.0, self-hosted in `fonts/` (`fonts.css` + woff2, OFL in `LICENSES.txt`); text uses the system font. No page loads anything from another server.

## How the pages are made

`tools/build.py` writes the site. It expects this repository inside the app repository (`Focusmith/focusmith-support`), because the pictures, the names of the places and the letters come from the app itself.

| Command | What it does |
|---|---|
| `python3 tools/build.py assets` | Makes everything in `img/`: the painted workshop, the frosted panes, the thirteen windows, and per language a session, the widgets and a weekly letter, cut from the store captures in `../Screenshots/captures/<language>/`. Says which captures are missing. |
| `python3 tools/build.py pages` | Writes `index.html` from `tools/home.<language>.json` and the String Catalogs of the app, and gives `privacy.html`, `terms.html` and `impressum.html` the same head, header and footer. |
| `python3 tools/build.py check` | Looks for links, anchors and pictures that lead nowhere, and for languages with missing text. |

Edit the home page in `tools/home.<language>.json` (all six carry the same keys) or in `home()` in `tools/build.py`, never in `index.html`. The texts of the three legal pages are edited in the pages themselves; everything outside `<main>` there is overwritten by `pages`.

An important change to the Terms goes together with `TermsOfUse.version` in both apps (see `AGENTS.md` there).

## The window on the home page

The workshop is a painted picture, and the seven panes are drawn over it: a frosted copy of each pane covers the painting until the pane is lit. The page opens with four lit, the fifth lights up by itself, and each tap lights the next; after the seventh there is a letter in a `<dialog>`. The six languages share one count. With reduced motion nothing lights up by itself, and without JavaScript the window is simply finished.

## Languages

Every page carries English, Brazilian Portuguese, Spanish, French, Italian and German.
The **EN / PT / ES / FR / IT / DE** tabs in the header switch the whole page — one
language is visible at a time.

| Language | Fragment | Section |
|---|---|---|
| English | `#top` | `<section data-lang="en">` |
| Português (Brasil) | `#portugues` | `<section data-lang="pt">` |
| Español | `#espanol` | `<section data-lang="es">` |
| Français | `#francais` | `<section data-lang="fr">` |
| Italiano | `#italiano` | `<section data-lang="it">` |
| Deutsch | `#deutsch` | `<section data-lang="de">` |

Still one canonical URL per document — App Store Connect takes a single privacy policy
URL — and the app deep-links a language with a fragment (`privacy.html#portugues`) from
Settings.

The help on the home page has an anchor in each language (`index.html#help-de`), and so has every
question (`index.html#blocked-fr`): such a link opens the right language and the answer, which makes
it handy in a reply to somebody.

The choice survives navigation between pages, by two independent means:

1. An explicit tab click is remembered in `localStorage`.
2. Every internal page link is rewritten to carry the active language's fragment, so a
   copied link keeps its language and the choice holds even where storage is blocked
   (Safari private browsing, cookies disabled).

Resolution order on load is **fragment → stored choice → `navigator.language` → English**.
A fragment wins so a shared or app-supplied link always shows the language it names; a
stored choice beats the browser locale because someone who picked Português on an
English-locale machine meant it. A fragment-driven load does *not* overwrite the stored
choice — only an explicit tab click does.

### How it degrades

`styles.css` only hides a language when `<html data-js="on">` is present, and `site.js`
sets that attribute on its very first line. If the script fails to load or parse, the
attribute is never set and **every language renders stacked** — the readable state
this design falls back to. The script's `try/catch` then *removes* the attribute if setup
fails partway, withdrawing the stylesheet's permission to hide anything.

That makes "no language visible" structurally impossible, which matters when the content
being hidden is a privacy policy.

### Accessibility and shared texts

Markup supplies only `data-lang` on each section and
`role="tab"` + `data-lang-target` on each control; `site.js` stamps every ARIA attribute
(`role="tabpanel"`, ids, `aria-controls`, `aria-selected`, `aria-hidden`, roving tabindex)
at load, so the relationships cannot drift.

Shared chrome outside the language sections — nav links, footer — is translated with
`data-i18n-en` / `-pt` / `-es` / `-fr` / `-it` / `-de` attributes. The authored text is captured as the baseline,
so an element with no `data-i18n-es` falls back to English rather than keeping stale
Portuguese.

## Contact

For questions or support, email [braniapps@gmail.com](mailto:braniapps@gmail.com).
