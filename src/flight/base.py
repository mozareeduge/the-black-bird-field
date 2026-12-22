"""Flight shared building blocks: document shell, header + menu, footer navigation, links, titles, JSON-LD.

Every Flight page is built from these. Public API (stable; other lanes call it):

    href(prefix, route)                      route '' | 'works' | 'works/<slug>' ... -> relative file link, or '/works/' when prefix == '/'
    site_href(url, prefix)                   '/works/x/' (site route) -> same as href; https URLs pass through
    page_title(site, name=None)              'Name · The Black Bird Field'; None -> 'The Black Bird Field · Mozare' (Home)
    link(url, label, *, prefix, arrow=None, cls='')
                                             internal link, or external (new tab, rel, hidden "(Opens in a new tab)") for https URLs.
                                             arrow None -> '↗' external, '↓' for '#anchor', '→' otherwise; arrow='' -> none.
    red_mark(label, url, *, prefix, cls='')  ringed-square mark + mono label (a link)
    kicker(*parts, cls='')                   '<p class="kicker">PRACTICE / 01</p>' (separators are decorative)
    display_title(line1, line2=None, *, tag='h1', cls='')
                                             ONE heading; line 1 roman, line 2 italic (Bodoni Moda)
    footer_nav(prefix, prev=None, nxt=None)  '← X' left, 'Y →' right (red). Each is (label, route_or_url), a plain string (not a link) or None
    header(prefix, current, site, lang='en') skip link + header + nav + mobile menu dialog
    person_jsonld(site)                      schema.org Person (Mohammad Zare / Mozare) as a dict
    document(...)                            the whole <html> string (see its docstring)
    share(site, key)                         {og_image, og_alt} for document(**share(site, "contact")) once public/assets/share/<key>.jpg exists
    PAPERS                                   valid values of document(paper=...)
    work_paper(order)                        'w1'..'w8' for the work with that order (cycles after the eighth)
    kern_w(text)                             escape + wrap a leading capital W (CSS closes Bodoni's gap after it)
    screen(kicker_html=, title_html=, lede=, actions=, art=, cls=)   the generic Flight screen section

Colour/paper: a page chooses its paper with document(paper='cream'|'practice'|'about'|'contact'|'research'|'reading'|'w1'..'w8').
It sets <body data-paper="..."> and public/css/00-tokens.css maps that to --paper/--ink/--red (dark papers w1, w2, w4, w7
flip ink and red). Nothing in a page body ever needs an inline style (the CSP forbids it).
"""
from __future__ import annotations

import json
from pathlib import Path

from renderers import esc, path_prefix, site_href as _site_href

NEW_TAB = "Opens in a new tab"


def work_paper(order: int) -> str:
    """Paper key for the work with this order (1..8 have their own; a ninth and later work cycle through them)."""
    return f"w{(order - 1) % 8 + 1}"


PAPERS = ("cream", "practice", "about", "contact", "research", "reading", "w1", "w2", "w3", "w4", "w5", "w6", "w7", "w8")

# (key, label, route). The first item is "Field": the field is the main page itself, so it points at "/".
# Writing and Research link to the single title each has until a second one exists.
NAV = (
    ("works", "Field", ""),
    ("writing", "Writing", "writing/ten-research-poems"),
    ("research", "Research", "research/taroko-gorge-ecosystem"),
    ("practice", "Practice", "practice"),
    ("about", "About", "about"),
    ("contact", "Contact", "contact"),
)

CSP = ("default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; "
       "object-src 'none'; base-uri 'none'; form-action 'none'")


SHARE_DIR = Path(__file__).resolve().parents[2] / "public" / "assets" / "share"


def share(site: dict, key: str, work: dict | None = None) -> dict:
    """og_image/og_alt kwargs for document(): the route's share image (public/assets/share/<key>.jpg|png|webp, 1200x630)
    and its description (site.json flight.pages.<key>.share_alt). Empty dict until the file exists, so the build never links a missing file."""
    for ext in ("jpg", "png", "webp"):
        if (SHARE_DIR / f"{key}.{ext}").is_file():
            alt = (site.get("flight", {}).get("pages", {}).get(key, {}) or {}).get("share_alt") or site["site_title"]
            return {"og_image": f"assets/share/{key}.{ext}", "og_alt": alt}
    return {}


def href(prefix: str, route: str) -> str:
    """Internal link to a route. Relative file links like the rest of the site; root-absolute when prefix == '/'."""
    route = route.strip("/")
    if prefix == "/":
        return "/" + (route + "/" if route else "")
    return prefix + (route + "/index.html" if route else "index.html")


def site_href(url: str, prefix: str) -> str:
    if prefix == "/" and url.startswith("/") and not url.startswith("//"):
        return url
    return _site_href(url, prefix)


def is_external(url: str) -> bool:
    return url.startswith(("http://", "https://"))


def page_title(site: dict, name: str | None = None) -> str:
    if name is None:
        return f"{site['site_title']} · {site['artistic_name']}"
    return f"{name} · {site['site_title']}"


def link(url: str, label: str, *, prefix: str = "", arrow: str | None = None, cls: str = "") -> str:
    """Internal ('/route/' or relative) or external (https) link with an optional decorative arrow."""
    ext = is_external(url) or url.startswith("mailto:")
    if arrow is None:
        arrow = "↗" if ext else ("↓" if url.startswith("#") else "→")
    klass = f' class="{esc(cls)}"' if cls else ""
    arr = f' <span class="arr" aria-hidden="true">{arrow}</span>' if arrow else ""
    if is_external(url):
        return (f'<a{klass} href="{esc(url)}" target="_blank" rel="noopener noreferrer">{esc(label)}{arr}'
                f'<span class="sr-only"> ({NEW_TAB})</span></a>')
    if url.startswith("mailto:"):
        return f'<a{klass} href="{esc(url)}">{esc(label)}{arr}</a>'
    return f'<a{klass} href="{esc(site_href(url, prefix))}">{esc(label)}{arr}</a>'


def red_mark(label: str, url: str, *, prefix: str = "", cls: str = "") -> str:
    """Ringed-square mark + mono label. The link carries class "mark" (a.mark is the hook tests and JS use)."""
    ext = is_external(url)
    klass = "mark red-mark" + (f" {cls}" if cls else "")
    attrs = ' target="_blank" rel="noopener noreferrer"' if ext else ""
    hidden = f'<span class="sr-only"> ({NEW_TAB})</span>' if ext else ""
    return (f'<a class="{esc(klass)}" href="{esc(site_href(url, prefix))}"{attrs}>'
            f'<span class="ring" aria-hidden="true"></span><span class="mark-label">{esc(label)}</span>{hidden}</a>')


def kicker(*parts: str, cls: str = "") -> str:
    """Mono red label, e.g. kicker('PRACTICE', '01') -> PRACTICE / 01. The slash is decorative."""
    inner = '<span class="sep" aria-hidden="true">/</span>'.join(f"<span>{esc(p)}</span>" for p in parts)
    return f'<p class="kicker{(" " + cls) if cls else ""}">{inner}</p>'


def kern_w(text: str) -> str:
    """Escape text; a leading capital W gets <span class="kw"> so CSS can close Bodoni's gap after it."""
    if text.startswith("W") and len(text) > 1:
        return '<span class="kw">W</span>' + esc(text[1:])
    return esc(text)


def display_title(line1: str, line2: str | None = None, *, tag: str = "h1", cls: str = "") -> str:
    """One heading for the whole title. Line 1 Bodoni roman, line 2 Bodoni italic. Plain text reads as one phrase."""
    l2 = f' <span class="l2">{kern_w(line2)}</span>' if line2 else ""
    klass = "display" + (f" {cls}" if cls else "")
    return f'<{tag} class="{esc(klass)}"><span class="l1">{kern_w(line1)}</span>{l2}</{tag}>'


def screen(*, kicker_html: str = "", title_html: str, lede: str = "", actions: str = "", art: str = "", cls: str = "",
           lede_html: str | None = None) -> str:
    """One Flight screen: kicker, title, (art), lede, actions as direct grid children of <section class="screen">.

    Desktop: copy in the left column, art in the right column. Narrow: one column, art sits beside/below the title
    (right-aligned, small) and never crosses it. Heights are min-heights, so large text sizes and zoom just grow the page.
    lede is plain text (escaped); lede_html is raw. actions is raw HTML (links)."""
    body = lede_html if lede_html is not None else (f"<p>{esc(lede)}</p>" if lede else "")
    art_html = f'<div class="screen-art" aria-hidden="true">{art}</div>' if art else ""
    lede_block = f'<div class="lede">{body}</div>' if body else ""
    actions_block = f'<div class="actions">{actions}</div>' if actions else ""
    klass = "screen" + (f" {cls}" if cls else "")
    return f'<section class="{esc(klass)}">{kicker_html}{title_html}{art_html}{lede_block}{actions_block}</section>'


def _foot_item(item, prefix: str, side: str) -> str:
    if not item:
        return f'<span class="foot-{side}"></span>'
    if isinstance(item, str):
        return f'<span class="foot-{side} foot-note">{esc(item)}</span>'
    label, url = item
    arrow_l = '<span class="arr" aria-hidden="true">←</span> ' if side == "prev" else ""
    arrow_r = ' <span class="arr" aria-hidden="true">→</span>' if side == "next" else ""
    return f'<a class="foot-{side}" href="{esc(site_href(url, prefix))}">{arrow_l}{esc(label)}{arrow_r}</a>'


def footer_nav(prefix: str, prev=None, nxt=None, *, lang: str = "en") -> str:
    """Hairline rule, '← prev' left in ink, 'next →' right in red. Items: (label, '/route/') | 'plain text' | None."""
    chrome = "" if lang == "en" else ' lang="en" dir="ltr"'
    return (f'<footer class="site-foot"{chrome}><nav class="foot-nav" aria-label="Page navigation">'
            f'{_foot_item(prev, prefix, "prev")}{_foot_item(nxt, prefix, "next")}</nav></footer>')


def _nav_links(prefix: str, current: str | None, kern: bool = False) -> str:
    items = []
    for key, label, route in NAV:
        cur = ' aria-current="page"' if key == current else ""
        text = kern_w(label) if kern else esc(label)
        items.append(f'<li><a href="{esc(href(prefix, route))}"{cur}>{text}</a></li>')
    return "".join(items)


def header(prefix: str, current: str | None, site: dict, lang: str = "en") -> str:
    """Skip link, header (wordmark + nav + 'Menu +'), and the mobile menu dialog.

    With JS off the nav stays visible at every width (public/css/10-base.css; JS adds html.js, which swaps the
    narrow-width nav for the Menu button). On a non-English page the chrome keeps lang=en dir=ltr."""
    ui = (site.get("flight") or {}).get("ui", {})
    skip = ui.get("skip", "Skip to content")
    m_open, m_close, m_back = ui.get("menu_open", "Menu"), ui.get("menu_close", "Close"), ui.get("menu_back", "Field")
    chrome = "" if lang == "en" else ' lang="en" dir="ltr"'
    home = esc(href(prefix, ""))
    name = esc(site["site_title"])
    return (
        f'<a class="skip" href="#main">{esc(skip)}</a>'
        f'<header class="site-header"{chrome}>'
        f'<a class="wordmark" href="{home}">{name}</a>'
        f'<nav class="site-nav" aria-label="Primary"><ul>{_nav_links(prefix, current)}</ul></nav>'
        f'<button class="menu-btn" type="button" aria-haspopup="dialog" aria-expanded="false" aria-controls="site-menu" data-menu-open>'
        f'{esc(m_open)} <span aria-hidden="true">+</span></button></header>'
        f'<dialog class="menu" id="site-menu" aria-label="{esc(m_open)}" data-menu{chrome}>'
        f'<div class="menu-inner"><div class="menu-head"><a class="wordmark" href="{home}">{name}</a>'
        f'<button class="menu-close" type="button" data-menu-close>{esc(m_close)} <span aria-hidden="true">×</span></button></div>'
        f'<nav class="menu-nav" aria-label="{esc(m_open)}"><ul>{_nav_links(prefix, current, kern=True)}</ul></nav>'
        f'<div class="menu-foot"><a class="menu-back" href="{home}"><span class="arr" aria-hidden="true">←</span> {esc(m_back)}</a>'
        f'<button class="menu-close red" type="button" data-menu-close>{esc(m_close)} <span aria-hidden="true">×</span></button></div></div></dialog>'
    )


def person_jsonld(site: dict) -> dict:
    origin = site["site_origin"]
    return {"@context": "https://schema.org", "@type": "Person", "@id": origin + "/#person",
            "name": site["formal_name"], "alternateName": site["artistic_name"], "url": origin + "/",
            "sameAs": [site["github_profile"], site["linkedin"]]}


def jsonld_script(data) -> str:
    """JSON-LD data block (a dict, or a ready script string). Not executed, so the CSP allows it."""
    if isinstance(data, str):
        return data
    return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False).replace("</", "<\\/") + "</script>"


def document(*, output: str, title: str, description: str, main: str, site: dict,
             canonical: str | None = None, current: str | None = None, body_class: str = "", paper: str = "cream",
             lang: str = "en", direction: str | None = None, robots: str | None = None,
             og_image: str | None = None, og_alt: str | None = None, jsonld: list | None = None,
             head_extra: str = "", foot: str = "", prefix: str | None = None, main_class: str = "",
             preload_italic: bool | None = None) -> str:
    """Complete HTML document.

    output      path under dist (e.g. 'works/winter-road/index.html'); decides the relative prefix. 404.html passes prefix='/'.
    title       full <title> (use page_title()).      description  meta + og + twitter description.
    main        inner HTML of <main id="main">.       foot         footer_nav(...) string placed after <main>.
    current     nav section to mark: works|writing|research|practice|about|contact|None.
    paper       one of PAPERS (body data-paper); body_class extra classes on <body>; main_class on <main>.
    og_image    site-relative path (e.g. 'assets/share/the-black-bird.jpg'), made absolute with site_origin; og_alt its description.
    jsonld      list of dicts (or ready '<script type="application/ld+json">' strings).
    head_extra  raw extra <head> markup (e.g. og:locale). lang/direction set <html lang dir>; chrome stays lang=en dir=ltr.
    preload_italic  preload Bodoni italic. None (default): only when main has an italic title (display_title line 2, or
                the Works heading), so pages without one do not fetch it early.
    """
    if paper not in PAPERS:
        raise ValueError(f"unknown paper {paper!r}")
    prefix = path_prefix(output) if prefix is None else prefix
    origin = site["site_origin"]
    meta = ""
    if canonical:
        meta += f'<link rel="canonical" href="{esc(canonical)}"><meta property="og:url" content="{esc(canonical)}">'
    if og_image:
        img = og_image if is_external(og_image) else origin + "/" + og_image.lstrip("/")
        meta += f'<meta property="og:image" content="{esc(img)}"><meta name="twitter:image" content="{esc(img)}">'
        if og_alt:
            meta += f'<meta property="og:image:alt" content="{esc(og_alt)}"><meta name="twitter:image:alt" content="{esc(og_alt)}">'
    if robots:
        meta += f'<meta name="robots" content="{esc(robots)}">'
    ld = "".join(jsonld_script(x) for x in (jsonld or []))
    if preload_italic is None:
        preload_italic = 'class="l2"' in main or "works-title" in main
    italic = (f'<link rel="preload" href="{prefix}fonts/flight/BodoniModa-Italic.woff2" as="font" type="font/woff2" crossorigin>'
              if preload_italic else "")
    dir_attr = f' dir="{esc(direction)}"' if direction else ""
    body_attr = f' class="{esc(body_class)}"' if body_class else ""
    main_attr = f' class="{esc(main_class)}"' if main_class else ""
    return (
        f'<!DOCTYPE html><html lang="{esc(lang)}"{dir_attr}><head><meta charset="utf-8">'
        f'<meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(title)}</title>'
        f'<meta name="description" content="{esc(description)}">'
        f'<link rel="preload" href="{prefix}fonts/flight/BodoniModa-Regular.woff2" as="font" type="font/woff2" crossorigin>'
        f'{italic}<link rel="stylesheet" href="{prefix}site.css">'
        f'<link id="dynamic-favicon" rel="icon" href="{prefix}favicon/favicon-32.png" sizes="32x32" type="image/png">'
        f'<link rel="icon" href="{prefix}favicon/favicon-16.png" sizes="16x16" type="image/png">'
        f'<link rel="icon" href="{prefix}favicon/favicon-48.png" sizes="48x48" type="image/png">'
        f'<link rel="apple-touch-icon" href="{prefix}favicon/favicon-180.png" sizes="180x180">'
        f'<script src="{prefix}favicon/favicon.js" defer></script><script src="{prefix}site.js" defer></script>'
        f'<meta http-equiv="Content-Security-Policy" content="{esc(CSP)}"><meta name="referrer" content="strict-origin-when-cross-origin">'
        f'{meta}<meta property="og:type" content="website"><meta property="og:title" content="{esc(title)}">'
        f'<meta property="og:description" content="{esc(description)}"><meta name="twitter:card" content="summary_large_image">'
        f'<meta name="twitter:title" content="{esc(title)}"><meta name="twitter:description" content="{esc(description)}">'
        f'{ld}{head_extra}</head><body{body_attr} data-paper="{esc(paper)}">'
        f'{header(prefix, current, site, lang)}<main id="main" tabindex="-1"{main_attr}>{main}</main>{foot}</body></html>'
    )
