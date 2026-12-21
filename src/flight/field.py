"""Home ("the field") and the Works index.   STUB from the foundation lane: the field lane replaces the bodies.

Stable signatures (build.py calls exactly these; both return (output_path, html)):

    render_home(site, works)   -> ('index.html', html)         '/'          current=None, Person JSON-LD
    render_works(site, works)  -> ('works/index.html', html)   '/works/'    current='works'

Copy: site['flight']['pages']['home'|'works'] (title_lines, lede, select_hint, all_works, marks, description) and
site['flight']['ui'] (browse_by_title, pause_birds, resume_birds). Use base.red_mark() for the four titles,
base.footer_nav(prefix, 'Select a red mark', ('All works', '/works/')) for the Home footer, and keep a static
"Browse works by title" list so the page works without JS.
"""
from __future__ import annotations

from renderers import esc

from .base import display_title, document, footer_nav, link, page_title, person_jsonld, red_mark, screen


def render_home(site: dict, works: list[dict]):
    prefix = ""
    fp = site["flight"]["pages"]["home"]
    ui = site["flight"]["ui"]
    marks = "".join(f"<li>{red_mark(m['label'], m['url'], prefix=prefix)}</li>" for m in fp["marks"])
    index = "".join("<li>" + link("/works/" + w["slug"] + "/", w["title"], prefix=prefix, arrow="") + "</li>" for w in works)
    main = (screen(title_html=display_title(*fp["title_lines"]), lede=fp["lede"], cls="screen-home")
            + f'<ul class="mark-list">{marks}</ul>'
            + f'<nav class="title-index" aria-label="{esc(ui["browse_by_title"])}"><h2 class="label">{esc(ui["browse_by_title"])}</h2><ul>{index}</ul></nav>')
    w0 = works[0]
    out = "index.html"
    return out, document(output=out, title=page_title(site), description=fp["description"], canonical=site["site_origin"] + "/",
                         current=None, body_class="page-home", paper="cream", main=main, site=site, jsonld=[person_jsonld(site)],
                         og_image=f"assets/{w0['asset_slug']}/poster-desktop.webp", og_alt=f"{w0['title']}",
                         foot=footer_nav(prefix, fp["select_hint"], (fp["all_works"], "/works/")))


def render_works(site: dict, works: list[dict]):
    prefix = "../"
    fp = site["flight"]["pages"]["works"]
    rows = "".join(
        '<li><span class="no">' + format(w["order"], "02d") + "</span>"
        + link("/works/" + w["slug"] + "/", w["title"], prefix=prefix, arrow="")
        + '<span class="form">' + esc(w["form"]) + " · " + str(w["year"]) + "</span></li>" for w in works)
    main = screen(title_html=display_title(*fp["title_lines"]), cls="screen-works") + f'<nav class="title-index works-index" aria-label="{esc(site["flight"]["ui"]["browse_by_title"])}"><ol>{rows}</ol></nav>'
    out = "works/index.html"
    return out, document(output=out, title=page_title(site, "Works"), description=fp["description"],
                         canonical=site["site_origin"] + "/works/", current="works", body_class="page-works", paper="cream",
                         main=main, site=site, foot=footer_nav(prefix, (fp["prev"]["label"], fp["prev"]["url"]), (fp["next"]["label"], fp["next"]["url"])))
