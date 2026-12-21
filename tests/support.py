"""Shared helpers for the static and browser tests. Works on built HTML only, never on internal Python functions."""
from __future__ import annotations
import json, os, re, subprocess, sys
from functools import lru_cache
from pathlib import Path
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
DIST = Path(os.environ.get('TBBF_DIST') or ROOT / 'dist')
ORIGIN = 'https://theblackbirdfield.com'
FIXTURES = ROOT / 'tests/static/fixtures'


def build_site() -> None:
    """Build once per session into DIST. TBBF_SKIP_BUILD=1 reuses an existing build."""
    if os.environ.get('TBBF_SKIP_BUILD') == '1' and (DIST / 'index.html').is_file():
        return
    if os.environ.get('TBBF_DIST') and 'TBBF_DIST' not in (ROOT / 'src/build.py').read_text(encoding='utf8'):
        raise RuntimeError('TBBF_DIST is set but src/build.py does not honour it yet: refusing to build into the shared dist/. '
                           'Wait for the foundation lane, or set TBBF_SKIP_BUILD=1 to test an existing build.')
    env = {**os.environ, 'TBBF_DIST': str(DIST), 'PYTHONIOENCODING': 'utf-8'}
    r = subprocess.run([sys.executable, 'src/build.py', '--package-preview'], cwd=ROOT, env=env, capture_output=True, text=True, encoding='utf-8')
    if r.returncode != 0:
        raise RuntimeError('The site build failed, so no page could be tested:\n' + (r.stdout or '') + (r.stderr or ''))


def page_path(route: str) -> Path:
    return DIST / route.strip('/') / 'index.html' if route.strip('/') else DIST / 'index.html'


@lru_cache(maxsize=None)
def html_of(route: str) -> str:
    p = page_path(route)
    assert p.is_file(), f'The page {route} was not built (expected {p}).'
    return p.read_text(encoding='utf8')


@lru_cache(maxsize=None)
def soup_of(route: str) -> BeautifulSoup:
    return BeautifulSoup(html_of(route), 'html.parser')


def squash(text: str) -> str:
    """Remove every whitespace character: lets copy match whatever line breaks the markup uses."""
    return re.sub(r'[\s ​]+', '', text or '')


def text_of(el) -> str:
    return ' '.join(el.get_text(' ').split()) if el is not None else ''


def norm_href(route: str, href: str) -> str:
    """Resolve href as seen from `route`. Same-site targets become '/path/' (+ '#fragment'); others stay absolute."""
    u = urlparse(urljoin(ORIGIN + route, href))
    if u.scheme in ('http', 'https') and u.netloc == urlparse(ORIGIN).netloc:
        path = re.sub(r'index\.html$', '', u.path)
        return path + (('#' + u.fragment) if u.fragment else '') + (('?' + u.query) if u.query else '')
    return urljoin(ORIGIN + route, href)


def links(scope, route: str):
    """(squashed text, normalised href, tag) for every link in scope."""
    return [(squash(a.get_text(' ')), norm_href(route, a.get('href', '')), a) for a in scope.find_all('a', href=True)]


def find_link(scope, route: str, text: str, href: str | None = None, exact: bool = False):
    """First link whose text starts with `text` (spaces ignored) and, if given, whose target is `href`."""
    want = squash(text)
    for t, h, a in links(scope, route):
        if (t == want if exact else t.startswith(want)) and (href is None or h == norm_href(route, href)):
            return a
    return None


def main_of(route: str):
    return soup_of(route).find('main')


def primary_nav(s):
    return s.select_one('nav[aria-label="Primary"]')


def is_persian(ch: str) -> bool:
    return '؀' <= ch <= 'ۿ' or 'ݐ' <= ch <= 'ݿ' or 'ﭐ' <= ch <= '﷿' or 'ﹰ' <= ch <= '﻿'


def effective_attr(node, attr: str):
    """Value of lang/dir on the nearest ancestor-or-self that sets it (the html element counts)."""
    el = node.parent if not hasattr(node, 'attrs') else node
    while el is not None and hasattr(el, 'attrs'):
        if el.attrs.get(attr):
            return el.attrs[attr]
        el = el.parent
    return None


def jsonld_nodes(s) -> list[dict]:
    out = []
    for sc in s.find_all('script', type='application/ld+json'):
        data = json.loads(sc.string or sc.get_text())
        for d in (data if isinstance(data, list) else [data]):
            if isinstance(d, dict) and '@graph' in d:
                out += [x for x in d['@graph'] if isinstance(x, dict)]
            elif isinstance(d, dict):
                out.append(d)
    return out


def types_of(node: dict) -> list[str]:
    t = node.get('@type')
    return t if isinstance(t, list) else [t]


def as_list(v):
    return v if isinstance(v, list) else ([] if v is None else [v])
