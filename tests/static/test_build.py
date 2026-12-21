"""Build-level checks that hold for any design: they read the built site in DIST (env TBBF_DIST or <repo>/dist)."""
import hashlib, os, subprocess, sys
from pathlib import Path

from bs4 import BeautifulSoup

import flight_spec as S
from support import DIST, ROOT, page_path, soup_of


def pages():
    return [page_path(r) for r in S.CANONICAL]


def test_one_h1_metadata_and_csp_on_every_page():
    # (Deleted: legacy-redirect, sitemap and "noreferrer" checks now live in test_flight_contract.py.)
    for r in S.CANONICAL:
        s = soup_of(r)
        assert len(s.find_all('h1')) == 1, f'{r}: exactly one h1 expected'
        assert s.find('link', rel='canonical'), r
        assert s.find('meta', attrs={'name': 'description'})['content'].strip(), r
        assert s.find('meta', attrs={'http-equiv': 'Content-Security-Policy'}), r


def test_all_local_references_resolve():
    bad = []
    for r in S.CANONICAL:
        p = page_path(r)
        s = soup_of(r)
        for tag, attr in [('a', 'href'), ('img', 'src'), ('script', 'src'), ('link', 'href'), ('source', 'srcset'), ('video', 'poster')]:
            for el in s.find_all(tag):
                ref = el.get(attr)
                if not ref or ref.startswith(('http:', 'https:', 'mailto:', 'tel:', '#', 'data:')):
                    continue
                for part in ref.split(',') if attr == 'srcset' else [ref]:
                    part = part.strip().split(' ')[0].split('?')[0].split('#')[0]
                    if not part:
                        continue
                    t = (DIST / part.lstrip('/')) if part.startswith('/') else (p.parent / part).resolve()
                    if t.is_dir():
                        t = t / 'index.html'
                    if not t.exists():
                        bad.append((r, part))
    assert not bad, f'These references point at files that were not built: {sorted(set(bad))[:10]}'


def test_review_ui_is_absent():
    import re
    corpus = '\n'.join(p.read_text(encoding='utf8') for p in pages())
    assert 'motion-review' not in corpus.lower()
    assert not re.search(r'\batlas\b', corpus, re.I)


def test_build_is_deterministic():
    def fp():
        rows = []
        for p in sorted(x for x in DIST.rglob('*') if x.is_file()):
            rows.append(str(p.relative_to(DIST)) + ':' + hashlib.sha256(p.read_bytes()).hexdigest())
        return hashlib.sha256('\n'.join(rows).encode()).hexdigest()
    before = fp()
    env = {**os.environ, 'TBBF_DIST': str(DIST), 'PYTHONIOENCODING': 'utf-8'}
    subprocess.run([sys.executable, 'src/build.py', '--package-preview'], cwd=ROOT, env=env, check=True, capture_output=True, text=True)
    assert fp() == before, 'Two builds of the same content produced different files'
