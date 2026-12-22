# Portfolio editor

## What is ready

`/admin/` hosts Sveltia CMS 0.221.1 (MIT licensed) from a pinned CDN URL. It edits the existing `content/site.json` and the current `content/works/*.json` records. The Asset Library points to `public/assets/`, including each work's image folder. The Python build copies the admin page into `dist/`; the existing GitHub Actions workflow still tests and deploys `dist/`.

The form uses plain text fields because the site renders authored text literally, without Markdown processing. Reading conditions, selected views, and About facts use labeled records, so the editor can show each part separately. The work slug, asset folder, site address, and generated image role conventions are read only in the form. `protected_artifacts.json` is outside the CMS.

## Publication status and use

GitHub Actions is blocked on this account (billing/spending-limit error before any step), so the site is served from the `gh-pages` branch and published **from this computer** by `scripts/publish.py`. It pulls CMS saves from `main`, converts uploaded images into the required WebP pairs, builds, runs the static tests, and only then updates `gh-pages`. A failing build publishes nothing; the live site keeps its last good version. Windows Task Scheduler runs it every 10 minutes (task `TBBF Publish`) while the computer is on; `Publish now.bat` on the Desktop runs it immediately. The last result is in `publish-status.txt`, the history in `publish.log`. The `gh-pages` worktree lives at `../the-black-bird-field-live`. Do not switch Pages to `main` / root; that contains source, not the built site. If Actions is restored later, switch Pages back to workflow deployment and disable the scheduled task.

Image uploads: upload any JPG/PNG/WebP into the work's folder in the Asset Library and type its name (without extension, e.g. `my-photo` for `My Photo.jpg`) as the view's image role. The publisher crops it to the desktop (1600×1000) and mobile (750×1334) WebP pair and normalizes a role typed as a filename or path.

Visit the editor, choose **Sign In with GitHub**, and sign in as `mozare` with the editor password. That page (`/admin/login/`) decrypts a GitHub token stored in `public/admin/login/vault.json` (AES-GCM, PBKDF2 1.2M rounds); change the token or password with `Set editor login.bat` on the Desktop or `python scripts/set_login.py --user mozare`. Alternatively choose **Sign In Using Access Token**. Use the GitHub token flow shown by Sveltia for an account with write access to `mozareeduge/the-black-bird-field`. Keep the token in the browser only; never put it in a repository file. Saves appear on the live site within about 10 minutes (or immediately after `Publish now.bat`).

For local editing, run `python src/build.py --check`, then `python -m http.server 8000 --directory dist`. Open `http://localhost:8000/admin/` in Chrome or Edge and choose **Work with Local Repository**. Select the `the-black-bird-field` repository folder. After saving locally, run the build and tests, then commit and push through Git. Local mode needs no token.

## Preview

The editor's Preview pane draws the real page: the site's own `site.css` and the markup the build publishes, inside a real 1440×900, 1024×768, or 390×844 screen scaled to fit the pane. Choose the page (a work entry can also show Home and the Works list) and the screen size at the top of the pane. **Taller view** fills the pane with more of the page, but sections sized to the screen height, such as the Home hero, then look taller than on a real screen. Links in the preview do not navigate, and motion media shows its still frame. An image uploaded but not yet converted to WebP shows from the upload itself.

`public/admin/preview-render.js` is a JavaScript twin of `src/renderers.py`. When a renderer changes, change the same function in the twin; `tests/static/test_preview_parity.py` compares both outputs for every page and fails the publish if they differ. Pages the editor has not opened are drawn from `admin/preview-data.json`, which the build writes from the published content.

## Media and new works

The Asset Library can browse work subfolders and upload images. A work image role needs two WebP files, `<role>-desktop.webp` and `<role>-mobile.webp`, in `public/assets/<asset_slug>/`. For example, `view-midpoint-desktop.webp` and `view-midpoint-mobile.webp`. The form's `feature_image` and view `role` fields hold the role name only; uploading one image or a JPG under a different name will not satisfy the build. Keep both responsive variants and meaningful alt text. Motion files have their own size and provenance rules in `docs/MOTION_MEDIA.md`.

Creating and deleting work entries is disabled in the browser editor because a partial new entry would make the production build fail. Use `scripts/add_work.py` and `docs/ADDING_A_WORK.md` to prepare a complete new work with its paired media before adding it to `main`. Once present, its copy is editable in the CMS.

The editor commits directly to `main` after token sign-in. Save finished edits only. The local publisher rebuilds and publishes a valid change; an invalid one is reported in `publish-status.txt` and the live site keeps the last good version. The admin page is publicly reachable, while writing requires repository access. `noindex` controls search indexing, not access.

## Page copy (site.json -> `flight`)

The editor's "Shared copy and pages" file has a **Flight design copy** group: the interface strings (skip link, menu, "Opens in a new tab", the "Index" button on Works, motion toggle, recovery messages) and one entry per screen (Home, Works, Practice, About, Contact, Missing page, Writing page, Research page). Each screen holds its search and sharing description, the share-image description, and where it applies the title lines (one or two), the small label (e.g. PRACTICE / 01), the introduction and the red link and footer links. Links are `https://` addresses or site routes such as `/works/` (a route may also be `/`). Page titles are not edited: they are built as "<Page> · The Black Bird Field" (Home: "The Black Bird Field · Mozare").

The motion toggle fields keep their old key names (`pause_birds`, `resume_birds`) so saves stay valid; the text is "Pause motion" / "Resume motion". Share images are not remade by the editor: after a title or drawing changes, run `python scripts/make_share_images.py` and check each image description.

Work records can also have `before_entry` (one line above the action) and `see_inside` (the large images below the first screen; fields in `docs/ADDING_A_WORK.md`). For a new See inside image, upload `see-4.jpg` to the work's folder; the publisher makes `see-4-desktop.webp` and `see-4-mobile.webp`, cropped to 1600×1000 and 750×1334. Type the full file name in the form. Wait for the publisher to convert it before naming it, and check the crop.

Work, writing and research records may also carry a `flight` block (added by the work and reading screens); the existing fields are unchanged, and a record without a `flight` block still builds. The Ten Research Poems `text` is never edited in the editor.

The editor's Preview draws pages with the markup of `public/admin/preview-render.js` and the live `site.css`. Work pages preview in the current design, with drawings read from `public/admin/drawings.json` (written by the build). Home, Works, Practice, About and Contact previews still draw the pre-Flight layouts; the published pages use the saved copy in the current design.
