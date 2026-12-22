"""Broken-ink behaviour: the title list, the remembered pause, a still page at rest, the image viewer, reading without JS.

Hooks: details.title-index (summary, [data-titles-close], .ti-scrim), <html data-motion>, [data-motion-toggle],
a[data-zoom] + dialog.zoom, section.see. Server and browser fixtures come from conftest.py.
"""
import json
import re

import pytest

import flight_spec as S
from support import ROOT
from test_flight import MENU, RAF_COUNTER, open_page

pytestmark = pytest.mark.browser

LISTS = ['/', '/works/']
SUMMARY, LIST = 'details.title-index > summary', 'details.title-index'
WIDE, PHONE = (1440, 900), MENU
# Works has no title list on phones: its marks already read as a list there (a second one is deliberately not shown)
LIST_CASES = [pytest.param('/', WIDE, id='home-1440px'), pytest.param('/', PHONE, id='home-390px'),
              pytest.param('/works/', WIDE, id='works-1440px')]
AT_SUMMARY = "() => document.activeElement === document.querySelector('details.title-index > summary')"
# Records each click as it reaches the window, after every handler; then keeps the page where it is.
CATCH_CLICKS = """() => { window.__clicks = []; window.addEventListener('click', e => { const a = e.target.closest('a');
  if (a) { window.__clicks.push([a.getAttribute('href'), e.defaultPrevented]); e.preventDefault(); } }); }"""


def is_listed(page):
    return page.evaluate("() => document.querySelector('details.title-index').open")


def wait_listed(page, state):
    page.wait_for_function("want => document.querySelector('details.title-index').open === want", arg=state, timeout=3000)


# ------------------------------------------------------------------ the title list
@pytest.mark.parametrize('route,size', LIST_CASES)
def test_title_list_opens_in_view_alphabetical_and_escape_returns_focus(browser, server, route, size):
    o = open_page(browser, server, route, size)
    try:
        p = o.page
        p.locator(SUMMARY).focus(); p.keyboard.press('Enter'); wait_listed(p, True)
        names = [n.strip() for n in p.locator(f'{LIST} li a').all_inner_texts()]
        assert names == sorted((w['title'] for w in S.WORKS), key=str.casefold), f'{route}: titles should be alphabetical, got {names}'
        first = p.locator(f'{LIST} li a').first.bounding_box()
        assert first and first['y'] >= 0 and first['y'] + first['height'] <= size[1], f'{route}: the first title opens outside the window ({first})'
        p.keyboard.press('Escape'); wait_listed(p, False)
        assert p.evaluate(AT_SUMMARY), f'{route}: Escape must hand focus back to the control'
        assert not o.errors, o.errors
    finally:
        o.ctx.close()


@pytest.mark.parametrize('route', LISTS)
def test_title_list_outside_click_closes_and_still_reaches_the_link(browser, server, route):
    o = open_page(browser, server, route, WIDE)
    try:
        p = o.page
        p.evaluate(CATCH_CLICKS)
        p.locator(SUMMARY).click(); wait_listed(p, True)
        link = p.locator('nav[aria-label="Primary"] a', has_text='Contact')
        href = link.get_attribute('href')
        link.click(); wait_listed(p, False)
        assert p.evaluate('() => window.__clicks') == [[href, False]], f'{route}: the outside click must reach the link exactly once, not swallowed'
        p.reload()
        p.locator(SUMMARY).click(); wait_listed(p, True)
        p.locator('nav[aria-label="Primary"] a', has_text='Contact').click()
        p.wait_for_url(re.compile(r'/contact/(index\.html)?$'))
    finally:
        o.ctx.close()


def test_title_list_sheet_on_a_phone_closes_by_backdrop_and_close_button(browser, server):
    route = '/'
    o = open_page(browser, server, route, PHONE)
    try:
        p = o.page
        p.evaluate(CATCH_CLICKS)
        p.locator(SUMMARY).click(); wait_listed(p, True)
        p.mouse.click(PHONE[0] / 2, 8); wait_listed(p, False)
        assert p.evaluate('() => window.__clicks') == [], f'{route}: a tap on the backdrop must only dismiss'
        assert p.evaluate(AT_SUMMARY), f'{route}: the backdrop should hand focus back'
        p.locator(SUMMARY).click(); wait_listed(p, True)
        p.locator(f'{LIST} [data-titles-close]').click(); wait_listed(p, False)
        assert p.evaluate(AT_SUMMARY), f'{route}: Close should hand focus back'
    finally:
        o.ctx.close()


@pytest.mark.parametrize('route', LISTS)
def test_title_list_reopens_toggles_and_closes_when_focus_leaves(browser, server, route):
    o = open_page(browser, server, route, WIDE)
    try:
        p = o.page
        s = p.locator(SUMMARY)
        s.focus(); p.keyboard.press('Enter'); wait_listed(p, True)
        p.keyboard.press('Escape'); p.keyboard.press('Enter')  # reopen while the exit is still fading
        p.wait_for_timeout(350)
        assert is_listed(p), f'{route}: reopening must cancel the pending exit'
        assert p.evaluate("() => !document.querySelector('details.title-index nav').inert"), f'{route}: the reopened list is inert'
        s.click(); wait_listed(p, False)
        s.click(); wait_listed(p, True)
        for _ in range(len(S.WORKS) + 3):
            p.keyboard.press('Tab')
        wait_listed(p, False)
    finally:
        o.ctx.close()


@pytest.mark.parametrize('route,size', LIST_CASES)
def test_back_restores_the_open_list_focused_title_and_scroll(browser, server, route, size):
    o = open_page(browser, server, route, (size[0], 560))
    try:
        p = o.page
        p.locator(SUMMARY).scroll_into_view_if_needed()
        p.locator(SUMMARY).click(); wait_listed(p, True)
        target = p.locator(f'{LIST} li a', has_text='Power Outage')
        target.scroll_into_view_if_needed()
        y = p.evaluate('() => window.scrollY')
        target.click()
        p.wait_for_url(re.compile(r'/works/power-outage/(index\.html)?$'))
        p.go_back()
        p.wait_for_function("() => { const a = document.activeElement; return !!a && !!a.closest('details.title-index[open]') && a.getAttribute('href') === '/works/power-outage/'; }")
        assert abs(p.evaluate('() => window.scrollY') - y) <= 2, f'{route}: Back should restore the scroll position {y}'
    finally:
        o.ctx.close()


def test_works_on_a_phone_shows_the_marks_and_no_second_list(browser, server):
    o = open_page(browser, server, '/works/', PHONE)
    try:
        assert not o.page.locator(SUMMARY).is_visible(), 'a second list of titles is shown under the first'
        for w in S.WORKS:
            assert o.page.locator(f'a.mark[href="{w["route"]}"]').is_visible(), f'{w["title"]} is not listed'
    finally:
        o.ctx.close()


# ------------------------------------------------------------------ motion: remembered, and still at rest
def motion(page):
    return page.evaluate("() => document.documentElement.getAttribute('data-motion')")


def test_pause_is_remembered_across_pages(browser, server):
    o = open_page(browser, server, '/', WIDE)
    try:
        p = o.page
        assert motion(p) == 'on'
        p.locator('[data-motion-toggle]').click()
        assert motion(p) == 'paused' and p.evaluate("() => localStorage.getItem('tbbf-motion')") == 'paused'
        p.goto(server + '/works/winter-road/')
        assert motion(p) == 'paused', 'a work page must honour the remembered pause'
        p.goto(server + '/works/')
        tog = p.locator('[data-motion-toggle]')
        assert motion(p) == 'paused' and tog.inner_text().strip() == S.RESUME and tog.get_attribute('aria-pressed') == 'true'
        tog.click()
        p.goto(server + '/')
        assert motion(p) == 'on' and p.locator('[data-motion-toggle]').inner_text().strip() == S.PAUSE
    finally:
        o.ctx.close()


@pytest.mark.parametrize('mode', ['idle', 'paused', 'reduced'])
@pytest.mark.parametrize('route', ['/', '/works/', '/works/winter-road/', '/about/', '/practice/'])
def test_no_animation_frames_when_idle_paused_or_reduced(browser, server, route, mode):
    init = RAF_COUNTER + (";localStorage.setItem('tbbf-motion','paused')" if mode == 'paused' else '')
    kw = {'reduced_motion': 'reduce'} if mode == 'reduced' else {}
    o = open_page(browser, server, route, WIDE, init_script=init, **kw)
    try:
        p = o.page
        assert motion(p) == {'idle': 'on', 'paused': 'paused', 'reduced': 'reduced'}[mode]
        p.wait_for_timeout(1500)
        before = p.evaluate('() => window.__raf')
        if mode != 'idle':
            for x, y in [(200, 200), (1100, 700), (700, 300)]:
                p.mouse.move(x, y); p.wait_for_timeout(80)
        p.wait_for_timeout(600)
        assert p.evaluate('() => window.__raf') == before, f'{route} ({mode}): animation frames are still being requested'
        running = p.evaluate("() => document.getAnimations().filter(a => a.playState === 'running').length")
        assert running == 0, f'{route} ({mode}): {running} animations are still running'
    finally:
        o.ctx.close()


# ------------------------------------------------------------------ the viewer
ZOOM_OPEN = "() => !!document.querySelector('dialog.zoom[open]')"
FOCUS_ON_FIRST = "() => document.activeElement === document.querySelector('a[data-zoom]')"


@pytest.mark.parametrize('route,size', [(w['route'], WIDE) for w in S.WORKS] + [('/works/winter-road/', PHONE)],
                         ids=[w['slug'] for w in S.WORKS] + ['winter-road-390px'])
def test_full_image_viewer_opens_closes_and_returns_focus(browser, server, route, size):
    o = open_page(browser, server, route, size)
    try:
        p = o.page
        link = p.locator('a[data-zoom]').first
        url = p.url
        link.focus(); p.keyboard.press('Enter')
        p.wait_for_function(ZOOM_OPEN)
        p.wait_for_function("() => { const i = document.querySelector('dialog.zoom img'); return i && i.complete && i.naturalWidth > 0 && !!i.alt; }")
        assert p.evaluate("() => !!document.activeElement.closest('dialog.zoom')"), f'{route}: focus should move into the viewer'
        p.keyboard.press('Escape')
        p.wait_for_function(f'() => !({ZOOM_OPEN})()')
        assert p.evaluate(FOCUS_ON_FIRST), f'{route}: after Escape focus must return to "Full image"'
        link.click(); p.wait_for_function(ZOOM_OPEN)
        p.locator('dialog.zoom button', has_text='Close').click()
        p.wait_for_function(f'() => !({ZOOM_OPEN})()')
        assert p.evaluate(FOCUS_ON_FIRST), f'{route}: after Close focus must return to "Full image"'
        assert p.url == url and not o.errors, (p.url, o.errors)
    finally:
        o.ctx.close()


@pytest.mark.parametrize('size', [WIDE, PHONE], ids=['1440px', '390px'])
def test_hamlet_ending_loads_only_when_opened(browser, server, size):
    frames = json.loads((ROOT / 'content/works/hamlet-pop-upper.json').read_text(encoding='utf8'))['see_inside']['frames']
    endings = [f for f in frames if f.get('reveal')]
    assert endings, 'Hamlet Pop-Upper needs its ending behind "Show the ending"'
    f = endings[0]
    name = f['image'] if size == WIDE else f.get('mobile_image') or f['image']
    ctx = browser.new_context(viewport={'width': size[0], 'height': size[1]})
    ctx.set_default_timeout(5000)
    p = ctx.new_page()
    seen = []
    p.on('request', lambda r: seen.append(r.url))
    try:
        p.goto(server + '/works/hamlet-pop-upper/', wait_until='load')
        for _ in range(30):
            p.mouse.wheel(0, size[1]); p.wait_for_timeout(50)
        p.wait_for_timeout(400)
        assert not [u for u in seen if u.endswith('/' + name)], f'{name} was fetched before the ending was opened'
        with p.expect_request(lambda r: r.url.endswith('/' + name)):
            p.locator('section.see summary', has_text='Show the ending').click()
        assert p.locator('section.see details[open] img').is_visible()
    finally:
        ctx.close()


# ------------------------------------------------------------------ everything readable without JavaScript
OPEN_ALL_JS = "() => document.querySelectorAll('main details').forEach(d => d.open = true)"
UNREADABLE_JS = """() => {
  const out = []; let n = 0; const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let t = walk.nextNode(); t; t = walk.nextNode()) {
    const el = t.parentElement; n++;
    if (!t.textContent.trim() || el.closest('svg,script,noscript,template,button,.ti-head,[data-to-contents],dialog:not([open]),[hidden]')) continue;
    const r = document.createRange(); r.selectNodeContents(t);
    const box = [...r.getClientRects()].some(b => b.width > 0 && b.height > 0);
    if (!box || !el.checkVisibility({opacityProperty: true, visibilityProperty: true})) out.push(n + ': ' + t.textContent.trim().slice(0, 40));
  }
  return out;
}"""


@pytest.mark.parametrize('route', S.CANONICAL)
def test_everything_is_readable_without_javascript(browser, server, route):
    hidden = []
    for size in (WIDE, PHONE):
        o = open_page(browser, server, route, size, java_script_enabled=False)
        try:
            o.page.wait_for_timeout(700)  # let CSS arrival finish
            hidden.append(set(o.page.evaluate(UNREADABLE_JS)))
            o.page.evaluate(OPEN_ALL_JS)
            hidden.append(set(o.page.evaluate(UNREADABLE_JS)))
        finally:
            o.ctx.close()
    # a line written separately for wide and narrow is fine; text that neither width shows is not
    never = sorted(set.intersection(*hidden))
    assert not never, f'{route} without JavaScript: text that can never be read: {never[:8]}'


@pytest.mark.parametrize('route,size', LIST_CASES)
def test_title_list_is_a_working_native_disclosure_without_javascript(browser, server, route, size):
    o = open_page(browser, server, route, size, java_script_enabled=False)
    try:
        p = o.page
        p.locator(SUMMARY).click()
        for w in S.WORKS:
            assert p.locator(f'{LIST} li a[href="{w["route"]}"]').is_visible(), f'{route}: {w["title"]} is not readable in the list'
        p.locator(f'{LIST} li a', has_text='Winter Road').click()
        p.wait_for_url(re.compile(r'/works/winter-road/(index\.html)?$'))
    finally:
        o.ctx.close()


def test_floating_contents_shortcut_is_only_an_extra_without_javascript(browser, server):
    """"Contents \u2191" floats in only with scripts (left out above); without them the contents stay linked."""
    o = open_page(browser, server, S.WRITING, WIDE, java_script_enabled=False)
    try:
        assert o.page.locator('a[href="#contents"]:not([data-to-contents])').first.is_visible()
        assert o.page.locator('#contents').is_visible()
    finally:
        o.ctx.close()
