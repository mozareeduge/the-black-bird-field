"""Writing (Ten Research Poems) and Research (Taroko Gorge Ecosystem) pages.   STUB from the foundation lane.

Stable signatures (build.py calls these; both return (output_path, html)):

    render_writing_page(site, works, wp)  -> ('writing/<slug>/index.html', html)    '/writing/<slug>/'   current='writing'
    render_research_page(site, works, r)  -> ('research/<slug>/index.html', html)   '/research/<slug>/'  current='research'

THE FROZEN CONTENT: renderers.render_writing(site, works, wp) and renderers.render_research(site, works, r) return the
untouched edition / study markup as their 4th element (`main`). Their output must appear byte-for-byte inside <main>
(tests/static/fixtures/pre_flight_*.main.html). New Flight introductions go ABOVE it. Stub anchors that must exist:
writing: id="contents"; research: id="hosting" and id="method" (the reading lane fills them; empty sections for now).
The Book JSON-LD string comes back as the 5th element of render_writing. Writing is lang=fa dir=rtl; the Flight chrome and
Flight-authored English blocks carry lang="en" dir="ltr". The frozen markup contains its own <h1>, so Flight intro titles
on these two pages use tag='h2' unless the reading lane restructures that.
"""
from __future__ import annotations

from renderers import esc, render_research, render_writing

from .base import display_title, document, footer_nav, kicker, link, page_title

WRITING_LEDE = "A glass frog, an elephant’s skull, an empty field. Each poem begins with a question about what might connect one thing to another."
RESEARCH_LEDE = ("In 2009 Nick Montfort published a short program that writes an endless nature poem. Other writers copied the page and "
                 "changed its word lists. How does a procedure move into another language?")


def _description(site: dict, data: dict, key: str, fallback: str) -> str:
    return (data.get("flight") or {}).get("description") or site["flight"]["pages"][key]["description"] or fallback


def render_writing_page(site: dict, works: list[dict], wp: dict):
    prefix = "../../"
    output, _old_title, _old_desc, edition, book_ld = render_writing(site, works, wp)
    intro = (f'<section class="screen screen-reading" id="introduction" lang="en" dir="ltr">{kicker("WRITING", "2025–2026")}'
             f'{display_title("Ten Research", "Poems", tag="h2")}<div class="lede"><p>{esc(WRITING_LEDE)}</p></div>'
             f'<div class="actions">{link("#edition", "Read in Persian", prefix=prefix, cls="red-link", arrow="→")}</div></section>'
             f'<section id="contents" class="reading-contents" aria-label="Contents" lang="en" dir="ltr"></section>')
    canonical = site["site_origin"] + f"/writing/{wp['slug']}/"
    return output, document(
        output=output, title=page_title(site, wp["title_en"]), description=_description(site, wp, "writing", wp["meta_description"]),
        canonical=canonical, current="writing", body_class="page-writing writing-page", paper="reading", lang="fa", direction="rtl",
        main=intro + edition, site=site, jsonld=[book_ld], og_image=wp.get("og_image"),
        og_alt=(wp.get("flight") or {}).get("og_alt"), head_extra='<meta property="og:locale" content="fa_IR"><meta property="og:locale:alternate" content="en_US">',
        foot=footer_nav(prefix, ("Field", "/"), ("The Black Bird", "/works/the-black-bird/"), lang="fa"))


def render_research_page(site: dict, works: list[dict], r: dict):
    prefix = "../../"
    output, _old_title, _old_desc, study = render_research(site, works, r)
    intro = (f'<section class="screen screen-reading" id="introduction">{kicker("RESEARCH", "V2.0.0")}'
             f'{display_title("Taroko Gorge", "Ecosystem", tag="h2")}<div class="lede"><p>{esc(RESEARCH_LEDE)}</p></div></section>'
             f'<section id="hosting" class="reading-finding" aria-label="Archive note"></section>'
             f'<section id="method" class="reading-method" aria-label="Method"></section>')
    og_work = next((w for w in works if w["slug"] == "taroko-remixer"), works[0])
    return output, document(
        output=output, title=page_title(site, r["title"]), description=_description(site, r, "research", r["meta_description"]),
        canonical=site["site_origin"] + f"/research/{r['slug']}/", current="research", body_class="page-research research-page", paper="research",
        main=intro + study, site=site, og_image=f"assets/{og_work['asset_slug']}/poster-desktop.webp", og_alt=og_work["title"],
        foot=footer_nav(prefix, ("Field", "/"), ("Taroko Remixer", "/works/taroko-remixer/")))
