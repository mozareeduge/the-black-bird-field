"""Writing (Ten Research Poems) and Research (Taroko Gorge Ecosystem) pages.

    render_writing_page(site, works, wp)  -> ('writing/<slug>/index.html', html)    '/writing/<slug>/'   current='writing'
    render_research_page(site, works, r)  -> ('research/<slug>/index.html', html)   '/research/<slug>/'  current='research'

THE FROZEN CONTENT: renderers.render_writing(site, works, wp) and renderers.render_research(site, works, r) return the
untouched edition / study markup as their 4th element (`main`). Their output appears byte-for-byte inside <main>
(tests/static/fixtures/pre_flight_*.main.html); the Flight views come ABOVE it. The frozen markup keeps its own <h1>, so every
Flight title here is an <h2>.

Copy: the `flight` block of content/writing/<slug>.json and content/research/<slug>.json (new key only; `text` is never touched).

Writing page, top to bottom (each view is a <section class="view" lang="en" dir="ltr">; Persian parts carry lang="fa" dir="rtl"):
    #introduction  Glass Frog title screen (red dotted drawing, "Source 01", "Read in Persian")
    #reading       the Persian excerpt (source lines, red rule, poem lines) and "Source 01"
    #contents      01-10 with the Persian titles -> #poem-N
    dialog#source-01  the citation. Closed <dialog>, opened by [data-source-open] (public/js/40-reading.js). Without JavaScript
                   the control is a link to #source-01 and CSS shows the dialog through :target (see 40-reading.css).
    The edition follows, frozen (<article id="edition">); "Full edition" links to it.
Research page:
    #introduction  question and "Read a finding" ->  #hosting (Archive note)  ->  #method  ->  <div id="study"> + frozen study.

JavaScript (40-reading.js) only adds: the Source dialog, a 320 ms dissolve between views, and a re-scroll to a deep link once
fonts and images have settled. Every view and link works without it.
"""
from __future__ import annotations

from renderers import esc, render_research, render_writing

from . import art
from .base import display_title, document, footer_nav, is_external, kicker, link, page_title, share, site_href
from .frog import frog_svg

NEW_TAB = "Opens in a new tab"


# ------------------------------------------------------------------------------------------------ small parts

def _foot(prefix: str, prev: tuple, nxt: tuple) -> str:
    """The row under each view: '← prev' (ink) and 'next →' (red). Items: (label, url) or (label, url, arrow).
    Not a <footer>: the page's real footer comes last."""
    def one(item, side):
        label, url = item[0], item[1]
        ext = is_external(url)
        attrs = ' target="_blank" rel="noopener noreferrer"' if ext else ""
        hidden = f'<span class="sr-only"> ({NEW_TAB})</span>' if ext else ""
        if side == "prev":
            arrow = '<span class="arr" aria-hidden="true">←</span> '
            return f'<a class="foot-prev" href="{esc(site_href(url, prefix))}"{attrs}>{arrow}{esc(label)}{hidden}</a>'
        arrow = f' <span class="arr" aria-hidden="true">{item[2] if len(item) > 2 else ("↗" if ext else "→")}</span>'
        return f'<a class="foot-next" href="{esc(site_href(url, prefix))}"{attrs}>{esc(label)}{arrow}{hidden}</a>'
    return f'<div class="foot-nav view-foot">{one(prev, "prev")}{one(nxt, "next")}</div>'


def _mark(label: str, cls: str = "", *, source: bool = False, url: str = "#source-01") -> str:
    """Ringed-square red mark. The Source mark is a link to #source-01 that the script upgrades to open the dialog."""
    extra = ' data-source-open aria-haspopup="dialog" aria-controls="source-01"' if source else ""
    return (f'<a class="mark red-mark {esc(cls)}" href="{esc(url)}"{extra}><span class="ring" aria-hidden="true"></span>'
            f'<span class="mark-label">{esc(label)}</span></a>')


def _view(id_: str, label: str, inner: str, cls: str = "") -> str:
    return f'<section class="view {esc(cls)}" id="{esc(id_)}" aria-label="{esc(label)}" lang="en" dir="ltr">{inner}</section>'


def _fa(text: str, tag: str = "p", cls: str = "") -> str:
    klass = f' class="{esc(cls)}"' if cls else ""
    return f'<{tag}{klass} lang="fa" dir="rtl">{esc(text)}</{tag}>'


def _titles(lines: list[str], tag: str = "h2", cls: str = "") -> str:
    return display_title(lines[0], lines[1] if len(lines) > 1 else None, tag=tag, cls=cls)


# ------------------------------------------------------------------------------------------------ writing

def _intro_view(f: dict, prefix: str) -> str:
    i = f["intro"]
    return _view("introduction", "Introduction", (
        kicker(*i["kicker"])
        + _titles(i["title_lines"], cls="view-title")
        + f'<div class="frog-stage">{frog_svg("frog-art")}{_mark(i["source"], "frog-mark", source=True)}</div>'
        + _fa(i["title_fa"], "p", "fa-title")
        + f'<div class="actions"><a class="red-link" href="#poem-1" data-view="reading">{esc(i["read"])}'
          f' <span class="arr" aria-hidden="true">→</span></a></div>'
        + _foot(prefix, (i["prev"], "/"), (i["next"], "#contents"))), "view-intro")


def _reading_view(f: dict, prefix: str) -> str:
    r = f["reading"]
    poem = "".join(f"<span>{esc(line)}</span>" for line in r["poem"])
    return _view("reading", "Persian excerpt", (
        kicker(*r["kicker"])
        + f'<div class="frog-stage" aria-hidden="true">{frog_svg("frog-art", define=False)}</div>'
        + '<div class="reading-text">'
        + _fa(r["title_fa"], "h2", "fa-heading")
        + _fa(r["excerpt"], "p", "fa-excerpt")
        + '<span class="red-rule" aria-hidden="true"></span>'
        + f'<p class="fa-poem" lang="fa" dir="rtl">{poem}</p>'
        + '</div>'
        + _mark(r["source"], "reading-mark", source=True)
        + _foot(prefix, (r["prev"], "#introduction"), (r["next"], "/works/the-black-bird/"))), "view-reading")


def _source_dialog(f: dict) -> str:
    s, r = f["source"], f["reading"]
    kick = esc(s["kicker"]).replace(" / ", ' <span class="sep" aria-hidden="true">/</span> ').replace(" · ", ' <span class="sep" aria-hidden="true">·</span> ')
    return (
        '<dialog class="source" id="source-01" aria-labelledby="source-01-title" lang="en" dir="ltr">'
        '<div class="source-inner">'
        f'<p class="source-kicker">{kick}</p>'
        f'<h2 class="source-title" id="source-01-title">{esc(s["title"])}</h2>'
        f'<p class="source-meta"><span>{esc(s["authors"])}</span><span class="sep" aria-hidden="true">·</span><span>{esc(s["volume"])}</span></p>'
        '<div class="source-actions">'
        f'{link(s["doi"], s["read"], prefix="", cls="source-link")}'
        f'<a class="source-link" href="#reading" data-source-close>{esc(s["back"])}'
        f'<span class="sr-only" lang="fa" dir="rtl"> — {esc(s["back_fa"])}</span></a>'
        '</div></div></dialog>')


def _contents_view(f: dict, prefix: str) -> str:
    c = f["contents"]
    rows = "".join(
        f'<li><a href="#poem-{n}"><span class="no"><span>{n:02d}</span> <span class="arr" aria-hidden="true">↗</span></span>'
        f'{_fa(t, "span", "fa-item")}</a></li>'
        for n, t in enumerate(c["items"], start=1))
    return _view("contents", "Contents", (
        kicker(*c["kicker"])
        + _titles(c["title_lines"], cls="view-title")
        + f'<div class="lede"><p>{esc(c["lede"])}</p></div>'
        + f'<ol class="poem-list">{rows}</ol>'
        + '<div class="actions">'
        + link("#english", c["english"], cls="red-link", arrow="↗") + link("#sources", c["sources"], cls="red-link", arrow="↗")
        + '</div>'
        + _foot(prefix, (c["prev"], "#introduction"), (c["next"], "#edition", "↗"))), "view-contents")


def render_writing_page(site: dict, works: list[dict], wp: dict):
    prefix = "../../"
    f = wp["flight"]
    output, _old_title, _old_desc, edition, book_ld = render_writing(site, works, wp)
    views = _intro_view(f, prefix) + _reading_view(f, prefix) + _source_dialog(f) + _contents_view(f, prefix)
    route = f"/writing/{wp['slug']}/"
    sh = share(site, "writing")
    if not sh and wp.get("og_image"):
        sh = {"og_image": wp["og_image"], "og_alt": f["share_alt"]}
    elif sh:
        sh["og_alt"] = f["share_alt"]
    return output, document(
        output=output, title=page_title(site, wp["title_en"]), description=_description(site, wp, "writing", wp["meta_description"]),
        canonical=site["site_origin"] + route, current="writing", body_class="page-writing writing-page", paper="reading",
        lang="fa", direction="rtl", main=views + edition, site=site, jsonld=[book_ld],
        head_extra='<meta property="og:locale" content="fa_IR"><meta property="og:locale:alternate" content="en_US">',
        foot=footer_nav(prefix, (f["intro"]["prev"], "/"), (f["intro"]["next"], route + "#contents"), lang="fa"), **sh)


# ------------------------------------------------------------------------------------------------ research

def _research_intro(f: dict, prefix: str) -> str:
    i = f["intro"]
    return _view("introduction", "Introduction", (
        kicker(*i["kicker"])
        + _titles(i["title_lines"], cls="view-title")
        + f'<div class="screen-art" aria-hidden="true">{art.etch_svg(art.ETCH_FOR["research"])}</div>'
        + f'<div class="lede"><p>{esc(i["lede"])}</p></div>'
        + f'<div class="actions">{link("#hosting", i["link"], cls="red-link", arrow="→")}</div>'
        + _foot(prefix, (i["prev"], "/"), (i["next"], "/works/taroko-remixer/"))), "view-finding view-research-intro")


def _research_archive(f: dict, prefix: str) -> str:
    a = f["archive"]
    return _view("hosting", "Archive note", (
        kicker(*a["kicker"])
        + _titles(a["title_lines"], cls="view-title")
        + f'<div class="screen-art" aria-hidden="true">{art.etch_svg(art.ETCH_FOR["archive"])}</div>'
        + f'<div class="lede"><p>{esc(a["lede"])}</p></div>'
        + f'<div class="actions">{link("#method", a["link"], cls="red-link", arrow="→")}</div>'
        + _foot(prefix, (a["prev"], "#introduction"), (a["next"], "/works/taroko-remixer/"))), "view-finding")


def _research_method(f: dict, prefix: str) -> str:
    m = f["method"]
    c1, c2 = m["counts"]
    return _view("method", "Method", (
        '<div class="m-head">' + kicker(*m["kicker"]) + _titles(m["title_lines"], cls="view-title") + '</div>'
        + f'<p class="counts"><span>{esc(c1)}</span><span class="sep" aria-hidden="true">/</span><span>{esc(c2)}</span></p>'
        + f'<div class="m-lede lede"><p>{esc(m["paragraphs"][0])}</p></div>'
        + f'<p class="m-note">{esc(m["paragraphs"][1])}</p>'
        + f'<div class="m-repo">{link(m["repo_url"], m["repo"], cls="red-link", arrow="↗")}</div>'
        + f'<div class="m-study">{link("#study", m["study"], cls="red-link", arrow="↗")}</div>'
        + _foot(prefix, (m["prev"], "#hosting"), (m["next"], "/works/grave-machine/"))), "view-method")


def render_research_page(site: dict, works: list[dict], r: dict):
    prefix = "../../"
    f = r["flight"]
    output, _old_title, _old_desc, study = render_research(site, works, r)
    views = _research_intro(f, prefix) + _research_archive(f, prefix) + _research_method(f, prefix)
    sh = share(site, "research")
    if sh:
        sh["og_alt"] = f["share_alt"]
    else:
        og_work = next((w for w in works if w["slug"] == "taroko-remixer"), works[0])
        sh = {"og_image": f"assets/{og_work['asset_slug']}/poster-desktop.webp", "og_alt": f["share_alt"]}
    return output, document(
        output=output, title=page_title(site, r["title"]), description=_description(site, r, "research", r["meta_description"]),
        canonical=site["site_origin"] + f"/research/{r['slug']}/", current="research", body_class="page-research research-page",
        paper="research", main=views + f'<div id="study">{study}</div>', site=site,
        foot=footer_nav(prefix, (f["intro"]["prev"], "/"), (f["intro"]["next"], "/works/taroko-remixer/")), **sh)


def _description(site: dict, data: dict, key: str, fallback: str) -> str:
    return (data.get("flight") or {}).get("description") or site["flight"]["pages"][key]["description"] or fallback
