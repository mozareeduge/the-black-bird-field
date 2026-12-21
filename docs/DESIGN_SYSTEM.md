# The Black Bird Field: design system (Flight)

**Revision:** Flight · December 2026. Replaces v8.1 (kept in git history: tag `pre-flight-main`). The decision record is `docs/FLIGHT_REDESIGN.md`; the owner's copy and screen plan is `Website-plan-and-copy.md`; the designs are the Figma file `j6VYtsPmCLp640laZtPtO9` ("Flight · Desktop", "Flight · Mobile").

Flight is a quiet field of paper, one ink, one red and four typefaces. Each screen is a short composition: a small mono label, one large two-line title, a few lines of text, a red link, and at the foot "← previous" and "next →".

## 1. Where the code lives

| What | File |
|---|---|
| Tokens: colour, papers, type scale, spacing | `public/css/00-tokens.css` |
| Fonts (`@font-face`, fallbacks named in the tokens) | `public/css/05-fonts.css`, files in `public/fonts/flight/` (WOFF2 only), licences in `public/fonts/licences/`, and `public/fonts/vazirmatn/` |
| Reset, header, nav, mobile menu, footer navigation, kicker, display title, red link, red mark, etchings, the generic `.screen` | `public/css/10-base.css` |
| Home / Works, work pages, reading screens | `20-field.css`, `30-work.css`, `40-reading.css` |
| The frozen Ten Research Poems edition and Taroko study (their pre-Flight look, `--ed-*` variables) | `45-edition.css` |
| Practice, About, Contact, 404, the quieter "record" section | `50-pages.css` |
| Menu behaviour | `public/js/10-menu.js` (field and reading scripts: `20-field.js`, `40-reading.js`) |

`src/build.py` concatenates `public/css/*.css` into `dist/site.css` and `public/js/*.js` into `dist/site.js` in filename order. Each JS file is an IIFE.

## 2. Colour

| Token | Value | Use |
|---|---|---|
| `--paper` | `#F3F0E7` | page ground |
| `--ink` | `#1B1C17` | text |
| `--red` | `#A63320` | labels, links, marks, etchings, "next →" |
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
| Mono | IBM Plex Mono 400 | kickers (`PRACTICE / 01`), red-mark labels |
| Persian | Vazirmatn (full variable file) | everything with `lang="fa"` |

Fallbacks: Didot / "Bodoni 72" / Georgia; Garamond / Georgia; system sans; `ui-monospace`. All Flight fonts are self-hosted WOFF2 with `font-display: swap`, subset to Basic Latin, Latin-1, general punctuation, typographic quotes and the arrows `← ↑ → ↓ ↗ ↖ ↘ ↙` (`scripts/fetch_flight_fonts.py` fetches, pins and subsets them from the OFL sources and keeps each licence in `public/fonts/licences/`). Titles stay readable with web fonts blocked.

Scale (desktop value → narrow value, both `clamp()` so they glide): display 115px → 57px at 390; ledes 29px → 22px; links 21px → 17px; kicker 14px → 12px; wordmark 19px → 15px. Display titles tighten the capital W that Bodoni leaves open (`<span class="kw">`, letter-spacing −0.16em, as in the design files).

## 4. Layout rules

- Side margin 58px (desktop), 22px (≤860px). One breakpoint: 860px.
- Narrow screens are one column. Etchings sit beside or below the title, small and right-aligned; they never cross it.
- No fixed heights around text. Screens use `min-height` only, so large text sizes and 200% zoom (which becomes the narrow layout) let the page grow. Labels move into document flow before they could collide. Works from 320px.
- Touch targets are at least 44px. The header nav, footer links, red links and red marks all reserve that.
- Header: wordmark "The Black Bird Field" (links to Home, on every page, Home included) left; nav Works · Writing · Research · Practice · About · Contact right. The current section is red with `aria-current="page"` (works pages mark Works; the writing page Writing; the research page Research; Home and 404 mark nothing).
- Narrow: with JS on, `html.js` hides the nav and shows "Menu +", which opens a full-screen `<dialog id="site-menu">` ("Close ×", the six links, "← Field"). With JS off the nav stays visible, wrapped under the wordmark.
- Footer navigation: hairline rule, "← previous" in ink on the left, "next →" in red on the right.

## 5. Parts (`src/flight/base.py`)

`display_title(line1, line2)`; `kicker('PRACTICE', '01')`; `link(url, label)` (internal arrow `→`; external `↗`, opens in a new tab, `rel="noopener noreferrer"`, with a visually hidden "(Opens in a new tab)"); `red_mark(label, url)` (a ringed square plus mono label, class `mark`); `footer_nav(prefix, prev, next)`; `screen(...)` (the generic composition); `etch_svg(j)` in `art.py` (nine thin red etchings, decorative, `aria-hidden`).

## 6. Accessibility and motion

- Skip link "Skip to content" is the first focusable element; `<main id="main">`.
- Decorative SVG (flock, etchings, marks) is `aria-hidden="true"`. Persian passages carry `lang="fa"` and `dir="rtl"`; citations and English labels stay left to right (on the Persian writing page the header, menu and footer keep `lang="en" dir="ltr"`).
- Motion is added only after reading and navigation work: reduced motion respected from first paint, nothing animates in a hidden tab, the field has a "Pause birds / Resume birds" control. The menu needs no animation.

## 7. What Flight does not carry over

The v8.1 grammar (field/paper/threshold surfaces, signal brown, helvetica/iowan stacks, carousel Home, long-form work pages) is gone from the styles. The frozen edition and study keep their own palette in `45-edition.css` because their markup is byte-frozen.
