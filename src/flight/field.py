"""Home ("the field") and the Works index.

Stable signatures (build.py calls exactly these; both return (output_path, html)):

    render_home(site, works)   -> ('index.html', html)         '/'          current=None, Person JSON-LD
    render_works(site, works)  -> ('works/index.html', html)   '/works/'    current='works'

Copy: site['flight']['pages']['home'|'works'] (title_lines, lede, select_hint = the caption over the Home controls,
all_works = was the old Home foot link (retired; the field is the Home page), marks, description, share_alt) and site['flight']['ui'] (browse_by_title with {n},
index, pause_birds, resume_birds, menu_close). The *_birds key names are kept so the CMS keeps working.

Structure (hooks used by public/css/20-field.css, public/js/20-field.js, 25-titles.js and the tests):

    <section class="field" data-field data-motion="paused">
      <div class="ink-field" data-ink-field aria-hidden="true">  the broken-ink drawing, inline at build time
      <div class="field-copy"> <h1 class="display"> + <div class="lede"> (Home) | the "Index" title list (Works) </div>
      <ul class="marks marks-home|marks-works"> <li><a class="mark red-mark"> (+ <span class="mark-form"> on Works)
      <div class="field-tools"> the caption and "All 8 works by title" (Home) + <button data-motion-toggle> </div>
    </section>

The title list is one native <details class="title-index"> (the no-JS fallback; 25-titles.js makes it a popover, or a
sheet on small screens), alphabetical, with the catalogue numbers retained. Titles use root-absolute hrefs ("/works/x/"):
the browser and scaling tests look for exactly those. With JS off every title is a plain link.
Home keeps its footer (Writing, Research, right-aligned) INSIDE <main>; Works keeps its footer outside.
"""
from __future__ import annotations

from renderers import esc

from . import ink
from .base import NAV, display_title, document, footer_nav, href, link, page_title, person_jsonld, red_mark, share


def _field_art(kind: str) -> str:
    # The wide drawing shares the stage's percentages with the marks, so it stretches with the stage on short screens.
    return ink.field_html(kind).replace('class="ink-wide"', 'class="ink-wide" preserveAspectRatio="none"')


def _short_form(form: str) -> str:
    """'A digital haiga space' -> 'Digital haiga space', as the narrow Works frame labels it."""
    head, _, rest = form.partition(" ")
    return rest[:1].upper() + rest[1:] if head in ("A", "An") and rest else form


def _title_list(site: dict, works: list[dict], summary: str) -> str:
    ui = site["flight"]["ui"]
    name = esc(ui["browse_by_title"].replace("{n}", str(len(works))))
    close = esc(ui.get("menu_close", "Close"))
    rows = "".join(
        '<li><span class="no" aria-hidden="true">' + format(w["order"], "02d") + "</span>"
        + link("/works/" + w["slug"] + "/", w["title"], prefix="/", arrow="") + "</li>"
        for w in sorted(works, key=lambda w: w["title"].casefold()))
    return (
        '<div class="title-list"><details class="title-index">'
        f'<summary>{esc(summary)} <span class="ti-sign" aria-hidden="true"></span></summary>'
        f'<nav aria-label="{name}"><div class="ti-panel"><div class="ti-head"><span class="ti-name" id="ti-name">{name}</span>'
        f'<button class="ti-close" type="button" data-titles-close>{close} <span aria-hidden="true">×</span></button></div>'
        f'<ol>{rows}</ol></div></nav></details></div>')


def _pause(site: dict) -> str:
    ui = site["flight"]["ui"]
    pause, resume = esc(ui["pause_birds"]), esc(ui["resume_birds"])
    return (f'<button class="motion-toggle" type="button" data-motion-toggle aria-pressed="false" '
            f'data-label-pause="{pause}" data-label-resume="{resume}">{pause}</button>')


def _field(kind: str, *, copy: str, items: str, tools: str) -> str:
    return (
        f'<section class="field field-{kind}" data-field data-motion="paused">'
        f'{_field_art(kind)}'
        f'<div class="field-copy">{copy}</div>'
        f'<ul class="marks marks-{kind}">{items}</ul>'
        f'<div class="field-tools">{tools}</div></section>')


def _home_foot(fp: dict, prefix: str) -> str:
    # Writing and Research sit on the right of the rule, balancing the caption and controls above them.
    # (The old "Explore the field of works" link is gone: the field is this page, and the menu names it "Field".)
    sides = "".join(f'<a href="{esc(href(prefix, route))}">{esc(label)}</a>'
                    for key, label, route in NAV if key in ("writing", "research"))
    return ('<footer class="site-foot home-foot"><nav class="foot-nav" aria-label="Page navigation">'
            f'<span class="foot-sides foot-right">{sides}</span></nav></footer>')


def render_home(site: dict, works: list[dict]):
    prefix = ""
    fp = site["flight"]["pages"]["home"]
    ui = site["flight"]["ui"]
    copy = display_title(*fp["title_lines"]) + f'<div class="lede"><p>{esc(fp["lede"])}</p></div>'
    items = "".join("<li>" + red_mark(m["label"], m["url"], prefix="/") + "</li>" for m in fp["marks"])
    tools = (f'<p class="field-caption">{esc(fp["select_hint"])}</p>'
             + _title_list(site, works, ui["browse_by_title"].replace("{n}", str(len(works)))) + _pause(site))
    main = _field("home", copy=copy, items=items, tools=tools) + _home_foot(fp, prefix)
    out = "index.html"
    return out, document(output=out, title=page_title(site), description=fp["description"], canonical=site["site_origin"] + "/",
                         current="works", body_class="page-home page-field", paper="cream", main=main, site=site,
                         jsonld=[person_jsonld(site)], **share(site, "home"))


def render_works(site: dict, works: list[dict]):
    prefix = "../"
    fp = site["flight"]["pages"]["works"]
    ui = site["flight"]["ui"]
    copy = display_title(*fp["title_lines"], cls="works-title") + _title_list(site, works, ui.get("index", "Index"))
    items = "".join("<li>" + red_mark(w["title"], "/works/" + w["slug"] + "/", prefix="/")
                    + f'<span class="mark-form">{esc(_short_form(w["form"]))}</span></li>' for w in works)
    main = _field("works", copy=copy, items=items, tools=_pause(site))
    out = "works/index.html"
    return out, document(output=out, title=page_title(site, "Works"), description=fp["description"],
                         canonical=site["site_origin"] + "/works/", current=None, body_class="page-works page-field",
                         paper="cream", main=main, site=site, **share(site, "works"),
                         foot=footer_nav(prefix, (fp["prev"]["label"], fp["prev"]["url"]), (fp["next"]["label"], fp["next"]["url"])))
