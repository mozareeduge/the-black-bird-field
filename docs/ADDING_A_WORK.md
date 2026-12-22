# Adding a work — bounded procedure

A ninth work is an addition, not another portfolio rebuild. It needs its record and images. To look like the other eight it also needs a drawing and a place on the Works field (section 4a).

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

`/works/<slug>/` opens with one screen: a red line `NN / FORM · YEAR`, the big title, the work's red drawing, a short introduction and "Enter the work ↗". There is no screenshot on this screen. Below it come "See inside" (large stills) and then the quieter record (context, reading conditions, identity, citation). A work without `see_inside` shows its three views in the record. The screen's copy lives in the record's `flight` block (the CMS shows it as "Work page copy (Flight)"):

| Key | What it is |
|---|---|
| `form` | The kind of work for the red line, sentence case: "Hypergraph research poem". Shown in capitals; also the structured-data genre. |
| `title_lines` | The big title in one or two lines. Line 1 is set upright, line 2 in italic: `["The Black", "Bird"]`. Keep `title` the full name ("The Black Bird"). Titles with a line of 9 or more letters are set a little smaller. |
| `intro` | The text under the title. Write it as one or two sentences a visitor can read in a few seconds. |
| `description` | Search and sharing description (the `<meta>` description). Usually the same text as `intro`. |
| `still` | The image role used in the structured data, and for sharing until a share image exists (`poster`, `feature_image` or a view role). Keep it ≤ 200 KB. |
| `image_alt` | One sentence describing that image. |
| `before_entry` | Optional. One line above the action: language, time, sound or device, only if it matters before entering. |
| `related` | Optional extra red link beside "Enter the work": `{ "label": "Poems", "url": "/writing/ten-research-poems/" }`. The URL is a site route or an https address. |
| `persian_line` | Optional Persian line shown at the right in Vazirmatn (right to left, `lang="fa"`). |
| `share_alt` | Description of the share image; it must contain the work title. |
| `enter_label` | Optional. Replaces the text "Enter the work". |

Every key is optional. A work without a `flight` block still builds: the page then uses `form`, `title_parts` (or `title`), `summary` and `feature_image`. The scaffold does not write `before_entry`. The scaffold writes a `flight` block with `TODO` values so the build reminds you to author it.

The colour of the page follows the work's `order` (the eight paper colours; a ninth work reuses the first, and so on). The previous/next links at the foot follow the order as well; the last work links back to the field.

The share image is `public/assets/share/<slug>.jpg` (1200 × 630): the title and the drawing on the work's paper. Make it with `python scripts/make_share_images.py <slug>`, look at it, then write `share_alt` to match. Until it exists the page shares its still.

### See inside (optional)

`see_inside` is `{ "intro": "…", "frames": [ … ] }`. Each frame needs `title`, `caption`, `alt` and `image`. Optional: `mobile_image`, `mobile_alt`, `mobile_caption`, `full`, `mobile_full`, `note`, `width`, `place`, `ground`, `reveal` (hidden until asked for). Image values are file names in `public/assets/<asset_slug>/`, for example `see-1-desktop.webp`: lower case, `.webp`. The build fails if a file is missing. Use real captures only, and look at each one before writing its caption.

## 4. Add four responsive image pairs

Default scaffold:

```text
poster-desktop.webp       poster-mobile.webp
view-01-desktop.webp      view-01-mobile.webp
view-02-desktop.webp      view-02-mobile.webp
view-03-desktop.webp      view-03-mobile.webp
```

`feature_image` must name one of the three selected-view roles.

## 4a. Supply the drawing and the place on the field

**Drawing.** Add a generator to `src/flight/ink/works_a.py` or `works_b.py` and register the slug in that file's `DRAWINGS`. It takes `"wide"` or `"touch"`, is deterministic (seeded) and returns a `viewBox` and stroke groups (see the top of `works_a.py`). Give it one `near` group. Base it on the work itself. The build then rewrites `public/admin/drawings.json`; commit that file.

**Without a drawing** the work still builds. Its page shows one of the old Flight etchings, chosen by order, which does not match the other works. Its share card has type only.

**Works field.** The wide Works screen places the labels by position, and there are only eight. A ninth has no position and will sit in the corner over other content. Add `.marks-works li:nth-child(9)` in `public/css/20-field.css`, and its label box to `_WORKS_LABELS` in `src/flight/ink/field.py` so the ink stays clear of it. The title lists add the work by themselves. Check `/works/` by eye. Images must be authentic captures or authored portfolio media for the work, not generated substitutes.

## 5. Build and test

```bash
python src/build.py --check
python -m pytest tests/static -q
python -m pytest tests/browser -q
```

The generator updates the Works index, `/works/<slug>/`, metadata, sitemap, and the previous/next links of its neighbours. Home keeps its four fixed red marks however many works exist. The "All N works by title" count updates itself.

## 6. Curatorial review only where the new work genuinely changes a claim

`Practice` is not algorithmically rewritten. Review its prose only if the new work changes the portfolio’s actual practice-level proposition. This is editorial judgment, not a technical dependency.


## Count scaling and current proof

The source/build/test path is count-agnostic. Current identity tests protect the original five as the stable prefix rather than asserting that the portfolio must contain exactly five works. Browser routes, sitemap expectations, Home preview mapping, motion counts and generated work-count language derive from the manifests.

A disposable test now builds **12 works from manifests without editing shared renderer/CSS/JS code**. This proves technical addition, not a finished design (the drawing and Works-field position in section 4a are still needed) or indefinite curatorial fitness: once the Home work index becomes visually dense (roughly beyond one comfortable viewport), review its presentation as a design decision rather than hiding works or hard-coding a new limit. The Works page and individual project generation themselves remain linear.

## Acceptance

A work is complete when its identity is source-verified, every manifest field is authored, all required images exist, automated checks pass, and its desktop/mobile page has been visually reviewed. Never compensate for an incomplete work record by hard-coding the work elsewhere.

## Visual guard

Nothing under 13px. No screenshot on the first screen. No generated artwork. A work needs no motion loop: no page plays video now (`docs/MOTION_MEDIA.md`).
