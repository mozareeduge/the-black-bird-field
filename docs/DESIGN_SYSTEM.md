# The Black Bird Field: design system (Ink)

**Revision:** Ink ("broken ink") · 22 December 2026. It revises Flight (tag `pre-ink-main`), which replaced v8.1 (tag `pre-flight-main`). The decision record is `docs/FLIGHT_REDESIGN.md`. The designs are the Figma file `j6VYtsPmCLp640laZtPtO9`, frames named "Ink …".

The site is a quiet field of paper, one ink, one red and four typefaces (plus Vazirmatn for Persian). Each screen is a short composition: a small label, one large title, a red drawing or the ink field, a few lines of text, a red link, and at the foot "← previous" and "next →".

## 1. Where the code lives

| What | File |
|---|---|
| Tokens: colour, papers, type scale, spacing | `public/css/00-tokens.css` |
| Fonts (`@font-face`, fallbacks named in the tokens) | `public/css/05-fonts.css`, files in `public/fonts/flight/` (WOFF2 only), licences in `public/fonts/licences/`, and `public/fonts/vazirmatn/` |
| Reset, header, nav, mobile menu, footer navigation, kicker, display title, red link, red mark, the generic `.screen` | `public/css/10-base.css` |
| Broken ink: shared drawing and field styles, arrival, view transitions | `public/css/15-ink.css` |
| Home / Works, work pages, reading screens | `20-field.css`, `30-work.css`, `40-reading.css` |
| The frozen Ten Research Poems edition and Taroko study (their pre-Flight look, `--ed-*` variables) | `45-edition.css` |
| Practice, About, Contact, 404, the quieter "record" section | `50-pages.css` |
| Drawings (seeded Python, no image model): the field (`field.py`) and the red drawings (`works_a.py`, `works_b.py`) | `src/flight/ink/` |
| Drawings for the editor preview, rewritten by each build | `public/admin/drawings.json` |
| Motion state and the pause control | `public/js/05-motion.js` |
| Menu | `public/js/10-menu.js` |
| Drawing response to pointer, focus and touch | `public/js/15-ink.js` |
| Field movement; title lists; "Full image" viewer; Practice and Contact; reading screens | `20-field.js`, `25-titles.js`, `30-viewer.js`, `50-pages.js`, `40-reading.js` |

`src/build.py` concatenates `public/css/*.css` into `dist/site.css` and `public/js/*.js` into `dist/site.js` in filename order. Each JS file is an IIFE.

## 2. Colour

| Token | Value | Use |
|---|---|---|
| `--paper` | `#F3F0E7` | page ground |
| `--ink` | `#1B1C17` | text |
| `--red` | `#A63320` | labels, links, marks, drawings, "next →" |
| `--focus` | `#ef6435` | focus ring (2px, offset 3px), never removed |

A page picks its paper with `document(paper=...)`, which sets `<body data-paper="...">`; `00-tokens.css` maps it to the three variables:

- light screens: `cream` (default), `practice #F2EADC`, `about #F3F0E7`, `contact #F8EBD6`, `research #E3E9DF`, `reading #F7F1D9`
- work pages `w1`…`w8` (work order): `#11110F #14191C #F0DFCF #201F24 #EFF1D5 #E5DCC9 #1F2024 #E4E8E8`. Works 1, 2, 4 and 7 are dark: ink becomes `#F6F2E7`, red becomes `#FF9175`, `color-scheme: dark`. A ninth and later work cycle through the eight.

Nothing else hard-codes a colour. Hairlines are `--rule`, secondary text `--soft`.

## 3. Type

| Role | Family | Used for |
|---|---|---|
| Display | Bodoni Moda 400, roman and italic (optical size pinned at 96) | the title: line 1 roman, line 2 italic, one `<h1>`; menu links alternate |
| Body serif | Cormorant Garamond 500 | introductions and ledes |
| UI | DM Sans 400 / 600 | wordmark, nav, links, footer |
| Mono | IBM Plex Mono 400 | numbers and record keys, kickers (`PRACTICE / 01`) |
| Persian | Vazirmatn (full variable file) | everything with `lang="fa"` |

Fallbacks: Didot / "Bodoni 72" / Georgia; Garamond / Georgia; system sans; `ui-monospace`. All Flight fonts are self-hosted WOFF2 with `font-display: swap`, subset to Basic Latin, Latin-1, general punctuation, typographic quotes and the arrows `← ↑ → ↓ ↗ ↖ ↘ ↙` (`scripts/fetch_flight_fonts.py` fetches, pins and subsets them from the OFL sources and keeps each licence in `public/fonts/licences/`). Titles stay readable with web fonts blocked.

Nothing is set under 13px. Scale (desktop value → narrow value, both `clamp()` so they glide): display 115px → 57px at 390; ledes 29px → 22px; links 21px → 17px; kicker 14px → 13px; wordmark 19px → 15px. Display titles tighten the capital W that Bodoni leaves open (`<span class="kw">`, letter-spacing −0.16em, as in the design files).

## 4. Layout rules

- Side margin 58px (desktop), 22px (≤860px). One breakpoint: 860px.
- Narrow screens are one column. Drawings sit beside or below the title and never cross it. Each drawing has a second, narrow version.
- No fixed heights around text. Screens use `min-height` only, so large text sizes and 200% zoom (which becomes the narrow layout) let the page grow. Labels move into document flow before they could collide. Works from 320px.
- Touch targets are at least 44px. The header nav, footer links, red links and red marks all reserve that.
- Header: wordmark "The Black Bird Field" (links to Home, on every page, Home included) left; nav Field · Writing · Research · Practice · About · Contact right. "Field" is Home itself (the field of works); the Works index page is reached from the work pages' "← Works" footer. The current section is red with `aria-current="page"` (the field pages mark Field; the writing page Writing; the research page Research; Works and 404 mark nothing).
- Narrow: with JS on, `html.js` hides the nav and shows "Menu +", which opens a full-screen `<dialog id="site-menu">` ("Close ×", the six links, "← Field"). With JS off the nav stays visible, wrapped under the wordmark.
- Footer navigation: hairline rule, "← previous" in ink on the left, "next →" in red on the right.

## 5. Parts (`src/flight/base.py`)

`display_title(line1, line2)`; `kicker('PRACTICE', '01')`; `link(url, label)` (internal arrow `→`; external `↗`, opens in a new tab, `rel="noopener noreferrer"`, with a visually hidden "(Opens in a new tab)"); `red_mark(label, url)` (a ringed square plus mono label, class `mark`); `footer_nav(prefix, prev, next)`; `screen(...)` (the generic composition).

`src/flight/ink`: `field_html('home'|'works')`, `drawing_html(slug)`, `has_drawing(slug)`. Slugs: the eight works, `research`, `practice`, `about`, `contact`. A drawing is made of groups with a role (`rest`, `near`, `accent`); only `near` moves. `etch_svg(j)` in `art.py` is now only the fallback for a work without a drawing. The writing page keeps its glass frog (`frog.py`).

- **Field.** Thin broken pen strokes in three depths. No birds, no letters. Quiet areas are kept around the titles, labels and controls.
- **First screen of a work.** The drawing stands alone. No screenshot.
- **See inside.** Real stills, large, each with a title and caption, below the first screen.
- **Title lists.** "All 8 works by title" on Home, "Index" on Works.
- **Labels.** "Pause motion" / "Resume motion", "See inside". Taroko Remixer says "Open the remixer"; the other works "Enter the work". The Home footer carries Writing and Research on the right of the rule; the old "Explore the field of works" link is retired.
- **Arrows.** ↗ leaves the site or opens a tab, → next page, ↓ same page. A download says "(PDF)".
- **Names.** The artist name is upright. Italic is for the second line of the site title and of work titles.

## 6. Accessibility and motion

- Skip link "Skip to content" is the first focusable element; `<main id="main">`.
- Decorative SVG (field, drawings, marks) is `aria-hidden="true"` and complete without JavaScript. Persian passages carry `lang="fa"` and `dir="rtl"`; citations and English labels stay left to right (on the Persian writing page the header, menu and footer keep `lang="en" dir="ltr"`).
- Motion is added only after reading and navigation work: reduced motion respected from first paint, nothing animates in a hidden tab, "Pause motion / Resume motion" is remembered across pages. `<html data-motion="on|paused|reduced">` is the one state every script checks. Letterforms never move and nothing loops. The menu needs no animation.

## 7. What is not carried over

The v8.1 grammar (field/paper/threshold surfaces, signal brown, helvetica/iowan stacks, carousel Home, long-form work pages) is gone from the styles. The frozen edition and study keep their own palette in `45-edition.css` because their markup is byte-frozen.
