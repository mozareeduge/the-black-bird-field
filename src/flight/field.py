"""Home ("the field") and the Works index.

Stable signatures (build.py calls exactly these; both return (output_path, html)):

    render_home(site, works)   -> ('index.html', html)         '/'          current=None, Person JSON-LD
    render_works(site, works)  -> ('works/index.html', html)   '/works/'    current='works'

Copy: site['flight']['pages']['home'|'works'] (title_lines, lede, select_hint, all_works, marks, description, share_alt) and
site['flight']['ui'] (browse_by_title, pause_birds, resume_birds).

Structure of both pages (hooks used by public/css/20-field.css, public/js/20-field.js and the tests):

    <section class="field" data-field data-motion="paused">
      <div class="flock" aria-hidden="true"></div>        the birds: public/js/20-field.js draws plate(0) here (no stills, no layout shift)
      <div class="field-copy"> <h1 class="display"> [+ <div class="lede">] </div>
      <ul class="marks marks-home|marks-works"> <li><a class="mark red-mark"> ...   the red marks (static links, never animated)
      <div class="field-tools"> <details class="title-index"> <summary>Browse works by title</summary>
                                  <nav aria-label="Browse works by title"> ... </nav> </details>
                                <button data-motion-toggle aria-pressed>Pause birds</button> </div>
    </section>

Titles (marks and static index) use root-absolute hrefs ("/works/x/"): the browser and scaling tests look for exactly
those (the site is served from the domain root). With JS off every title is a plain link (marks + the static index). On wide screens the marks sit over the flock at the
design's positions; below 1000px they move into document flow as a staggered vertical list (see 20-field.css).
Home keeps its footer row ("Select a red mark" / "All works →") INSIDE <main> (the tests look for both there); Works keeps its
footer outside <main>.
"""
from __future__ import annotations

from renderers import esc

from .base import display_title, document, footer_nav, link, page_title, person_jsonld, red_mark, share


def _tools(site: dict, works: list[dict], prefix: str) -> str:
    ui = site["flight"]["ui"]
    rows = "".join(
        '<li><span class="no" aria-hidden="true">' + format(w["order"], "02d") + "</span>"
        + link("/works/" + w["slug"] + "/", w["title"], prefix="/", arrow="")
        + '<span class="form">' + esc(w["form"]) + " · " + str(w["year"]) + "</span></li>" for w in works)
    label = esc(ui["browse_by_title"])
    pause, resume = esc(ui["pause_birds"]), esc(ui["resume_birds"])
    return (
        '<div class="field-tools">'
        f'<details class="title-index"><summary>{label}</summary>'
        f'<nav aria-label="{label}"><ol>{rows}</ol></nav></details>'
        f'<button class="motion-toggle" type="button" data-motion-toggle aria-pressed="false" '
        f'data-label-pause="{pause}" data-label-resume="{resume}">{pause}</button></div>')


def _field(site: dict, works: list[dict], prefix: str, *, copy: str, marks: list[tuple[str, str]], kind: str) -> str:
    items = "".join("<li>" + red_mark(label, url, prefix="/") + "</li>" for label, url in marks)
    return (
        f'<section class="field field-{kind}" data-field data-motion="paused">'
        '<div class="flock" aria-hidden="true"></div>'
        f'<div class="field-copy">{copy}</div>'
        f'<ul class="marks marks-{kind}">{items}</ul>'
        f'{_tools(site, works, prefix)}</section>')


def render_home(site: dict, works: list[dict]):
    prefix = ""
    fp = site["flight"]["pages"]["home"]
    copy = display_title(*fp["title_lines"]) + f'<div class="lede"><p>{esc(fp["lede"])}</p></div>'
    marks = [(m["label"], m["url"]) for m in fp["marks"]]
    main = (_field(site, works, prefix, copy=copy, marks=marks, kind="home")
            + footer_nav(prefix, fp["select_hint"], (fp["all_works"], "/works/")))
    out = "index.html"
    return out, document(output=out, title=page_title(site), description=fp["description"], canonical=site["site_origin"] + "/",
                         current=None, body_class="page-home page-field", paper="cream", main=main, site=site,
                         jsonld=[person_jsonld(site)], **share(site, "home"))


def render_works(site: dict, works: list[dict]):
    prefix = "../"
    fp = site["flight"]["pages"]["works"]
    copy = display_title(*fp["title_lines"], cls="works-title")
    marks = [(w["title"], "/works/" + w["slug"] + "/") for w in works]
    main = _field(site, works, prefix, copy=copy, marks=marks, kind="works")
    out = "works/index.html"
    return out, document(output=out, title=page_title(site, "Works"), description=fp["description"],
                         canonical=site["site_origin"] + "/works/", current="works", body_class="page-works page-field", paper="cream",
                         main=main, site=site, **share(site, "works"),
                         foot=footer_nav(prefix, (fp["prev"]["label"], fp["prev"]["url"]), (fp["next"]["label"], fp["next"]["url"])))
