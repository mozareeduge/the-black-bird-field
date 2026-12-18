# The Black Bird Field

Portfolio site for eight browser-native works by Mohammad Zare (Mozare).

**Works:** The Black Bird · Winter Road · UNHAPPY Scenario · Grave-Machine · TAROKO REMIXER · Hamlet Pop-Upper · Power Outage · DeadSearch

## Local development

```bash
python src/build.py          # builds to dist/
python src/build.py --check  # build + checksum verification
python -m http.server 8080 --directory dist   # local preview
```

See [docs/CMS.md](docs/CMS.md) for the portfolio editor and media workflow.

## Testing

```bash
python -m pytest tests/static/   # static checks (no browser)
python -m pytest tests/browser/  # Playwright browser tests
```

Playwright uses the pre-installed Chromium binary at `/opt/pw-browsers/chromium`.

## Structure

```
content/      semantic site/work data (site.json, works/*.json)
src/          build script, content loading/validation, renderers
public/       immutable inputs (CSS, JS, images, documents, Grave runtime)
dist/         generated output — not committed
tests/        static + browser test suites
scripts/      work-scaffolding and migration utilities
.github/      CI workflows
docs/         design system, architecture, deployment and domain notes
```

## Repository map

| Work or layer | Repository | Status |
|---|---|---|
| Portfolio | `mozareeduge/the-black-bird-field` | Canonical host and documentation layer |
| The Black Bird | `mozareeduge/the-black-bird` | Canonical public source archive |
| The Black Bird development lab | `mozareeduge/black-bird-lab` | Development and experiment history |
| Winter Road | `mozareeduge/winter-road` | Canonical public source archive |
| UNHAPPY Scenario | `mozareeduge/UNHAPPY-scenario` | Canonical public source archive |
| Grave-Machine | `mozareeduge/grave-machine` | Canonical public source archive; live runtime remains in the portfolio |
| TAROKO REMIXER | `mozareeduge/taroko-remixer` | Canonical public source archive; v1.0.4 live at `taroko-remixer.theblackbirdfield.com` |
| Hamlet Pop-Upper | `mozareeduge/HAMLET-POP-UPPER` | Canonical public source archive |
| Power Outage / برق رفته | `mozareeduge/outage` | Canonical public source archive; v0.6 live at `mozareeduge.github.io/outage/` |
| DeadSearch | `mozareeduge/deadsearch` | Canonical public source archive; v0.1 live at `mozareeduge.github.io/deadsearch/` |

## Domain

| URL | Purpose |
|-----|---------|
| `https://theblackbirdfield.com/` | Portfolio (this repository) |
| `https://www.theblackbirdfield.com/` | Redirects to apex |
| `https://poem.theblackbirdfield.com/` | The Black Bird poem (`mozareeduge/the-black-bird`) |

The portfolio occupies the apex domain. The Black Bird poem lives on the
`poem` subdomain with its own GitHub Pages custom domain. See
[docs/DOMAIN_MIGRATION_DECISION.md](docs/DOMAIN_MIGRATION_DECISION.md) for
the full record.

## Routes

The build produces directory-style canonical routes (`/works/the-black-bird/`,
`/practice/`, etc.) and ten legacy redirect stubs at the old flat paths
(`/black-bird.html` → `/works/the-black-bird/`, etc.) plus the renamed-work
compat path (`/works/taroke-remixer/` → `/works/taroko-remixer/`).