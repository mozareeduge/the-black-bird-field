"""Flight browser acceptance (Playwright sync API, headless Chromium) against the built site in DIST.

Hooks relied on: [data-field] with data-motion="running|paused|reduced", [data-motion-toggle], a.mark,
[data-menu-open] + dialog#site-menu, [data-source-open] + dialog#source-01, nav[aria-label="Primary"].
"""
import http.server, io, os, re, socketserver, threading
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

import flight_spec as S
from support import DIST

pytestmark = pytest.mark.browser

WIDTHS = [(1440, 900), (390, 844), (320, 700)]
MENU = (390, 844)


# ------------------------------------------------------------------ fixtures
class Handler(http.server.SimpleHTTPRequestHandler):
    """Static server that answers unknown paths with 404.html and a real 404 status, like GitHub Pages."""

    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(DIST), **k)

    def log_message(self, *a):
        pass

    def send_head(self):
        path = self.translate_path(self.path)
        if os.path.isfile(path) or (os.path.isdir(path) and os.path.isfile(os.path.join(path, 'index.html'))):
            return super().send_head()
        nf = DIST / '404.html'
        body = nf.read_bytes() if nf.is_file() else b'Not found'
        self.send_response(404)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        return io.BytesIO(body)


class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True


@pytest.fixture(scope='session')
def server():
    with Server(('127.0.0.1', 0), Handler) as httpd:
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        yield f'http://127.0.0.1:{httpd.server_address[1]}'
        httpd.shutdown()


@pytest.fixture(scope='session')
def browser():
    with sync_playwright() as pw:
        system = Path('/usr/bin/chromium')
        b = pw.chromium.launch(headless=True, executable_path=str(system), args=['--no-sandbox']) if system.exists() else pw.chromium.launch(headless=True)
        yield b
        b.close()


class Opened:
    def __init__(self, ctx, page, errors, response):
        self.ctx, self.page, self.errors, self.response = ctx, page, errors, response


def open_page(browser, server, route, size=(1440, 900), wait='load', init_script=None, **ctx_kw):
    ctx = browser.new_context(viewport={'width': size[0], 'height': size[1]}, **ctx_kw)
    ctx.set_default_timeout(5000)
    page = ctx.new_page()
    errors = []
    page.on('pageerror', lambda e: errors.append(f'script error: {e}'))
    page.on('console', lambda m: errors.append(f'console error: {m.text}') if m.type == 'error' else None)
    page.on('response', lambda r: errors.append(f'{r.status} for {r.url}') if r.status >= 400 and r.url.startswith(server) and not r.url.endswith(route) else None)
    if init_script:
        page.add_init_script(init_script)
    resp = page.goto(server + route, wait_until=wait)
    return Opened(ctx, page, errors, resp)


# ------------------------------------------------------------------ in-page probes
OVERFLOW_JS = "() => ({sw: document.scrollingElement.scrollWidth, iw: window.innerWidth})"

OVERLAP_JS = """() => {
  const vis = el => { const cs = getComputedStyle(el); if (cs.visibility === 'hidden' || cs.display === 'none') return false; const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
  const closed = el => { const d = el.closest('dialog'); return d && !d.open; };
  const h1 = document.querySelector('h1');
  const textRects = el => { const g = document.createRange(); g.selectNodeContents(el); return [...g.getClientRects()].filter(r => r.width > 1 && r.height > 1); };
  const inter = (a, b) => Math.min(a.right, b.right) - Math.max(a.left, b.left) > 2 && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 2;
  const out = [];
  const hr = textRects(h1);
  const cands = [...document.querySelectorAll('header a, header button, nav a, a.mark, [data-motion-toggle]')].filter(el => vis(el) && !closed(el) && !h1.contains(el) && !el.contains(h1));
  for (const c of cands) for (const a of textRects(c)) for (const b of hr) if (inter(a, b)) out.push('"' + c.textContent.trim().slice(0, 30) + '" overlaps the title');
  const marks = [...document.querySelectorAll('a.mark')].filter(vis);
  for (let i = 0; i < marks.length; i++) for (let j = i + 1; j < marks.length; j++)
    if (inter(marks[i].getBoundingClientRect(), marks[j].getBoundingClientRect())) out.push('red marks "' + marks[i].textContent.trim() + '" and "' + marks[j].textContent.trim() + '" overlap');
  const hb = h1.getBoundingClientRect(); const cs = getComputedStyle(h1);
  return {out, h1: {w: hb.width, h: hb.height, visible: cs.visibility !== 'hidden' && cs.display !== 'none' && +cs.opacity > 0}, count: document.querySelectorAll('h1').length};
}"""

PROBE_JS = """() => {
  const f = document.querySelector('[data-field]'); if (!f) return null;
  const h = s => { let x = 0; for (let i = 0; i < s.length; i++) x = (x * 31 + s.charCodeAt(i)) | 0; return x; };
  const cv = [...f.querySelectorAll('canvas')].map(c => { try { return c.toDataURL().slice(-80) } catch (e) { return 'x' } }).join('|');
  return {sig: h(f.outerHTML) + ':' + h(cv), css: document.getAnimations().filter(a => a.playState === 'running').length, motion: f.getAttribute('data-motion'), raf: window.__raf || 0};
}"""

RAF_COUNTER = "(() => { const o = window.requestAnimationFrame.bind(window); window.__raf = 0; window.requestAnimationFrame = function (cb) { window.__raf++; return o(cb); }; })()"


def probe(page):
    r = page.evaluate(PROBE_JS)
    assert r is not None, 'The field element [data-field] is missing on ' + page.url
    return r


def is_animating(page, ms=500):
    a = probe(page); page.wait_for_timeout(ms); b = probe(page)
    return a['sig'] != b['sig'] or b['css'] > 0 or b['raf'] > a['raf']


def in_dialog(page, dialog_id):
    return page.evaluate("id => !!document.activeElement && !!document.activeElement.closest('dialog#' + id)", dialog_id)


def is_open(page, dialog_id):
    return page.evaluate("id => { const d = document.getElementById(id); return !!d && (d.open || d.matches(':modal')) }", dialog_id)


# ------------------------------------------------------------------ every route, three widths
@pytest.mark.parametrize('route', S.CANONICAL)
@pytest.mark.parametrize('size', WIDTHS, ids=[f'{w}px' for w, _ in WIDTHS])
def test_route_loads_without_overflow_overlap_or_errors(browser, server, route, size):
    o = open_page(browser, server, route, size)
    try:
        assert o.response.status == 200, f'{route} answered HTTP {o.response.status}, expected 200'
        o.page.wait_for_timeout(250)
        m = o.page.evaluate(OVERFLOW_JS)
        assert m['sw'] <= m['iw'] + 1, f'{route} at {size[0]}px scrolls sideways: content is {m["sw"]}px wide in a {m["iw"]}px window'
        info = o.page.evaluate(OVERLAP_JS)
        assert info['count'] == 1, f'{route}: found {info["count"]} h1 elements, expected 1'
        assert info['h1']['visible'] and info['h1']['w'] > 0 and info['h1']['h'] > 0, f'{route} at {size[0]}px: the h1 is not visible ({info["h1"]})'
        assert not info['out'], f'{route} at {size[0]}px: text collides: {info["out"]}'
        assert not o.errors, f'{route} at {size[0]}px logged problems: {o.errors}'
    finally:
        o.ctx.close()


# ------------------------------------------------------------------ 404
def test_unknown_address_shows_the_missing_page_with_404_status_and_both_exits_work(browser, server):
    o = open_page(browser, server, '/no/such/page/', (1440, 900))
    try:
        assert o.response.status == 404, f'An unknown address must answer HTTP 404, got {o.response.status}'
        text = o.page.inner_text('body')
        for want in ('The page', 'is missing.', S.MISSING['body']):
            assert want in ' '.join(text.split()), f'The 404 page is missing the copy "{want}"'
        sheets = o.page.evaluate("() => [...document.querySelectorAll('link[rel=stylesheet]')].map(l => !!l.sheet)")
        assert sheets and all(sheets), '404 page: the stylesheet did not load from a deep address (asset URLs must be root-absolute)'
        # The arrow is aria-hidden, so the link's accessible name is "Field"; its visible text is "← Field".
        o.page.locator('footer a', has_text='← Field').first.click()
        o.page.wait_for_url(server + '/')
        o.page.goto(server + '/no/such/page/')
        o.page.get_by_role('link', name='All works').first.click()
        o.page.wait_for_url(server + '/works/')
    finally:
        o.ctx.close()


# ------------------------------------------------------------------ keyboard
def test_tab_order_starts_with_skip_link_wordmark_then_nav(browser, server):
    o = open_page(browser, server, '/', (1440, 900))
    try:
        seen = []
        for _ in range(8):
            o.page.keyboard.press('Tab')
            seen.append(' '.join(o.page.evaluate("() => document.activeElement.textContent || document.activeElement.tagName").split()))
        want = ['Skip to content', 'The Black Bird Field', *[n for n, _ in S.NAV]]
        assert [x.startswith(w) for x, w in zip(seen, want)] == [True] * 8, f'The first Tab stops should be {want}, got {seen}'
        o.page.reload(); o.page.keyboard.press('Tab')
        skip = o.page.get_by_role('link', name='Skip to content')
        box = skip.bounding_box()
        assert box and box['width'] > 0 and 0 <= box['y'] < 200, 'The skip link must become visible on screen when focused'
        o.page.keyboard.press('Enter')
        assert o.page.evaluate("() => document.activeElement === document.querySelector('main') || !!document.activeElement.closest('main') || location.hash.length > 1"), 'Activating "Skip to content" should move to the main content'
    finally:
        o.ctx.close()


def test_menu_button_is_only_shown_on_small_screens(browser, server):
    big = open_page(browser, server, '/works/', (1440, 900))
    small = open_page(browser, server, '/works/', MENU)
    try:
        assert not big.page.locator('[data-menu-open]').is_visible(), 'At 1440px the "Menu" button should be hidden and the full nav shown'
        assert big.page.locator('nav[aria-label="Primary"] a', has_text='Contact').is_visible(), 'At 1440px the nav links must be visible'
        assert small.page.locator('[data-menu-open]').is_visible(), 'At 390px the "Menu" button must be visible'
        assert not small.page.locator('nav[aria-label="Primary"] a', has_text='Contact').is_visible(), 'At 390px the inline nav should collapse into the menu'
    finally:
        big.ctx.close(); small.ctx.close()


@pytest.mark.parametrize('route', ['/', '/works/winter-road/', S.WRITING])
def test_mobile_menu_opens_traps_focus_and_restores_it(browser, server, route):
    o = open_page(browser, server, route, MENU)
    try:
        page = o.page
        btn = page.locator('[data-menu-open]').first
        btn.focus(); page.keyboard.press('Enter')
        page.wait_for_function("() => { const d = document.getElementById('site-menu'); return d && (d.open || d.matches(':modal')) }", timeout=3000)
        assert in_dialog(page, 'site-menu'), 'After opening the menu, keyboard focus must be inside it'
        for i in range(14):
            page.keyboard.press('Tab')
            assert in_dialog(page, 'site-menu'), f'Tab #{i + 1} escaped the open menu: focus must stay inside while it is open'
        for i in range(14):
            page.keyboard.press('Shift+Tab')
            assert in_dialog(page, 'site-menu'), f'Shift+Tab #{i + 1} escaped the open menu'
        page.keyboard.press('Escape')
        page.wait_for_timeout(150)
        assert not is_open(page, 'site-menu'), 'Escape must close the menu'
        assert btn.evaluate('el => document.activeElement === el'), 'After closing the menu, focus must return to the "Menu" button'
        btn.click()
        page.get_by_role('button', name='Close').first.click()
        assert not is_open(page, 'site-menu'), 'The "Close" button must close the menu'
        assert btn.evaluate('el => document.activeElement === el'), 'After "Close", focus must return to the "Menu" button'
        btn.click()
        page.locator('dialog#site-menu a', has_text='← Field').click()
        page.wait_for_url(re.compile(re.escape(server) + r'/(index\.html)?$'))  # relative links land on /index.html (same page)
    finally:
        o.ctx.close()


@pytest.mark.parametrize('size', [(1440, 900), MENU], ids=['1440px', '390px'])
def test_source_citation_opens_and_returns_focus_to_source_01(browser, server, size):
    o = open_page(browser, server, S.WRITING, size)
    try:
        page = o.page
        src = page.locator('[data-source-open]').first
        src.scroll_into_view_if_needed(); src.focus(); page.keyboard.press('Enter')
        page.wait_for_function("() => { const d = document.getElementById('source-01'); return d && (d.open || d.matches(':modal')) }", timeout=3000)
        dlg = page.locator('dialog#source-01')
        assert dlg.is_visible(), 'Activating "Source 01" must show the citation'
        assert 'Glassfrogs Conceal Blood in Their Liver to Maintain Transparency' in dlg.inner_text(), 'The citation panel must show the paper title'
        assert in_dialog(page, 'source-01'), 'Focus must move into the citation when it opens'
        page.keyboard.press('Escape'); page.wait_for_timeout(150)
        assert not is_open(page, 'source-01'), 'Escape must close the citation'
        assert src.evaluate('el => document.activeElement === el'), 'After Escape, focus must return to "Source 01"'
        src.click()
        page.wait_for_function("() => document.getElementById('source-01').open")
        dlg.get_by_text('Back to poem').first.click(); page.wait_for_timeout(150)
        assert not is_open(page, 'source-01'), '"Back to poem" must close the citation'
        assert src.evaluate('el => document.activeElement === el'), 'After "Back to poem", focus must return to "Source 01"'
    finally:
        o.ctx.close()


# ------------------------------------------------------------------ motion
@pytest.mark.parametrize('route', ['/', '/works/'])
def test_reduced_motion_freezes_the_field_from_first_paint(browser, server, route):
    o = open_page(browser, server, route, (1440, 900), reduced_motion='reduce', init_script=RAF_COUNTER)
    try:
        p = o.page
        first = probe(p)
        assert first is not None, f'{route}: the field element [data-field] is missing'
        assert first['css'] == 0, f'{route}: a CSS animation is already running with reduced motion on'
        assert first['motion'] == 'reduced', f'{route}: [data-field] must say data-motion="reduced" when the visitor asks for reduced motion (found {first["motion"]!r})'
        p.wait_for_timeout(300)
        assert not is_animating(p, 600), f'{route}: something in the field still moves with reduced motion on (changed markup, running CSS animation or requestAnimationFrame loop)'
        assert p.locator('[data-motion-toggle]').count() == 1, f'{route}: the pause control must still exist'
    finally:
        o.ctx.close()


@pytest.mark.parametrize('route', ['/', '/works/'])
def test_reduced_motion_holds_even_without_javascript(browser, server, route):
    o = open_page(browser, server, route, (1440, 900), reduced_motion='reduce', java_script_enabled=False)
    try:
        assert o.page.evaluate("() => document.getAnimations().filter(a => a.playState === 'running').length") == 0, \
            f'{route}: CSS animations run before/without scripts although the visitor asked for reduced motion'
    finally:
        o.ctx.close()


@pytest.mark.parametrize('route', ['/', '/works/'])
def test_pause_control_toggles_the_birds(browser, server, route):
    o = open_page(browser, server, route, (1440, 900), init_script=RAF_COUNTER)
    try:
        p = o.page
        tog = p.locator('[data-motion-toggle]').first
        assert tog.inner_text().strip().startswith('Pause birds'), f'{route}: the control should read "Pause birds" while birds move, reads {tog.inner_text()!r}'
        p.wait_for_timeout(400)
        assert probe(p)['motion'] == 'running', f'{route}: [data-field] should say data-motion="running" when motion is allowed'
        assert is_animating(p), f'{route}: the birds do not move although motion is allowed'
        tog.click(); p.wait_for_timeout(200)
        assert tog.inner_text().strip().startswith('Resume birds'), f'{route}: after pausing, the control must read "Resume birds"'
        assert probe(p)['motion'] == 'paused', f'{route}: after pausing, data-motion must be "paused"'
        assert not is_animating(p), f'{route}: the birds keep moving after "Pause birds"'
        tog.click(); p.wait_for_timeout(200)
        assert tog.inner_text().strip().startswith('Pause birds') and probe(p)['motion'] == 'running', f'{route}: "Resume birds" must start the birds again'
        assert is_animating(p), f'{route}: the birds did not resume'
    finally:
        o.ctx.close()


HIDE_JS = """() => { Object.defineProperty(document, 'hidden', {configurable: true, get: () => true});
  Object.defineProperty(document, 'visibilityState', {configurable: true, get: () => 'hidden'});
  document.dispatchEvent(new Event('visibilitychange')); }"""
SHOW_JS = """() => { Object.defineProperty(document, 'hidden', {configurable: true, get: () => false});
  Object.defineProperty(document, 'visibilityState', {configurable: true, get: () => 'visible'});
  document.dispatchEvent(new Event('visibilitychange')); }"""


@pytest.mark.parametrize('route', ['/', '/works/'])
def test_hidden_tab_stops_the_animation_loop(browser, server, route):
    o = open_page(browser, server, route, (1440, 900), init_script=RAF_COUNTER)
    try:
        p = o.page
        p.wait_for_timeout(400)
        assert is_animating(p), f'{route}: the birds should be moving before the tab is hidden'
        p.evaluate(HIDE_JS); p.wait_for_timeout(300)
        assert probe(p)['motion'] == 'paused', f'{route}: when the tab is hidden, [data-field] must switch to data-motion="paused"'
        assert not is_animating(p, 600), f'{route}: the field keeps animating (or requesting animation frames) while the tab is hidden'
        p.evaluate(SHOW_JS); p.wait_for_timeout(300)
        assert probe(p)['motion'] == 'running', f'{route}: when the tab is visible again the birds should resume (unless the visitor paused them)'
        assert is_animating(p), f'{route}: the birds did not resume after the tab became visible'
    finally:
        o.ctx.close()


# ------------------------------------------------------------------ no JavaScript
def test_without_javascript_titles_are_reachable(browser, server):
    o = open_page(browser, server, '/', (1440, 900), java_script_enabled=False)
    try:
        p = o.page
        for name, href in S.HOME_MARKS:
            link = p.locator(f'a[href="{href}"]', has_text=name)
            assert link.count() >= 1, f'Home without JavaScript: "{name}" is not a link to {href}'
        o.page.goto(server + '/works/')
        for w in S.WORKS:
            assert p.locator(f'a[href="{w["route"]}"]', has_text=w['title']).count() >= 1, f'Works without JavaScript: "{w["title"]}" is not a link'
        for route in S.CANONICAL:
            p.goto(server + route)
            h1 = p.locator('h1')
            assert h1.count() == 1 and h1.inner_text().strip(), f'{route} without JavaScript: the h1 is missing or empty'
            assert h1.bounding_box()['width'] > 0, f'{route} without JavaScript: the h1 has no size'
    finally:
        o.ctx.close()


# ------------------------------------------------------------------ fonts blocked
@pytest.mark.parametrize('route', ['/', '/works/winter-road/', S.WRITING])
def test_titles_survive_blocked_web_fonts(browser, server, route):
    ctx = browser.new_context(viewport={'width': 1440, 'height': 900})
    ctx.set_default_timeout(5000)
    ctx.route('**/fonts/**', lambda r: r.abort())
    p = ctx.new_page()
    try:
        p.goto(server + route, wait_until='load')
        p.wait_for_timeout(300)
        info = p.evaluate(OVERLAP_JS)
        assert info['h1']['visible'] and info['h1']['w'] > 0 and info['h1']['h'] > 0, f'{route} with fonts blocked: the h1 is hidden or empty ({info["h1"]})'
        m = p.evaluate(OVERFLOW_JS)
        assert m['sw'] <= m['iw'] + 1, f'{route} with fonts blocked: page scrolls sideways ({m})'
        assert not info['out'], f'{route} with fonts blocked: text collides: {info["out"]}'
    finally:
        ctx.close()


# ------------------------------------------------------------------ zoom / large text
CLIP_JS = """() => {
  const bad = [];
  const iw = window.innerWidth;
  for (const el of document.querySelectorAll('main h1, main h2, main p, main a, main button, footer a, header a, header button')) {
    const cs = getComputedStyle(el); if (cs.display === 'none' || cs.visibility === 'hidden') continue;
    if (el.closest('dialog:not([open])')) continue;
    const r = el.getBoundingClientRect(); if (r.width === 0 || r.height === 0) continue;
    if (r.right > iw + 1 || r.left < -1) bad.push((el.textContent || el.tagName).trim().slice(0, 30) + ' sticks out of the window');
    if (['hidden', 'clip'].includes(cs.overflowX) && el.scrollWidth > el.clientWidth + 1 && cs.display !== 'inline') bad.push((el.textContent || '').trim().slice(0, 30) + ' is cut off');
  }
  return bad;
}"""


@pytest.mark.parametrize('route', ['/contact/', '/works/winter-road/'])
def test_200_percent_zoom_has_no_sideways_scroll_or_clipping(browser, server, route):
    # 200% browser zoom of a 1440x940 window is a 720x470 CSS-pixel window at device scale factor 2.
    o = open_page(browser, server, route, (720, 470), device_scale_factor=2)
    try:
        m = o.page.evaluate(OVERFLOW_JS)
        assert m['sw'] <= m['iw'] + 1, f'{route} at 200% zoom scrolls sideways ({m})'
        assert not o.page.evaluate(CLIP_JS), f'{route} at 200% zoom: {o.page.evaluate(CLIP_JS)}'
    finally:
        o.ctx.close()


@pytest.mark.parametrize('route', ['/contact/', '/works/winter-road/'])
def test_large_text_lets_the_page_grow_instead_of_clipping(browser, server, route):
    o = open_page(browser, server, route, (390, 844))
    try:
        o.page.evaluate("() => { document.documentElement.style.fontSize = '200%'; }")
        o.page.wait_for_timeout(200)
        m = o.page.evaluate(OVERFLOW_JS)
        assert m['sw'] <= m['iw'] + 1, f'{route} with 200% text scrolls sideways ({m})'
        bad = o.page.evaluate(CLIP_JS)
        assert not bad, f'{route} with 200% text: {bad}'
    finally:
        o.ctx.close()


# ------------------------------------------------------------------ deep links
@pytest.mark.parametrize('size', [(1440, 900), MENU], ids=['1440px', '390px'])
@pytest.mark.parametrize('route,frag', [(S.WRITING, 'poem-3'), (S.WRITING, 'contents'), (S.WRITING, 'sources'), (S.RESEARCH, 'method'), (S.RESEARCH, 'hosting')])
def test_deep_link_scrolls_the_target_into_view_on_first_load(browser, server, route, frag, size):
    o = open_page(browser, server, f'{route}#{frag}', size)
    try:
        o.page.wait_for_timeout(500)
        r = o.page.evaluate("""f => { const el = document.getElementById(f); if (!el) return null;
          const b = el.getBoundingClientRect(); const h = document.querySelector('header'); const hc = h ? getComputedStyle(h) : null;
          const pinned = hc && (hc.position === 'fixed' || hc.position === 'sticky');
          return {top: b.top, bottom: b.bottom, vh: window.innerHeight, header: pinned ? h.getBoundingClientRect().bottom : 0}; }""", frag)
        assert r is not None, f'{route}#{frag}: there is no element with id="{frag}"'
        assert r['top'] < r['vh'] and r['bottom'] > 0, f'{route}#{frag}: the target is not in the window after load (top {r["top"]:.0f}px, window {r["vh"]}px)'
        assert r['top'] >= r['header'] - 2, f'{route}#{frag}: the target is hidden under the fixed header (top {r["top"]:.0f}px, header ends {r["header"]:.0f}px)'
        assert r['top'] < r['vh'] * 0.6, f'{route}#{frag}: the target should be near the top of the window, is at {r["top"]:.0f}px'
    finally:
        o.ctx.close()
