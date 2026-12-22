"""Adding works must stay "one record plus assets". Flight version: the works index grows; the home keeps its four fixed marks.

The build runs in a throw-away clone with its own dist (TBBF_DIST pointed there, never the shared one).
A new work has no hand-written `flight` block, so the build must fall back gracefully and still publish it.
"""
import json, os, shutil, subprocess, sys
from pathlib import Path
from bs4 import BeautifulSoup
ROOT = Path(__file__).resolve().parents[2]
WORD = {9: 'Nine', 12: 'Twelve'}


def _clone(tmp_path, name):
    clone = tmp_path / name
    shutil.copytree(ROOT, clone, ignore=shutil.ignore_patterns('dist', 'validation', '.pytest_cache', '__pycache__', '.venv', '.maws', '.git'))
    return clone


def _env(clone):
    return {**os.environ, 'TBBF_DIST': str(clone / 'dist'), 'PYTHONIOENCODING': 'utf-8'}


def _add(clone, slug, title):
    subprocess.run([sys.executable, 'scripts/add_work.py', '--slug', slug, '--title', title, '--form', 'A test work', '--mode', 'Test'],
                   cwd=clone, check=True, capture_output=True, text=True, env=_env(clone))
    p = clone / f'content/works/{slug}.json'; d = json.loads(p.read_text(encoding='utf8'))

    def resolve(v):
        if isinstance(v, dict): return {k: resolve(x) for k, x in v.items()}
        if isinstance(v, list): return [resolve(x) for x in v]
        if isinstance(v, str) and 'TODO' in v: return v.replace('TODO: ', '').replace('TODO', 'Test authored value')
        return v
    d = resolve(d); d['live_url'] = f'https://example.com/{slug}/'; d['repository_url'] = f'https://github.com/example/{slug}'
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    src = clone / 'public/assets/black-bird'; dst = clone / f'public/assets/{slug}'
    for role, source_role in [('poster', 'poster'), ('view-01', 'view-first_frame'), ('view-02', 'view-midpoint'), ('view-03', 'view-last_change')]:
        for size in ('desktop', 'mobile'):
            shutil.copy2(src / f'{source_role}-{size}.webp', dst / f'{role}-{size}.webp')


def _build(clone):
    r = subprocess.run([sys.executable, 'src/build.py', '--package-preview'], cwd=clone, env=_env(clone), capture_output=True, text=True, encoding='utf-8')
    assert r.returncode == 0, 'Build failed after adding a work (a record without a `flight` block must still build):\n' + r.stdout + r.stderr
    return clone / 'dist'


def _check(dist, new_slugs, total):
    works = BeautifulSoup((dist / 'works/index.html').read_text(encoding='utf8'), 'html.parser')
    idx = works.select_one(f'details.title-index nav[aria-label="All {total} works by title"]')
    assert idx, 'Works lost its static index'
    hrefs = [a['href'] for a in idx.find_all('a')]
    names = [a.get_text().strip() for a in idx.find_all('a')]
    assert names == sorted(names, key=str.casefold), f'The title list must stay alphabetical: {names}'
    assert len(hrefs) == total, f'The works index should list {total} works after adding some, found {len(hrefs)}'
    home = BeautifulSoup((dist / 'index.html').read_text(encoding='utf8'), 'html.parser')
    assert len(home.select('a.mark')) == 4, 'Home keeps exactly four fixed red marks however many works exist'
    sitemap = (dist / 'sitemap.xml').read_text(encoding='utf8')
    for slug in new_slugs:
        assert (dist / f'works/{slug}/index.html').is_file(), f'{slug}: page was not built'
        assert f'https://theblackbirdfield.com/works/{slug}/' in sitemap, f'{slug}: missing from sitemap'
        assert any(h.rstrip('/').endswith(slug) for h in hrefs), f'{slug}: missing from the Works index'


def test_sixth_work_is_one_record_plus_assets(tmp_path):
    clone = _clone(tmp_path, 'repo')
    n = len(list((clone / 'content/works').glob('*.json')))
    _add(clone, 'test-sixth', 'Test Sixth')
    _check(_build(clone), ['test-sixth'], n + 1)


def test_twelve_works_build_from_manifests_without_shared_code_changes(tmp_path):
    clone = _clone(tmp_path, 'repo12')
    n = len(list((clone / 'content/works').glob('*.json')))
    slugs = []
    for i in range(n + 1, 13):
        slugs.append(f'test-work-{i}'); _add(clone, slugs[-1], f'Test Work {i}')
    _check(_build(clone), slugs, 12)
