"""Flight acceptance contract. Reads the BUILT site (DIST) and content JSON, never internal Python functions.

Hooks these tests rely on (also listed in the lane report):
  [data-field] (+ data-motion), [data-motion-toggle], details.title-index nav[aria-label="All 8 works by title"], a.mark,
  [data-source-open], dialog#source-01, [data-menu-open], dialog#site-menu, nav[aria-label="Primary"], main#main-ish.
"""
import hashlib, json, re, subprocess
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

import pytest
from PIL import Image

import flight_spec as S
from support import (DIST, ROOT, FIXTURES, ORIGIN, html_of, soup_of, squash, text_of, norm_href, links, find_link,
                     main_of, primary_nav, is_persian, effective_attr, jsonld_nodes, types_of, as_list, page_path)

WORK_BY_ROUTE = {w['route']: w for w in S.WORKS}
NOT_FOUND = DIST / '404.html'
ALL_BUILT_HTML = lambda: [page_path(r) for r in S.CANONICAL]  # noqa: E731


def canon_ids():
    return [pytest.param(r, id=r) for r in S.CANONICAL]


# ---------------------------------------------------------------- 1. routes, sitemap, stubs, 404
def test_the_15_canonical_pages_exist():
    missing = [r for r in S.CANONICAL if not page_path(r).is_file()]
    assert len(S.CANONICAL) == 15
    assert not missing, f'These canonical pages were not built: {missing}'


def test_sitemap_lists_exactly_the_15_pages_in_order():
    locs = re.findall(r'<loc>(.*?)</loc>', (DIST / 'sitemap.xml').read_text(encoding='utf8'))
    assert locs == [ORIGIN + r for r in S.CANONICAL], f'The sitemap should list exactly the 15 canonical pages (and nothing else). Found: {locs}'


def test_tab_icon_animation_is_small_and_matches_its_script():
    """Every first visit downloads this file; it was once 5.9 MB."""
    import re
    from PIL import Image
    js = (DIST / 'favicon/favicon.js').read_text(encoding='utf-8')
    sprite = DIST / 'favicon' / re.search(r'new URL\("(favicon-sprite[^"]+)"', js).group(1)
    cfg = {k: int(v) for k, v in re.findall(r'(frameSize|frames|cols):(\d+)', js)}
    assert sprite.stat().st_size < 150_000, f'{sprite.name} is {sprite.stat().st_size} bytes'
    rows = -(-cfg['frames'] // cfg['cols'])
    assert Image.open(sprite).size == (cfg['cols'] * cfg['frameSize'], rows * cfg['frameSize'])


def test_robots_cname_nojekyll_and_favicons():
    robots = (DIST / 'robots.txt').read_text(encoding='utf8')
    assert 'Sitemap: ' + ORIGIN + '/sitemap.xml' in robots, 'robots.txt must point at the sitemap'
    assert 'Disallow: /' not in re.sub(r'Disallow:\s*/\w', '', robots), 'robots.txt must not block the whole site'
    assert (DIST / 'CNAME').read_text(encoding='utf8').strip() == 'theblackbirdfield.com'
    assert (DIST / '.nojekyll').is_file()
    assert any((DIST / 'favicon').glob('*.png')), 'favicons are missing from dist/favicon'
    s = soup_of('/')
    assert s.find('link', rel=lambda v: v and 'icon' in v), 'Home must declare a favicon link'


@pytest.mark.parametrize('stub,target', sorted(S.LEGACY_STUBS.items()))
def test_legacy_html_stubs_still_redirect_to_the_right_page(stub, target):
    p = DIST / stub
    assert p.is_file(), f'The old address /{stub} no longer exists, so old links will break.'
    text = p.read_text(encoding='utf8')
    canonical = BeautifulSoupLink(text, 'canonical')
    assert canonical and norm_href('/', canonical) == target, f'/{stub} should declare {target} as canonical, found {canonical}'
    assert 'noindex' in text, f'/{stub} is a redirect stub and must be noindex'
    assert target in text.replace('index.html', '') or '../' in text, f'/{stub} does not visibly point to {target}'


@pytest.mark.parametrize('stub,target', sorted(S.REDIRECT_STUBS.items()))
def test_writing_and_research_index_redirect_to_their_only_page(stub, target):
    p = DIST / stub
    assert p.is_file(), f'/{stub.removesuffix("index.html")} must exist as a redirect page (GitHub Pages cannot send a real 301).'
    text = p.read_text(encoding='utf8')
    canonical = BeautifulSoupLink(text, 'canonical')
    assert canonical and norm_href('/' + stub.removesuffix('index.html'), canonical) == target, f'canonical of /{stub} should be {target}, found {canonical}'
    assert re.search(r'noindex', text), f'/{stub} must be noindex'
    refresh = re.search(r'http-equiv="refresh"\s+content="0;\s*url=([^"]+)"', text)
    assert refresh, f'/{stub} needs a meta refresh to {target}'
    assert norm_href('/' + stub.removesuffix('index.html'), refresh.group(1)) == target, f'refresh of /{stub} should go to {target}'
    sitemap = (DIST / 'sitemap.xml').read_text(encoding='utf8')
    assert f'{ORIGIN}/{stub.removesuffix("index.html")}</loc>' not in sitemap, f'/{stub} must NOT be in the sitemap'


def BeautifulSoupLink(text, rel):
    from bs4 import BeautifulSoup
    el = BeautifulSoup(text, 'html.parser').find('link', rel=rel)
    return el.get('href') if el else None


def test_404_page_copy_exits_and_absolute_assets():
    assert NOT_FOUND.is_file(), 'dist/404.html is missing: GitHub Pages needs it to answer unknown addresses with a 404.'
    from bs4 import BeautifulSoup
    s = BeautifulSoup(NOT_FOUND.read_text(encoding='utf8'), 'html.parser')
    t = squash(s.get_text(' '))
    for want in ('The page', 'is missing.', S.MISSING['body']):
        assert squash(want) in t, f'404 page is missing the copy: {want!r}'
    assert squash(S.MISSING['kicker']) in t.upper() or squash('404 / The Black Bird Field').upper() in t.upper(), '404 kicker "404 / THE BLACK BIRD FIELD" is missing'
    field = next((a for a in s.find_all('a', href=True) if squash(a.get_text()).startswith(squash('← Field'))), None)
    works = next((a for a in s.find_all('a', href=True) if squash(a.get_text()).startswith(squash('All works →'))), None)
    assert field and field['href'] == '/', '404 needs the exit "← Field" going to "/"'
    assert works and works['href'] == '/works/', '404 needs the exit "All works →" going to "/works/"'
    for tag, attr in (('link', 'href'), ('script', 'src'), ('img', 'src')):
        for el in s.find_all(tag):
            ref = el.get(attr)
            if ref and not ref.startswith(('http:', 'https:', 'data:', '#', 'mailto:')):
                assert ref.startswith('/'), f'404.html is served from any depth, so {ref} must be root-absolute (start with "/")'
    nav = s.select('[aria-current="page"]')
    assert not nav, '404 must not mark any nav item as current'


# ---------------------------------------------------------------- 2. titles and descriptions
@pytest.mark.parametrize('route', canon_ids())
def test_title_and_description_follow_the_spec(route):
    s = soup_of(route)
    assert s.title and s.title.string == S.TITLES[route], f'{route}: <title> should be {S.TITLES[route]!r}, found {s.title.string if s.title else None!r}'
    d = s.find('meta', attrs={'name': 'description'})
    assert d and d['content'] == S.DESCRIPTIONS[route], f'{route}: description should be {S.DESCRIPTIONS[route]!r}, found {d["content"] if d else None!r}'
    assert s.find('meta', property='og:title')['content'] == S.TITLES[route], f'{route}: og:title should match the title'
    assert s.find('meta', property='og:description')['content'] == S.DESCRIPTIONS[route], f'{route}: og:description should match the description'
    assert s.find('link', rel='canonical')['href'] == ORIGIN + route, f'{route}: canonical link is wrong'
    assert len(s.find_all('h1')) == 1, f'{route}: there must be exactly one h1 (the edition and study keep their own h1, so the new introduction must not add another)'


# ---------------------------------------------------------------- 3. shared navigation
@pytest.mark.parametrize('route', canon_ids() + [pytest.param('404', id='404')])
def test_shared_header_nav_skip_link_and_menu(route):
    from bs4 import BeautifulSoup
    if route == '404':
        assert NOT_FOUND.is_file(), 'dist/404.html is missing, so its header cannot be checked.'
    s = BeautifulSoup(NOT_FOUND.read_text(encoding='utf8'), 'html.parser') if route == '404' else soup_of(route)
    base = '/' if route == '404' else route
    header = s.find('header')
    assert header, f'{route}: no <header>'
    wordmark = next((a for a in header.find_all('a', href=True) if squash(a.get_text()) == squash('The Black Bird Field')), None)
    assert wordmark and norm_href(base, wordmark['href']) == '/', f'{route}: the wordmark "The Black Bird Field" (linking to "/") must be in the header on every page, Home included'
    nav = primary_nav(s)
    assert nav, f'{route}: missing <nav aria-label="Primary"> in the header'
    got = [(squash(a.get_text()), norm_href(base, a['href'])) for a in nav.find_all('a', href=True)]
    want = [(squash(t), h) for t, h in S.NAV]
    assert got == want, f'{route}: primary nav should be {S.NAV}, found {got}'
    current = nav.select('[aria-current="page"]')
    expected = None if route == '404' else S.CURRENT[route]
    if expected is None:
        assert not current, f'{route}: no nav item should be current here, but {[text_of(c) for c in current]} is'
    else:
        assert len(current) == 1 and squash(current[0].get_text()) == squash(expected), \
            f'{route}: exactly one nav item, "{expected}", must have aria-current="page"; found {[text_of(c) for c in current]}'
    # skip link
    first_link = s.find('a', href=True)
    assert first_link and squash(first_link.get_text()).startswith(squash('Skip to content')), f'{route}: the first link in the page must be "Skip to content"'
    target = first_link['href']
    assert target.startswith('#') and len(target) > 1, f'{route}: skip link must point at an id on the page, found {target}'
    mains = s.find_all('main')
    assert len(mains) == 1 and mains[0].get('id') == target[1:], f'{route}: skip link {target} must target the one <main> element (its id must match)'
    # mobile menu
    btn = s.select_one('[data-menu-open]')
    assert btn and 'menu' in btn.get_text().lower(), f'{route}: missing the "Menu" button ([data-menu-open])'
    assert btn.get('aria-controls') == 'site-menu', f'{route}: the Menu button must have aria-controls="site-menu"'
    dlg = s.select_one('dialog#site-menu')
    assert dlg, f'{route}: missing <dialog id="site-menu">'
    menu_links = [(squash(a.get_text()), norm_href(base, a['href'])) for a in dlg.find_all('a', href=True)]
    for t, h in want:
        assert (t, h) in menu_links, f'{route}: the mobile menu is missing the link {t} -> {h}'
    assert any(t.startswith(squash('← Field')) and h == '/' for t, h in menu_links), f'{route}: the mobile menu needs "← Field" going to "/"'
    assert dlg.find('button') and 'close' in dlg.find('button').get_text().lower(), f'{route}: the menu needs a "Close" button'


# ---------------------------------------------------------------- 4. screen copy
def test_home_copy_and_red_marks():
    s = soup_of('/'); main = s.find('main'); t = squash(main.get_text(' '))
    assert squash(text_of(s.h1)) == squash(S.HOME['h1']), f'Home h1 should read "The Black Bird Field", found {text_of(s.h1)!r}'
    assert squash(S.HOME['tagline']) in t, 'Home tagline is missing'
    assert squash(S.HOME['select']) in t, f'Home must carry the caption "{S.HOME["select"]}"'
    lst = main.select_one('details.title-index')
    assert lst and squash(lst.summary.get_text()) == squash(S.HOME['title_list']), f'Home needs the title list "{S.HOME["title_list"]}"'
    assert_title_list(lst, '/')
    foot = main.find('footer')
    assert find_link(foot, '/', 'Writing', S.WRITING, exact=True) and find_link(foot, '/', 'Research', S.RESEARCH, exact=True), 'Home needs its own Writing and Research links'
    right = foot.select_one('.foot-right')
    assert right and [(squash(a.get_text()), norm_href('/', a['href'])) for a in right.find_all('a', href=True)] == \
        [('Writing', S.WRITING), ('Research', S.RESEARCH)], 'Home footer: Writing and Research must sit together in the right-aligned .foot-right group'
    assert not any(norm_href('/', a['href']) == '/works/' for a in main.find_all('a', href=True)), \
        'Home must not link to /works/: "Explore the field of works" is retired (the menu item "Field" is this page)'
    marks = main.select('a.mark')
    assert [(squash(a.get_text()), norm_href('/', a['href'])) for a in marks] == [(squash(n), h) for n, h in S.HOME_MARKS], \
        f'Home must have exactly four red marks (a.mark) in this order with these targets: {S.HOME_MARKS}. Found: {[(text_of(a), a["href"]) for a in marks]}'
    assert s.select_one('[data-field]'), 'Home needs the field element [data-field]'
    tog = s.select_one('[data-motion-toggle]')
    assert_motion_control(tog)


def assert_motion_control(tog):
    assert tog and squash(tog.get_text()) == squash(S.PAUSE), f'The motion control [data-motion-toggle] must read "{S.PAUSE}"'
    assert tog.get('data-label-pause') == S.PAUSE and tog.get('data-label-resume') == S.RESUME, f'The control must carry the labels "{S.PAUSE}" / "{S.RESUME}"'


def assert_title_list(details, route):
    """The native list: named, alphabetical, every work once, catalogue numbers retained."""
    nav = details.select_one(f'nav[aria-label="{S.WORKS_PAGE["index_label"]}"]')
    assert nav, f'{route}: the title list needs <nav aria-label="{S.WORKS_PAGE["index_label"]}"> that works without JavaScript'
    want = sorted(S.WORKS, key=lambda w: w['title'].casefold())
    rows = nav.select('ol > li')
    got = [(squash(li.select_one('.no').get_text()), squash(li.a.get_text()), norm_href(route, li.a['href'])) for li in rows]
    assert got == [(w['num'], squash(w['title']), w['route']) for w in want], f'{route}: the list must be alphabetical with catalogue numbers. Found {got}'
    assert len(nav.find_all('a')) == len(want), f'{route}: the list holds links other than the eight works'


def test_works_index_copy_and_static_index():
    s = soup_of('/works/'); main = s.find('main')
    assert squash(text_of(s.h1)) == 'Works', f'/works/ h1 should be "Works", found {text_of(s.h1)!r}'
    lst = main.select_one('details.title-index')
    assert lst and squash(lst.summary.get_text()) == squash(S.WORKS_PAGE['index_control']), 'Works needs the "Index" control beside the heading'
    assert_title_list(lst, '/works/')
    marks = [(squash(a.get_text()), norm_href('/works/', a['href'])) for a in main.select('a.mark')]
    assert marks == [(squash(w['title']), w['route']) for w in S.WORKS], f'The field marks should name the eight works in catalogue order. Found {marks}'
    for w in S.WORKS:
        assert squash(w['title']) in squash(main.get_text(' ')), f'{w["title"]} is not visible on Works'
    footer = s.find('footer')
    assert find_link(footer, '/works/', '← Field', '/'), 'Works footer needs "← Field" -> /'
    assert find_link(footer, '/works/', 'Practice →', '/practice/'), 'Works footer needs "Practice →" -> /practice/'
    assert s.select_one('[data-field]'), 'Works shares the field'
    assert_motion_control(s.select_one('[data-motion-toggle]'))


@pytest.mark.parametrize('w', S.WORKS, ids=S.WORK_SLUGS)
def test_work_page_copy_links_and_footer(w):
    r = w['route']; s = soup_of(r); main = s.find('main'); t = squash(main.get_text(' ')).lower()
    assert squash(text_of(s.h1)) == squash(w['title']), f'{r}: h1 should be {w["title"]!r}, found {text_of(s.h1)!r}'
    kicker = squash(f"{w['num']} / {w['form']} · 2026").lower()
    assert kicker in t, f'{r}: kicker "{w["num"]} / {w["form"]} · 2026" is missing (case does not matter)'
    assert squash(w['intro']) in squash(main.get_text(' ')), f'{r}: introduction text is missing or changed'
    enter = find_link(main.select_one('.screen-work'), r, w['enter'], w['live'])
    assert enter, f'{r}: "{w["enter"]} ↗" on the first screen must link to the live URL {w["live"]}'
    assert '↗' in enter.get_text(), f'{r}: "{w["enter"]}" leaves the site, so it carries ↗'
    assert enter.get('target') == '_blank' and 'noopener' in (enter.get('rel') or []), f'{r}: "{w["enter"]}" must open in a new tab with rel="noopener"'
    footer = s.find('footer')
    assert find_link(footer, r, '← Works', '/works/'), f'{r}: footer needs "← Works" -> /works/'
    nxt_title, nxt_href = w['next']
    assert find_link(footer, r, f'{nxt_title} →', nxt_href), f'{r}: footer needs "{nxt_title} →" -> {nxt_href}'
    if w['slug'] == 'the-black-bird':
        assert find_link(s, r, 'Poems →', S.WRITING), 'The Black Bird needs "Poems →" linking to the writing page'
    if w['slug'] == 'taroko-remixer':
        assert find_link(s, r, 'Research →', S.RESEARCH), 'Taroko Remixer needs "Research →" linking to the research page'
    if w['slug'] == 'power-outage':
        el = next((e for e in main.find_all(True) if squash(e.get_text()) == squash('برق رفته') and not e.find(True)), None)
        assert el is not None, 'Power Outage must show "برق رفته"'
        assert effective_attr(el, 'lang') == 'fa', '"برق رفته" must be inside an element with lang="fa"'
        assert effective_attr(el, 'dir') == 'rtl', '"برق رفته" must be right-to-left'


def test_practice_about_contact_copy_and_footers():
    for route, spec, extras in [('/practice/', S.PRACTICE, [('Read: Ten Research Poems (Persian) →', S.WRITING)]),
                                ('/about/', S.ABOUT, [('Practice →', '/practice/')]),
                                ('/contact/', S.CONTACT, [])]:
        s = soup_of(route); t = squash(s.find('main').get_text(' '))
        assert squash(text_of(s.h1)) == squash(spec['h1']), f'{route}: h1 should be {spec["h1"]!r}, found {text_of(s.h1)!r}'
        assert squash(spec['body']) in t, f'{route}: the body copy from the spec is missing or changed'
        assert squash(spec['kicker']).lower() in t.lower(), f'{route}: kicker {spec["kicker"]!r} is missing'
        for text, href in extras:
            assert find_link(s.find('main'), route, text, href), f'{route}: needs the link "{text}" -> {href}'
    practice = main_of('/practice/')
    for module, wanted in S.PRACTICE_EXAMPLES.items():
        example = practice.select_one(f'article#{module} figure.example')
        assert example, f'/practice/: module #{module} needs its worked example'
        for text in wanted:
            assert squash(text) in squash(example.get_text(' ')), f'/practice/ #{module}: the worked example is missing {text!r}'
    about = soup_of('/about/')
    assert squash(about.select_one('main .kicker').get_text()) == S.ABOUT['kicker'], '/about/: the kicker should be exactly "ABOUT"'
    byline = about.select_one('main h1 + .byline')
    assert byline and text_of(byline) == S.ABOUT['byline'], f'/about/: "{S.ABOUT["byline"]}" must sit directly under the heading'
    assert about.h1.get('aria-describedby') == byline.get('id'), '/about/: the formal name must stay in the accessible context of the heading'
    for route, prev, nxt in [('/practice/', ('← Field', '/'), ('The Black Bird →', '/works/the-black-bird/')),
                             ('/about/', ('← Field', '/'), ('Contact →', '/contact/')),
                             ('/contact/', ('← Field', '/'), ('Works →', '/works/'))]:
        footer = soup_of(route).find('footer')
        assert find_link(footer, route, *prev), f'{route}: footer needs "{prev[0]}" -> {prev[1]}'
        assert find_link(footer, route, *nxt), f'{route}: footer needs "{nxt[0]}" -> {nxt[1]}'


def test_about_keeps_the_cv_download():
    s = soup_of('/about/')
    a = next((x for x in s.find_all('a', href=True) if 'cv' in x.get_text().lower()), None)
    assert a, 'About must keep its CV download link'
    assert norm_href('/about/', a['href']) == '/documents/Mohammad_Zare_AcademicCV.pdf', f'CV link should go to /documents/Mohammad_Zare_AcademicCV.pdf, found {a["href"]}'


def test_contact_email_first_then_profiles():
    s = soup_of('/contact/'); main = s.find('main')
    hrefs = [norm_href('/contact/', a['href']) for a in main.find_all('a', href=True)]
    mail, gh, li = f'mailto:{S.CONTACT["email"]}', S.CONTACT['github'], S.CONTACT['linkedin']
    for h in (mail, gh, li):
        assert h in hrefs, f'Contact is missing the link {h}'
    assert hrefs.index(mail) < hrefs.index(gh) < hrefs.index(li), 'On Contact the email must come first, then GitHub, then LinkedIn (document order)'
    assert S.CONTACT['email'] in main.get_text(), 'The email address must be visible text so it can be selected'
    copy = main.select_one('button[data-copy-email]')
    assert copy and text_of(copy) == 'Copy email' and copy.get('type') == 'button', 'Contact needs the "Copy email" button'
    assert main.select_one('[data-copy-status][role="status"]'), 'Copying must be announced in a role="status" element'
    for name, href in (('GitHub', gh), ('LinkedIn', li)):
        a = find_link(main, '/contact/', name, href)
        assert a and a.get('target') == '_blank' and 'noopener' in (a.get('rel') or []), f'{name} must open in a new tab with rel="noopener"'


# ---------------------------------------------------------------- 5. writing page
WR = S.WRITING


def test_writing_intro_persian_title_and_source_control():
    s = soup_of(WR); main = s.find('main'); t = squash(main.get_text(' '))
    for want in ('TEN RESEARCH POEMS / 01', 'The Glass Frog', 'Read in Persian', 'All ten poems'):
        assert squash(want).lower() in t.lower(), f'Writing introduction is missing the copy "{want}"'
    fa = next((e for e in main.find_all(True) if e.get_text() == S.GLASS_FROG_FA and not e.find(True)), None)
    assert fa is not None, 'The Persian title "قورباغه‌ی شیشه‌ای" (with its half-spaces) must appear as one element'
    assert effective_attr(fa, 'lang') == 'fa' and effective_attr(fa, 'dir') == 'rtl', 'The Persian title must be inside lang="fa" and right-to-left'
    for line in S.READING_FA:
        assert line in main.get_text(), f'Reading excerpt line is missing or altered: {line[:30]}…'
    src = main.select_one('[data-source-open]')
    assert src and squash(src.get_text()).startswith('Source01'), 'Writing needs a "Source 01" control ([data-source-open])'
    assert find_link(main, WR, 'Read in Persian', WR + '#reading'), '"Read in Persian →" should open the short reading (#reading) first'
    reading = main.find(id='reading')
    assert reading and find_link(reading, WR, 'Continue in the edition', WR + '#poem-1'), 'The short reading must offer "Continue in the edition ↓" -> #poem-1'
    assert find_link(reading, WR, 'All ten poems', WR + '#contents'), 'The short reading keeps "All ten poems" beside it'
    footer = s.find('footer')
    assert find_link(footer, WR, '← Field', '/') and find_link(footer, WR, 'All ten poems →', WR + '#contents'), 'Writing footer needs "← Field" -> / and "All ten poems →" -> #contents'


def test_writing_citation_dialog():
    s = soup_of(WR); dlg = s.select_one('dialog#source-01')
    assert dlg, 'The citation must be a <dialog id="source-01">'
    t = squash(dlg.get_text(' '))
    for want in (S.CITATION['kicker'], S.CITATION['title'], S.CITATION['authors'], S.CITATION['volume'], 'Back to the line', 'Read paper'):
        assert squash(want).lower() in t.lower(), f'The citation panel is missing "{want}"'
    doi = dlg.find('a', href=S.CITATION['doi'])
    assert doi and doi.get('target') == '_blank' and 'noopener' in (doi.get('rel') or []), f'The citation needs the DOI link {S.CITATION["doi"]} opening in a new tab with rel="noopener"'
    assert dlg.get('lang', 'en') != 'fa' and (dlg.get('dir') in (None, 'ltr')), 'The citation is English and must be left-to-right'
    back = next((b for b in dlg.find_all(['button', 'a']) if squash(b.get_text()).startswith('Backtotheline')), None)
    assert back, 'The citation needs a "Back to the line" control'
    ctl = s.select_one('[data-source-open]')
    assert ctl and ctl.get('aria-controls') in (None, 'source-01'), 'The "Source 01" control must point at dialog#source-01'


def test_writing_contents_section():
    s = soup_of(WR); c = s.find(id='contents')
    assert c, 'The writing page needs an element with id="contents"'
    anchors = c.find_all('a', href=True)
    poem_links = [a for a in anchors if re.search(r'#poem-\d+$', norm_href(WR, a['href']))]
    assert [norm_href(WR, a['href']) for a in poem_links] == [f'{WR}#poem-{n}' for n in range(1, 11)], 'Contents must link #poem-1 … #poem-10 in order'
    # each Persian title sits next to its link (inside the same list item / row)
    flat = c.get_text(' ')
    for title in S.CONTENTS_FA:
        assert title in flat, f'Contents is missing the Persian title {title}'
    order = [flat.index(t) for t in S.CONTENTS_FA]
    assert order == sorted(order), 'Contents titles must be in poem order'
    assert squash(S.CONTENTS_INTRO) in squash(c.get_text(' ')) or squash(S.CONTENTS_INTRO) in squash(s.find('main').get_text(' ')), 'Contents introduction copy is missing'
    assert any(norm_href(WR, a['href']) == WR + '#english' and squash(a.get_text()).startswith('Englishnote') for a in anchors), '"English note ↗" -> #english is missing in Contents'
    assert any(norm_href(WR, a['href']) == WR + '#sources' and squash(a.get_text()).startswith('Sources') for a in anchors), '"Sources ↗" -> #sources is missing in Contents'


def test_writing_frozen_edition_is_byte_identical_and_after_the_introduction():
    page = page_path(WR).read_bytes()
    frozen = (FIXTURES / 'pre_flight_ten-research-poems.main.html').read_bytes().rstrip(b'\r\n')
    at = page.find(frozen)
    assert at >= 0, 'The complete Ten Research Poems edition is no longer byte-identical in the page (the frozen markup must appear verbatim).'
    assert page.count(frozen) == 1, 'The edition appears more than once'
    main_at = page.find(b'<main')
    for marker in (b'id="contents"', b'data-source-open', b'source-01'):
        pos = page.find(marker)
        assert 0 <= main_at < pos < at, f'The new introduction ({marker.decode()}) must come BEFORE the frozen edition inside <main>'
    assert page.find(b'</main>') > at, 'The edition must be inside <main>'


def test_writing_protected_ids_exist_exactly_once():
    ids = json.loads((FIXTURES / 'pre_flight_protected.json').read_text(encoding='utf8'))['ten-research-poems']['ids']
    count = Counter(e['id'] for e in soup_of(WR).find_all(id=True))
    bad = {i: count.get(i, 0) for i in ids if count.get(i, 0) != 1}
    assert not bad, f'Every pre-Flight anchor must exist exactly once. Wrong counts (id: times found): {bad}'
    for i in ('poem-1', 'poem-10', 'sources', 'english', 'colophon', 'contents'):
        assert count.get(i) == 1, f'#{i} must exist exactly once, found {count.get(i, 0)}'


def test_writing_persian_is_right_to_left_either_way():
    s = soup_of(WR); html = s.find('html')
    if html.get('lang') == 'fa':
        assert html.get('dir') == 'rtl', 'With lang="fa" the page must be dir="rtl"'
        for tag in ('header', 'footer'):
            assert s.find(tag).get('dir') == 'ltr', f'The English {tag} must stay left-to-right inside the Persian page'
    else:
        assert html.get('lang') == 'en'
    assert_persian_tagged('/writing/ten-research-poems/')


def persian_nodes(route):
    s = soup_of(route)
    for node in s.body.find_all(string=True):
        if node.parent.name in ('script', 'style'):
            continue
        if any(is_persian(c) for c in node):
            yield node


def assert_persian_tagged(route):
    bad = []
    for node in persian_nodes(route):
        if effective_attr(node, 'lang') != 'fa' or effective_attr(node, 'dir') != 'rtl':
            bad.append(str(node).strip()[:30])
    assert not bad, f'{route}: Persian text must carry lang="fa" and dir="rtl" (itself or an ancestor). Untagged: {bad[:5]}'


@pytest.mark.parametrize('route', canon_ids())
def test_every_persian_passage_is_tagged_rtl_with_lang_fa(route):
    assert_persian_tagged(route)


# ---------------------------------------------------------------- 6. research page
RE = S.RESEARCH


def test_research_intro_archive_note_and_method():
    s = soup_of(RE); main = s.find('main')
    t = squash(main.get_text(' '))
    assert squash(S.RESEARCH_INTRO['body']) in t, 'Research introduction copy is missing'
    assert 'v2.0.0' in t.lower() and 'research' in t.lower()
    assert find_link(main, RE, 'Read a finding', RE + '#hosting'), '"Read a finding →" should go to #hosting'
    host = s.find(id='hosting'); meth = s.find(id='method')
    assert host and meth, 'Research needs id="hosting" (Archive note) and id="method"'
    ht = squash(host.get_text(' '))
    assert squash(S.ARCHIVE_NOTE['heading']) in ht, '#hosting needs the heading "Whose index?"'
    assert squash(S.ARCHIVE_NOTE['body']) in ht, '#hosting needs the Archive note copy (55 downloaded pages, 47 on Montfort’s site)'
    assert find_link(host, RE, 'How the archive was built', RE + '#method'), '#hosting needs "How the archive was built →" -> #method'
    mt = meth.get_text(' ')
    assert squash(S.METHOD['heading']) in squash(mt), '#method needs the heading "What counts as a work?"'
    assert re.search(r'55\s*pages\s*/\s*48\s*entries', ' '.join(mt.split())), '#method needs "55 pages / 48 entries"'
    assert squash(S.METHOD['body1']) in squash(mt) and squash(S.METHOD['body2']) in squash(mt), '#method body copy is missing'
    repo = find_link(meth, RE, 'Repository', S.METHOD['repo'])
    assert repo and repo.get('target') == '_blank' and 'noopener' in (repo.get('rel') or []), '#method needs the Repository link (new tab, noopener)'
    assert find_link(meth, RE, 'Full study'), '#method needs "Full study ↗"'
    foot = s.find('footer')
    assert find_link(foot, RE, '← Field', '/') and find_link(foot, RE, 'Taroko Remixer →', '/works/taroko-remixer/'), 'Research footer needs "← Field" and "Taroko Remixer →"'


def test_research_frozen_study_is_byte_identical_and_after_the_introduction():
    page = page_path(RE).read_bytes()
    frozen = (FIXTURES / 'pre_flight_taroko-gorge-ecosystem.main.html').read_bytes().rstrip(b'\r\n')
    at = page.find(frozen)
    assert at >= 0, 'The Taroko Gorge Ecosystem study is no longer byte-identical in the page.'
    assert page.count(frozen) == 1
    for marker in (b'id="hosting"', b'id="method"'):
        pos = page.find(marker)
        assert 0 < pos < at, f'The new introduction ({marker.decode()}) must come BEFORE the frozen study'


@pytest.mark.parametrize('route', canon_ids())
def test_ids_are_unique_on_every_page(route):
    count = Counter(e['id'] for e in soup_of(route).find_all(id=True))
    dup = {k: v for k, v in count.items() if v > 1}
    assert not dup, f'{route}: duplicate ids break anchors and aria links: {dup}'


# ---------------------------------------------------------------- 7. structured data
@pytest.mark.parametrize('route', ['/', '/about/'])
def test_person_json_ld(route):
    people = [n for n in jsonld_nodes(soup_of(route)) if 'Person' in types_of(n)]
    assert people, f'{route}: needs JSON-LD of type Person'
    p = people[0]
    assert p.get('name') == 'Mohammad Zare', f'{route}: Person.name should be "Mohammad Zare"'
    assert 'Mozare' in as_list(p.get('alternateName')), f'{route}: Person.alternateName must include "Mozare"'
    same = as_list(p.get('sameAs'))
    assert S.CONTACT['github'] in same and S.CONTACT['linkedin'] in same, f'{route}: Person.sameAs must include the GitHub and LinkedIn profiles, found {same}'


@pytest.mark.parametrize('w', S.WORKS, ids=S.WORK_SLUGS)
def test_creative_work_json_ld(w):
    nodes = [n for n in jsonld_nodes(soup_of(w['route'])) if 'CreativeWork' in types_of(n)]
    assert nodes, f'{w["route"]}: needs JSON-LD of type CreativeWork'
    n = nodes[0]
    assert n.get('name') == w['title'], f'{w["route"]}: CreativeWork.name should be {w["title"]!r}'
    year = str(n.get('dateCreated') or n.get('datePublished') or '')
    assert year.startswith('2026'), f'{w["route"]}: CreativeWork needs dateCreated or datePublished in 2026, found {year!r}'
    medium = [str(x).casefold() for k in ('genre', 'artform', 'artMedium') for x in as_list(n.get(k))]
    assert w['form'].casefold() in medium, f'{w["route"]}: genre/artform should be "{w["form"].lower()}", found {medium}'
    assert norm_href('/', n.get('url', '')) == norm_href('/', w['live']), f'{w["route"]}: CreativeWork.url must be the live URL {w["live"]}'


def test_writing_book_json_ld_kept():
    books = [n for n in jsonld_nodes(soup_of(WR)) if 'Book' in types_of(n)]
    assert books, 'The edition Book JSON-LD must stay on the writing page'
    b = books[0]
    assert b['inLanguage'] == 'fa' and b['datePublished'] == '2026-10-03' and len(b['hasPart']) == 10 and b['author']['name'] == 'Mohammad Zare'


# ---------------------------------------------------------------- 8. share images
@pytest.mark.parametrize('route', canon_ids())
def test_share_image_is_1200_by_630_and_exists(route):
    s = soup_of(route)
    og = s.find('meta', property='og:image'); tw = s.find('meta', attrs={'name': 'twitter:image'})
    assert og and tw, f'{route}: needs og:image and twitter:image'
    assert og['content'] == tw['content'], f'{route}: og:image and twitter:image should be the same file'
    ref = norm_href(route, og['content'])
    assert ref.startswith('/'), f'{route}: share image must be on this site, found {og["content"]}'
    f = DIST / ref.lstrip('/')
    assert f.is_file(), f'{route}: share image {ref} does not exist in the build'
    assert Image.open(f).size == (1200, 630), f'{route}: share image {ref} must be 1200 × 630, is {Image.open(f).size}'
    alt = s.find('meta', property='og:image:alt')
    assert alt and alt['content'].strip(), f'{route}: needs og:image:alt'
    if route in WORK_BY_ROUTE:
        assert WORK_BY_ROUTE[route]['title'] in alt['content'], f'{route}: the share image description must contain the work title'


# ---------------------------------------------------------------- 9. accessibility and CSP hooks
def every_page():
    from bs4 import BeautifulSoup
    for r in S.CANONICAL:
        yield r, soup_of(r)
    if NOT_FOUND.is_file():
        yield '/404.html', BeautifulSoup(NOT_FOUND.read_text(encoding='utf8'), 'html.parser')


def test_images_have_alt_and_decorative_svg_is_hidden():
    bad = []
    for r, s in every_page():
        for img in s.find_all('img'):
            decorative = img.get('aria-hidden') == 'true' or img.get('role') in ('presentation', 'none')
            if img.get('alt') is None or (not img['alt'].strip() and not decorative):
                bad.append((r, img.get('src')))
        for svg in s.find_all('svg'):
            labelled = svg.get('role') == 'img' and (svg.get('aria-label') or svg.find('title'))
            if svg.get('aria-hidden') != 'true' and not labelled:
                bad.append((r, 'svg without aria-hidden="true"'))
    assert not bad, f'Images need alt text and decorative SVG needs aria-hidden="true": {bad[:8]}'


def content_of(slug):
    return json.loads((ROOT / f'content/works/{slug}.json').read_text(encoding='utf8'))


def test_work_pages_use_the_spec_image_description():
    """No screenshot on the first screen; every still below carries exactly the authored description."""
    for w in S.WORKS:
        main = main_of(w['route'])
        first = main.select_one('.screen-work')
        assert first and not first.find(['img', 'picture', 'video']), f'{w["route"]}: the first screen must not show a screenshot'
        frames = content_of(w['slug'])['see_inside']['frames']
        figures = main.select('section.see figure')
        got = [(f.img.get('alt'), f.img.get('src', '').rsplit('/', 1)[-1]) for f in figures]
        assert got == [(f['alt'], f['image']) for f in frames], f'{w["route"]}: "See inside" images and descriptions differ from the content record: {got}'


@pytest.mark.parametrize('w', S.WORKS, ids=S.WORK_SLUGS)
def test_every_work_has_a_drawing_and_see_inside_with_alt_and_caption(w):
    r = w['route']; main = main_of(r)
    drawing = main.select_one(f'.screen-work .work-media .ink-drawing[data-ink-drawing="{w["slug"]}"]')
    assert drawing and drawing.select('svg path[d]'), f'{r}: the first screen needs this work\'s own ink drawing, built into the HTML'
    see = main.select_one('section.see#see-inside')
    assert see and text_of(see.h2) == 'See inside', f'{r}: needs the "See inside" section'
    jump = find_link(main.select_one('.screen-work'), r, 'See inside', r + '#see-inside')
    assert jump and '\u2193' in jump.get_text(), f'{r}: the first screen needs "See inside \u2193"'
    figures = see.select('figure')
    assert figures, f'{r}: "See inside" needs at least one image'
    for fig in figures:
        img = fig.find('img')
        assert img and img.get('alt', '').strip(), f'{r}: a "See inside" image has no description'
        caption = fig.select('figcaption > p:not(.see-note)')
        assert caption and all(text_of(c) for c in caption), f'{r}: a "See inside" image has no caption'
        for ref in [img['src'], *[x['srcset'] for x in fig.find_all('source')], fig.select_one('a[data-zoom]')['href']]:
            assert (DIST / norm_href(r, ref).lstrip('/')).is_file(), f'{r}: {ref} is not in the build'


@pytest.mark.parametrize('slug', ['grave-machine', 'deadsearch'])
def test_corrected_share_descriptions(slug):
    # share_alt describes the share card itself; the two earlier sentences described nothing that was there
    wrong = {'grave-machine': 'A bilingual poem unfolds alongside a burial record.',
             'deadsearch': 'A grave-search result places a burial record among related entries.'}[slug]
    w = WORK_BY_ROUTE[f'/works/{slug}/']
    alt = content_of(slug)['flight']['share_alt']
    assert w['title'] in alt and wrong not in alt, f'{slug}: share description is still the wrong one: {alt!r}'
    assert soup_of(w['route']).find('meta', property='og:image:alt')['content'] == alt


def outside_frozen(route):
    """The page without the frozen edition / study markup, which may not be edited."""
    from bs4 import BeautifulSoup
    html = page_path(route).read_bytes()
    for f in FIXTURES.glob('pre_flight_*.main.html'):
        frozen = f.read_bytes().rstrip(b'\r\n')
        if frozen:
            html = html.replace(frozen, b'')
    return BeautifulSoup(html.decode('utf8'), 'html.parser')


@pytest.mark.parametrize('route', canon_ids())
def test_arrows_say_where_a_link_goes(route):
    for a in outside_frozen(route).find_all('a', href=True):
        text = a.get_text()
        if '\u2197' in text:
            assert a.get('target') == '_blank', f'{route}: "{text.strip()}" carries \u2197 but stays on the site ({a["href"]})'
        if '\u2193' in text:
            assert a['href'].startswith('#'), f'{route}: "{text.strip()}" carries \u2193 but leaves the page ({a["href"]})'


def test_external_links_open_safely():
    bad = []
    host = urlparse(ORIGIN).netloc
    for r, s in every_page():
        for a in s.find_all('a', href=True):
            href = a['href']
            ext = href.startswith(('http://', 'https://')) and urlparse(href).netloc != host
            if a.get('target') == '_blank' or ext:
                if a.get('target') != '_blank' or 'noopener' not in (a.get('rel') or []):
                    bad.append((r, href))
    assert not bad, f'External links must have target="_blank" and rel containing "noopener": {bad[:8]}'


def test_no_inline_scripts_styles_or_handlers():
    bad = []
    for r, s in every_page():
        for sc in s.find_all('script'):
            if sc.get('src') is None and sc.get('type') != 'application/ld+json':
                bad.append((r, 'inline <script>'))
        if s.find('style'):
            bad.append((r, 'inline <style>'))
        for el in s.find_all(True):
            if 'style' in el.attrs:
                bad.append((r, f'style="" on <{el.name}>'))
            for attr in el.attrs:
                if attr.lower().startswith('on'):
                    bad.append((r, f'{attr}= on <{el.name}>'))
    assert not bad, f'The strict CSP forbids these: {sorted(set(bad))[:10]}'


def test_csp_meta_is_as_strict_as_before():
    for r, s in every_page():
        m = s.find('meta', attrs={'http-equiv': 'Content-Security-Policy'})
        assert m, f'{r}: the CSP meta tag is missing'
        csp = m['content']
        for want in ("default-src 'self'", "script-src 'self'", "style-src 'self'", "object-src 'none'", "base-uri 'none'", "form-action 'none'"):
            assert want in csp, f'{r}: CSP lost "{want}": {csp}'
        assert 'unsafe-inline' not in csp and 'unsafe-eval' not in csp and '*' not in csp, f'{r}: CSP got weaker: {csp}'
        assert not re.search(r'https?://', csp), f'{r}: CSP must not allow third-party hosts: {csp}'


def test_stylesheet_script_and_fonts_are_self_hosted():
    for r, s in every_page():
        for el in s.find_all(['link', 'script']):
            ref = el.get('href') or el.get('src') or ''
            assert not re.match(r'https?://(fonts\.|cdn|unpkg|cdnjs)', ref), f'{r}: third-party {ref} is not allowed'


# ---------------------------------------------------------------- 10. protected artifacts
def test_grave_machine_runtime_and_cv_in_the_build_match_the_manifest():
    auth = json.loads((ROOT / 'content/protected_artifacts.json').read_text())['artifacts']
    g, c = auth['grave_machine_runtime'], auth['academic_cv']
    run = DIST / g['output_path']
    assert run.is_file() and hashlib.sha256(run.read_bytes()).hexdigest() == g['sha256'], 'Grave-Machine runtime in the build is not byte-identical to the protected manifest'
    assert run.stat().st_size == g['size_bytes']
    cv = DIST / c['output_path']
    blob = hashlib.sha1(b'blob ' + str(cv.stat().st_size).encode() + b'\0' + cv.read_bytes()).hexdigest()
    assert cv.is_file() and blob == c['git_blob_sha1'], 'The CV in the build is not byte-identical to the protected manifest'
    assert (DIST / 'works/grave-machine/run/favicon').is_dir() or (run.parent / 'favicon').is_dir()


def test_login_vault_is_unchanged_from_main():
    vault = 'public/admin/login/vault.json'
    main = subprocess.run(['git', 'rev-parse', f'main:{vault}'], cwd=ROOT, capture_output=True, text=True)
    if main.returncode != 0:
        pytest.skip('branch "main" not available in this checkout')
    mine = subprocess.run(['git', 'hash-object', vault], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    assert mine == main.stdout.strip(), 'public/admin/login/vault.json differs from the one on main: the editor login must never change in this work'
    built = DIST / 'admin/login/vault.json'
    assert built.is_file() and built.read_bytes() == (ROOT / vault).read_bytes(), 'The built vault.json differs from the source file'


# ---------------------------------------------------------------- 11. weight
def referenced_stills(s, route):
    refs = set()
    for img in s.find_all('img'):
        if img.get('src'):
            refs.add(img['src'])
        for part in (img.get('srcset') or '').split(','):
            if part.strip():
                refs.add(part.split()[0])
    for src in s.find_all('source'):
        for part in (src.get('srcset') or '').split(','):
            if part.strip():
                refs.add(part.split()[0])
    for v in s.find_all('video'):
        if v.get('poster'):
            refs.add(v['poster'])
    out = []
    for ref in refs:
        if ref.startswith(('http:', 'https:', 'data:')):
            continue
        h = norm_href(route, ref)
        if h.startswith('/'):
            out.append(h)
    return out


def test_every_still_on_a_page_is_200_kb_or_less():
    heavy = []
    for r in S.CANONICAL:
        for ref in referenced_stills(soup_of(r), r):
            f = DIST / ref.split('#')[0].lstrip('/')
            if f.suffix.lower() in ('.webp', '.avif', '.jpg', '.jpeg', '.png') and f.is_file() and f.stat().st_size > 200 * 1024:
                heavy.append((r, ref, f.stat().st_size // 1024))
    assert not heavy, f'Stills over 200 KB (page, file, KB): {heavy}'


def test_flight_fonts_are_woff2_and_present():
    d = DIST / 'fonts/flight'
    files = sorted(d.glob('*')) if d.is_dir() else []
    assert len(files) >= 4, 'dist/fonts/flight needs the four subset web fonts (Bodoni Moda, Cormorant Garamond, DM Sans, IBM Plex Mono)'
    for f in files:
        assert f.suffix == '.woff2' and f.read_bytes()[:4] == b'wOF2', f'{f.name} must be a real woff2 file'
    assert (DIST / 'fonts/vazirmatn/Vazirmatn-wght.woff2').is_file(), 'Vazirmatn (full Persian set) must remain'


# ---------------------------------------------------------------- 12. content records
def test_works_content_matches_the_spec_order_and_flight_block():
    recs = sorted((json.loads(p.read_text(encoding='utf8')) for p in (ROOT / 'content/works').glob('*.json')), key=lambda x: x['order'])
    assert [r['order'] for r in recs] == list(range(1, 9)), f'Work orders must be 1..8, found {[r["order"] for r in recs]}'
    assert [r['slug'] for r in recs] == S.WORK_SLUGS, f'Work order must be {S.WORK_SLUGS}, found {[r["slug"] for r in recs]}'
    def strings(v):
        if isinstance(v, dict):
            for x in v.values():
                yield from strings(x)
        elif isinstance(v, list):
            for x in v:
                yield from strings(x)
        elif isinstance(v, str):
            yield v
    for rec, w in zip(recs, S.WORKS):
        fl = rec.get('flight')
        assert isinstance(fl, dict) and fl, f'{w["slug"]}: content record needs a "flight" block'
        vals = list(strings(fl))
        assert w['intro'] in vals, f'{w["slug"]}: flight block needs the exact introduction text'
        assert w['alt'] in vals, f'{w["slug"]}: flight block needs the exact image description "{w["alt"]}"'
        assert w['form'].casefold() in [v.casefold() for v in vals], f'{w["slug"]}: flight block needs the form "{w["form"]}"'
        assert rec['title'] == w['title'], f'{w["slug"]}: title should be {w["title"]!r}'
        assert norm_href('/', rec['live_url']) == norm_href('/', w['live']), f'{w["slug"]}: live_url should be {w["live"]}'


# ---------------------------------------------------------------- palette (tokens from the brief)
def _lum(h):
    v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    v = [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in v]
    return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]


def _cr(a, b):
    hi, lo = sorted([_lum(a), _lum(b)], reverse=True)
    return (hi + .05) / (lo + .05)


def test_flight_palette_clears_aa_contrast():
    C = S.CONTRAST
    assert _cr(C['ink'], C['paper']) >= 4.5 and _cr(C['red'], C['paper']) >= 4.5, 'Light field ink/red on paper must reach 4.5:1'
    for i, paper in enumerate(C['work_papers'], start=1):
        ink, red = (C['dark_ink'], C['dark_red']) if i in C['dark_works'] else (C['ink'], C['red'])
        assert _cr(ink, paper) >= 4.5, f'Work {i}: text on {paper} is below 4.5:1'
        assert _cr(red, paper) >= 4.5, f'Work {i}: red on {paper} is below 4.5:1'
