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

- Grave-Machine still is almost entirely black; replace with a frame showing the poem and the record.
- Winter Road and The Black Bird stills cut text at the left edge; recapture with a margin.
- Power Outage still has a small white mark at its left edge on mobile.
- Editor preview: work pages preview in the Flight design (checked byte-for-byte against the build). Home, Works
  list, Practice, About and Contact previews still draw the former design; the published pages are Flight.
- Writing at 390 px: the Persian title "قورباغه‌ی شیشه‌ای" sits over the frog etching's legs; check against the
  Figma touch frame.
- Archive counts — checked 22 Dec 2026 against Taroko-Gorge-Ecosystem v2.0.0: `inventory.csv` has 55
  downloaded pages, 47 of them on nickm.com; the README states 48 reconciled work entities. All three match
  the Flight copy. Recheck if the dataset version changes.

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
