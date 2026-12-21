# Adding a work — bounded procedure

The architecture is intentionally designed so a sixth work is an addition, not another portfolio rebuild.

## 1. Verify the work first

Before writing portfolio copy, read the work's canonical repository/release record. Record the exact public title, release/build identity, live URL, repository URL, language, encounter mode, and citation. Do not infer a version number from a development branch.

## 2. Scaffold one record

```bash
python scripts/add_work.py \
  --slug new-work \
  --title "New Work" \
  --form "A …" \
  --mode "Read"
```

Optional: `--year 2027`. The command creates only `content/works/new-work.json` and `public/assets/new-work/`, using the next contiguous order number.

## 3. Author the manifest

Replace every `TODO`. The record owns the work’s portfolio title, form, summary, Home responsibility phrase, project metadata, live/source URLs, release/build identity, project lead, three reading conditions, three selected views, context, language/encounter, and citation.

Do **not** edit Home, Works, footer, sitemap, route registries, repeated work counts, or a separate project HTML file. They are generated.

### The Flight block (the work page's first screen)

`/works/<slug>/` opens with one screen: a red line `NN / FORM · YEAR`, the big title, the image (a link to the live work), a short introduction and "Enter the work ↗". Everything else in the record (context, reading conditions, three views, identity, citation) is shown quieter below it. The screen's copy lives in the record's `flight` block (the CMS shows it as "Work page copy (Flight)"):

| Key | What it is |
|---|---|
| `form` | The kind of work for the red line, sentence case: "Hypergraph research poem". Shown in capitals; also the structured-data genre. |
| `title_lines` | The big title in one or two lines. Line 1 is set upright, line 2 in italic: `["The Black", "Bird"]`. Keep `title` the full name ("The Black Bird"). Titles with a line of 9 or more letters are set a little smaller. |
| `intro` | The text under the title. Write it as one or two sentences a visitor can read in a few seconds. |
| `description` | Search and sharing description (the `<meta>` description). Usually the same text as `intro`. |
| `still` | The image role shown on the screen (`poster`, or one of the three view roles). Pick the frame that shows the work best. It is read at its desktop size on every screen width (keep it ≤ 200 KB). |
| `image_alt` | One sentence describing that image for screen readers. The image is a link, so its spoken name is "Enter <title>" followed by this sentence. |
| `related` | Optional extra red link beside "Enter the work": `{ "label": "Poems", "url": "/writing/ten-research-poems/" }`. The URL is a site route or an https address. |
| `persian_line` | Optional Persian line shown at the right in Vazirmatn (right to left, `lang="fa"`). |
| `share_alt` | Description of the share image; it must contain the work title. |
| `enter_label` | Optional. Replaces the text "Enter the work". |

Every key is optional. A work without a `flight` block still builds: the page then uses `form`, `title_parts` (or `title`), `summary` and `feature_image`. The scaffold writes a `flight` block with `TODO` values so the build reminds you to author it.

The colour of the page follows the work's `order` (the eight paper colours; a ninth work reuses the first, and so on). The etching beside the title follows the order too. The previous/next links at the foot follow the order as well; the last work links back to the field.

The share image is `public/assets/share/<slug>.jpg` (1200 × 630). Until it exists the page shares its still.

## 4. Add four responsive image pairs

Default scaffold:

```text
poster-desktop.webp       poster-mobile.webp
view-01-desktop.webp      view-01-mobile.webp
view-02-desktop.webp      view-02-mobile.webp
view-03-desktop.webp      view-03-mobile.webp
```

`feature_image` must name one of the three selected-view roles. Images must be authentic captures or authored portfolio media for the work, not generated substitutes.

## 5. Build and test

```bash
python src/build.py --check
python -m pytest tests/static -q
python -m pytest tests/browser -q
```

The generator updates the Works index, `/works/<slug>/`, metadata, sitemap, and the previous/next links of its neighbours. Home keeps its four fixed red marks however many works exist.

## 6. Curatorial review only where the new work genuinely changes a claim

`Practice` is not algorithmically rewritten. Review its prose only if the new work changes the portfolio’s actual practice-level proposition. This is editorial judgment, not a technical dependency.


## Count scaling and current proof

The source/build/test path is count-agnostic. Current identity tests protect the original five as the stable prefix rather than asserting that the portfolio must contain exactly five works. Browser routes, sitemap expectations, Home preview mapping, motion counts and generated work-count language derive from the manifests.

A disposable test now builds **12 works from manifests without editing shared renderer/CSS/JS code**. This proves technical addition, not indefinite curatorial fitness: once the Home work index becomes visually dense (roughly beyond one comfortable viewport), review its presentation as a design decision rather than hiding works or hard-coding a new limit. The Works page and individual project generation themselves remain linear.

## Acceptance

A work is complete when its identity is source-verified, every manifest field is authored, all required images exist, automated checks pass, and its desktop/mobile page has been visually reviewed. Never compensate for an incomplete work record by hard-coding the work elsewhere.

## v08.1 visual-system guard

A new work must not introduce a smaller apparatus tier. Use the shared 12px semantic / 11px tight microtype system. Motion is optional: add it only when a still materially misrepresents the work's temporal identity. Do not add motion to documentary/index surfaces merely for consistency.
