# Flight — redesign decision record (December 2026)

Flight replaces the v08.1 design of theblackbirdfield.com. Spec: the owner's plan
`Codex/2026-12-21/the-black-bird-field-desktop-and/outputs/Website-plan-and-copy.md`;
design: Figma file `j6VYtsPmCLp640laZtPtO9`, frames "Flight / Desktop / …" (1440×940) and
"Flight / Touch / …" (390×844); motion reference: `Flight.html` from the same folder.

## How the comparison was made

- The live site (10 routes at 1440 and 390 px), the Flight prototype and all 46 Figma frames were captured
  and compared against the plan. Before-screenshots: `docs/flight-launch/before/`.
- The OpenCode in-app browser was not attached to this session, so every browser check uses local headless
  Chromium (Playwright, the same engine the repo's `tests/browser` use).
- Found on the way: Power Outage and DeadSearch were already added as works 07 and 08 (commits 029b4d4,
  8f2bc67), with authentic captures and motion loops. They carry over; they are not re-added.

## Carries over unchanged

- **Content and the editor.** `content/*.json` stays the single source; `/admin/` (CMS, preview, config)
  keeps working. Flight copy is added as new optional keys (`flight` blocks), so existing fields and the
  editor's saves stay valid. The login vault `public/admin/login/vault.json` is not touched.
- **Protected artifacts.** `content/protected_artifacts.json` (Grave-Machine runtime at
  `/works/grave-machine/run/`, the academic CV) — byte-identical, checked by build and tests.
- **The complete Ten Research Poems edition and the Taroko Gorge Ecosystem study.** Their rendered `<main>`
  content from before Flight is frozen in `tests/static/fixtures/pre_flight_*.main.html`; Flight places the
  new introduction above it and a test asserts the old content appears byte-for-byte below it.
- **URLs and anchors.** All 15 canonical paths; `#poem-1`…`#poem-10`, `#sources`, `#english`,
  `#colophon` (and every other existing ID); legacy `.html` redirect stubs; `sitemap.xml`; `robots.txt`;
  favicons; `CNAME`.
- **Stills and motion loops.** Existing site images only. No artwork image is generated or invented.
  Share images (1200×630) are crops of existing stills.

## What Flight changes

- Templates, CSS and JS are rebuilt (tokens, Bodoni Moda / Cormorant Garamond / DM Sans / IBM Plex Mono,
  self-hosted and subset; Vazirmatn kept full).
- Shared header: wordmark "The Black Bird Field" on every page + Works · Writing · Research · Practice ·
  About · Contact; current section in red with `aria-current="page"`.
- Mobile menu: "Menu +" opens a dialog ("Close ×", "← Field"), traps focus, Escape closes, focus returns.
- Home field and Works field: drifting flock (decorative, `aria-hidden`), still red marks for the titles,
  a static text index ("Browse works by title") that works with JS off, a pause control
  ("Pause birds / Resume birds"), reduced motion from first paint, no animation in hidden tabs.
- Work pages: kicker, title, introduction, still, "Enter the work ↗", related link, ← Works / next work
  (DeadSearch → Field). The earlier long-form record (context, views, edition/citation) stays below the
  Flight screen so editor fields keep meaning.
- Practice, About, Contact, 404: Flight screens with the plan's copy; About keeps the CV download; Contact
  puts the email first.
- Writing: Glass Frog introduction, Reading view, Source citation dialog, Contents (`#contents`) above the
  untouched edition. Research: introduction, Archive note (`#hosting`), Method (`#method`) above the
  untouched study.

## What is new

- `/writing/` → `/writing/ten-research-poems/` and `/research/` → `/research/taroko-gorge-ecosystem/`.
  GitHub Pages cannot send a real 301, so these are canonical + refresh redirect stubs (as the legacy
  `.html` stubs already are).
- `404.html` — GitHub Pages serves it with HTTP status 404 for any unknown path; exits "← Field" and
  "All works →".
- Structured data: `Person` (Mohammad Zare, alternate name Mozare, GitHub + LinkedIn) on Home and About;
  `CreativeWork` (year, medium, live URL) on each work page; the existing `Book` data on the edition stays.
- Share images per route (1200×630), page titles "<Page> · The Black Bird Field", Home
  "The Black Bird Field · Mozare", descriptions from the plan.

## Owner follow-ups (not blocking launch)

- Grave-Machine: a Persian capture is still needed. "See inside" shows English only.
- Editor preview: work pages preview in the current design. Home, Works, Practice, About and Contact previews still draw the pre-Flight layouts.
- Settled by Ink: the almost black Grave-Machine still, the stills cut at the left edge (Winter Road, The Black Bird) and the white mark on the Power Outage phone still no longer lead their pages. "See inside" shows readable frames.
- Settled: at 390 px the Persian title "قورباغه‌ی شیشه‌ای" sits below the frog, not over its legs (checked 22 December 2026).
- Archive counts — checked 22 Dec 2026 against Taroko-Gorge-Ecosystem v2.0.0: `inventory.csv` has 55
  downloaded pages, 47 of them on nickm.com; the README states 48 reconciled work entities. All three match
  the site copy. Recheck if the dataset version changes.

**Tab icon, 22 December 2026.** The animated icon is drawn at 64 px, so its frames are now 64 px WebP (93 KB) instead of 192 px PNG (5.9 MB). The original `public/favicon/favicon-sprite.png` is in the tag `pre-ink-main`.

## Archive of the former version and rollback

The former version is kept, not deleted:

| What | Name | Commit |
|---|---|---|
| Source before Flight | tag `pre-flight-main`, branch `archive/pre-flight` | 8f2bc67 |
| Live site before Flight | tag `pre-flight-live` | 3c441c3 (gh-pages) |

Rollback (no history rewriting, no force push). From the repo root:

```powershell
# 1. Put the old live site back immediately (gh-pages worktree)
git -C ../the-black-bird-field-live read-tree -u --reset pre-flight-live
git -C ../the-black-bird-field-live commit -m "Roll back live site to pre-flight"
git -C ../the-black-bird-field-live push origin gh-pages

# 2. Put the old source back on main so the next publish does not re-deploy Flight
git read-tree -u --reset pre-flight-main
git commit -m "Roll back source to pre-flight"
git push origin main
```

Note: step 2 also reverts editor (CMS) saves made after the Flight launch; re-apply them from history if any.

## Broken ink, 22 December 2026

A revision of Flight. It keeps the papers, the asymmetry, the large Bodoni titles, the small red destinations, the URLs and all content rules. It changes the drawings, the first screen of work pages, the title lists and the reading order. The designs are the frames named "Ink …" in the same Figma file.

### What changed, and why

| Change | Why |
|---|---|
| The flock became broken ink: thin pen strokes in three depths, no birds | Once the eye reads a flock it stops looking at the marks. |
| Etchings became one red drawing per work and page, from `src/flight/ink/` | The old shapes read as decoration. Each drawing now belongs to its subject. |
| Work pages open with the drawing alone; stills moved to "See inside", large | The page showed the work before the visitor could feel it, and the image arrived late over the etching. |
| "All 8 works by title" and "Index", with a list that closes properly | Finding a title should not depend on reading the field. |
| Clearer labels: "Explore the field of works", "Pause motion", "Open the remixer", "(PDF)" | Each label says what it does. |
| Larger text, nothing under 13px; IBM Plex Mono only for numbers and keys | Easier reading. |
| About says "Mozare" with "Mohammad Zare · poet and researcher"; Contact puts the email under the title, then "Copy email" | One voice for the name; the address is easy to take. |
| Motion only in the near strokes, with one remembered pause | Motion answers the reader and never loops. |
| New share images with the drawings | The old ones showed the flock and etchings. |

New files: `public/css/15-ink.css`, `public/js/05-motion.js`, `15-ink.js`, `25-titles.js`, `30-viewer.js`, `50-pages.js`, `src/flight/ink/`, `public/admin/drawings.json`, the `see-*` images and the `see_inside` blocks.

### Rollback to Flight

| What | Name | Commit |
|---|---|---|
| Source before Ink | tag `pre-ink-main` | d27a51d |
| Live site before Ink | tag `pre-ink-live` | c62596c (gh-pages) |

The tags are created at publishing. From the repo root (no history rewriting, no force push):

```powershell
# 1. Put the old live site back immediately (gh-pages worktree)
git -C ../the-black-bird-field-live read-tree -u --reset pre-ink-live
git -C ../the-black-bird-field-live commit -m "Roll back live site to pre-ink"
git -C ../the-black-bird-field-live push origin gh-pages

# 2. Put the old source back on main so the next publish does not re-deploy Ink
git read-tree -u --reset pre-ink-main
git commit -m "Roll back source to pre-ink"
git push origin main
```

Note: step 2 also reverts editor (CMS) saves made after the Ink launch; re-apply them from history if any.
