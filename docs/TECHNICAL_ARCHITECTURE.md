# Technical architecture - The Black Bird Field (Ink)

## Runtime shape

The portfolio is a generated static site. There is no application backend, database, login, analytics dependency, or client-side semantic data store.

```text
content/site.json + content/works/*.json + content/{research,writing}/*.json
                         |
                   src/content.py            (load + validate)
                         |
   src/flight/{base,pages,field,work,reading,frog,art}.py + ink/     src/renderers.py
   (Flight screens, header, menu, footer)               (frozen edition/study markup only)
                         |
                    src/build.py  <-  public/css/*.css, public/js/*.js, public/fonts/**
                         |
                       dist/        (TBBF_DIST overrides the folder)
                         |
                   GitHub Pages
```

`dist/` is generated output, never a second semantic implementation.

## Source authority

- Shared visitor copy, identity and site links: `content/site.json`.
- One work = one manifest: `content/works/<slug>.json`.
- Work schema: `content/work.schema.json`.
- Flight screen copy (UI strings, descriptions, Practice/About/Contact/404 text): `content/site.json` -> `flight`. Per-work and reading copy: the `flight` block of the work, writing or research record.
- Drawings: seeded Python generators in `src/flight/ink/` (no image model), inlined as SVG at build time.
- HTML structure and route derivation: `src/flight/*.py` + `src/build.py`. `src/renderers.py` keeps only the helpers and the frozen Ten Research Poems edition and Taroko study renderers, whose output must not change (`tests/static/fixtures/pre_flight_*.main.html`).
- Visual system and responsive transformations: `public/css/NN-*.css`, concatenated in filename order into `dist/site.css` (see `docs/DESIGN_SYSTEM.md`).
- Menu, field and reading behaviour: `public/js/NN-*.js` (each an IIFE), concatenated into `dist/site.js`.
- Fonts: `public/fonts/flight/` (subset OFL WOFF2, made by `scripts/fetch_flight_fonts.py`; licences in `public/fonts/licences/`) and `public/fonts/vazirmatn/`; copied to `dist/fonts/`.
- Still/video source media: `public/assets/<asset_slug>/`.
- Protected inherited runtime/CV identities: `content/protected_artifacts.json`.

## Canonical public surface

Canonical pages are `/`, `/works/`, one `/works/<slug>/` page per work, `/practice/`, `/about/`, `/contact/`, and one `/research/<slug>/` page per `content/research/<slug>.json`. Research pages are not works (no images, modes or order): they hold cleared text as data (inline Markdown `*em*`, `**strong**`, `` `code` ``, `[text](url)` only), render in the About layout (`page-mast` + `about-layout`, record in `about-facts`), and are edited in the repository, not the CMS. Work `context.links` and About `facts[].url` accept site routes such as `/research/<slug>/`, rendered as relative links in the same tab. Root `.html` compatibility outputs are redirects only and remain out of the canonical sitemap.

Writing editions live at `/writing/<slug>/`, one per `content/writing/<slug>.json`. They are complete literary texts published on the site (first: *Ten Research Poems* / ده شعر پژوهشی, Persian, 2025–2026), not works: they are not counted, listed on Works, or given images/modes. The page is `<html lang="fa" dir="rtl">`; the English site chrome and the English note carry `dir="ltr" lang="en"`. The `text` key is produced only by `scripts/extract_ten_research_poems.py` from the author's docx (`--check` verifies it); `tests/static/test_writing.py` asserts the rendered edition text equals the stored text and, when the docx and python-docx are present, the docx paragraph by paragraph (ZWNJ included). The edition PDF lives in `public/documents/` and the build refuses to ship it if its SHA-256 differs from the JSON. Persian type is Vazirmatn v33.003 (SIL OFL 1.1), self-hosted in `public/fonts/vazirmatn/` with its licence. The page carries schema.org `Book` JSON-LD (a data block, permitted by the CSP). Editions are edited in the repository, not the CMS. Practice `modules[].links` (optional) accept the same site routes as work `context.links`.

The Grave-Machine live runtime and academic CV are protected current-production artifacts. Migration preserves their source bytes exactly; the portfolio build copies them to their declared output paths during strict production build.

## Motion architecture

No page plays video. Motion is in the inline ink drawings only: one arrival, a small response of the near strokes to pointer, focus or touch, and a short page crossfade. `public/js/05-motion.js` keeps one state, `<html data-motion="on|paused|reduced">`, with the pause remembered in `localStorage`. `15-ink.js` and `20-field.js` follow it; nothing loops. The `motion` blocks and loop files remain in the records and the build still checks them (`docs/MOTION_MEDIA.md`).

## Extension rule

Adding a future work is normally:

1. one new work manifest with unique slug/order;
2. required responsive still assets;
3. a drawing in `src/flight/ink/` and a label position on the Works field (`docs/ADDING_A_WORK.md`, 4a);
4. optional `see_inside` images;
5. build/tests.

Shared layout, existing manifests and design tokens do not change merely because work count changes. `tests/static/test_add_work_scaling.py` guards this property.

## Release / rollback

Repository replacement is applied to a clean clone of audited production through `scripts/apply_to_current_repo.py`. It verifies exact target HEAD, origin and protected bytes before and after copying replacement-owned surfaces. It does not commit, push, create a PR, merge or deploy.

Old production is archived by exact annotated Git tag, not by keeping a duplicate old site tree inside the new public product. Rollback remains normal Git history/revert/tag checkout; force rewriting history is prohibited.

## Work-count scaling

Work count is derived from manifests across Home, Works, project routes, sitemap, metadata/count copy, browser QA routes and motion checks. A 12-work disposable build guards against hidden five-work assumptions. Visual curation of a very long Home index remains an experience decision, not a data/build limitation.

## Flight build (what `src/build.py` does)

- `DIST` is the environment variable `TBBF_DIST` when set, else `dist/`. Tests and parallel agents build into their own folder.
- Every `render_*` in `src/flight/` returns `(output_path, html)`; `build.py` writes them. Pages: Home, Works, one per work, Practice, About, Contact, `404.html`, the research and writing pages. `src/flight/base.py` owns the document shell (CSP meta, canonical, Open Graph and Twitter tags including `og:image:alt`, JSON-LD, `data-paper`), the header with the mobile menu dialog, the footer navigation, links, red marks, the display title and the generic `.screen`; `ink.field_html` draws the Home and Works field and `ink.drawing_html(slug)` each work and page drawing; `frog.py` the writing page's glass frog. `art.py` (the old etchings) is only the fallback for a work without a drawing.
- The build rewrites `public/admin/drawings.json` for the editor preview.
- Share images are made separately by `scripts/make_share_images.py` and committed in `public/assets/share/`.
- Titles are `<Page> · The Black Bird Field`; Home is `The Black Bird Field · Mozare`. Descriptions come from the `flight` copy.
- Redirects: `/writing/` and `/research/` are noindex refresh stubs pointing at their only title (GitHub Pages cannot send a 301); the legacy `.html` stubs stay. None is in `sitemap.xml`, which lists the 15 canonical paths.
- `404.html` is served by GitHub Pages with status 404 for any unknown path, at any depth, so every link, stylesheet, script and font in it is root-absolute.
- Fonts are copied unconditionally; protected artifacts (Grave-Machine runtime, CV) and the writing PDF are copied and checksum-verified as before.
- No inline script, style or handler anywhere (CSP `script-src 'self'; style-src 'self'`); JSON-LD blocks are data. Pages are navigable with JavaScript off: the header nav stays visible until `html.js` swaps it for the Menu button.
