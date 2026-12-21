"""Practice, About, Contact and the Missing page (404) as Flight screens, plus the redirect stub helper.

Every render_* returns (output_path, html) and build.py writes dist/<output_path>.

    render_practice(site, works) -> ('practice/index.html', html)
    render_about(site, works)    -> ('about/index.html', html)       Person JSON-LD; CV download kept in the record section
    render_contact(site, works)  -> ('contact/index.html', html)     email first, then GitHub ↗ and LinkedIn ↗ on one line
    render_missing(site, works)  -> ('404.html', html)               root-absolute links/assets, robots noindex
    redirect_stub(old, target, origin) -> html                       noindex canonical + refresh stub (used for /writing/, /research/, legacy .html)

Copy comes from content/site.json -> flight.pages.<screen> (the spec's screen copy). The quieter "record" section under
Practice and About is the pre-Flight page content (practice modules; about paragraphs, facts and CV), kept so editor fields keep meaning.
"""
from __future__ import annotations

import posixpath

from renderers import esc, fmt, fa_runs  # noqa: F401  (fa_runs re-exported for lanes)

from . import art
from .base import (NEW_TAB, display_title, document, footer_nav, is_external, kicker, link, page_title, person_jsonld,
                   screen, share, site_href)


def _fp(site: dict, key: str) -> dict:
    return site["flight"]["pages"][key]


def _title(fp: dict) -> str:
    lines = fp["title_lines"]
    return display_title(lines[0], lines[1] if len(lines) > 1 else None)


def _foot(fp: dict, prefix: str):
    return footer_nav(prefix, (fp["prev"]["label"], fp["prev"]["url"]), (fp["next"]["label"], fp["next"]["url"]))


# --------------------------------------------------------------------------------------------- Practice

def _practice_record(site: dict, works: list[dict], prefix: str) -> str:
    p = site["practice"]
    fp = _fp(site, "practice")
    intro = "".join(f"<p>{esc(x)}</p>" for x in p["intro"])
    mods = []
    for m in p["modules"]:
        links = "".join(link(l["url"], l["label"], prefix=prefix) for l in (m.get("links") or []))
        links = f'<div class="record-links">{links}</div>' if links else ""
        mods.append(
            f'<article class="module" id="{esc(m["id"])}"><header><span class="module-no">{esc(m["index"])}</span>'
            f'<h3>{esc(m["title"])}</h3></header><div class="module-text"><p>{esc(m["text"])}</p>{links}</div>'
            f'<figure><img loading="lazy" alt="{esc(m["alt"])}" src="{esc(prefix + m["image"])}"><figcaption>{esc(m["caption"])}</figcaption></figure></article>')
    return (f'<section class="record" aria-labelledby="record-h"><h2 id="record-h" class="record-title">{esc(fp.get("record_title", "The practice in full"))}</h2>'
            f'<div class="record-lede"><p>{esc(fmt(p["mast"], works))}</p>{intro}</div>{"".join(mods)}</section>')


def render_practice(site: dict, works: list[dict]):
    prefix = "../"
    fp = _fp(site, "practice")
    scr = screen(kicker_html=kicker(*fp["kicker"]), title_html=_title(fp), art=art.etch_svg(art.ETCH_FOR["practice"]),
                 lede=fp["text"], actions=link(fp["link"]["url"], fp["link"]["label"], prefix=prefix, cls="red-link"), cls="screen-compact")
    main = scr + _practice_record(site, works, prefix)
    out = "practice/index.html"
    return out, document(output=out, title=page_title(site, "Practice"), description=fp["description"],
                         canonical=site["site_origin"] + "/practice/", current="practice", body_class="page-practice", paper="practice",
                         main=main, foot=_foot(fp, prefix), site=site, **share(site, "practice"))


# --------------------------------------------------------------------------------------------- About

def _about_record(site: dict, works: list[dict], prefix: str) -> str:
    a = site["about"]
    fp = _fp(site, "about")
    paras = "".join(f"<p>{esc(fmt(x, works))}</p>" for x in [a["mast"], *a["paragraphs"]])
    facts = []
    for fact in a["facts"]:
        lines = "<br>".join(esc(x) for x in fact["detail"].split("\n"))
        url = fact.get("url")
        if url:
            ext = is_external(url)
            attrs = ' target="_blank" rel="noopener noreferrer"' if ext else ""
            hidden = f'<span class="sr-only"> ({NEW_TAB})</span>' if ext else ""
            lines = f'<a href="{esc(site_href(url, prefix))}"{attrs}>{lines}{hidden}</a>'
        facts.append(f'<div class="fact"><dt>{esc(fact["term"])}</dt><dd>{lines}</dd></div>')
    cv = site["documents"]["cv"]
    cv_href = site["site_origin"].rstrip("/") + "/" + cv["path"].lstrip("/")
    cv_link = (f'<p class="record-links"><a class="red-link" href="{esc(cv_href)}" download="Mohammad_Zare_AcademicCV.pdf">'
               f'{esc(cv["label"])} <span class="arr" aria-hidden="true">↓</span></a></p>')
    return (f'<section class="record" aria-labelledby="record-h"><h2 id="record-h" class="record-title">{esc(fp.get("record_title", "Biography and records"))}</h2>'
            f'<div class="record-lede">{paras}{cv_link}</div><dl class="facts">{"".join(facts)}</dl></section>')


def render_about(site: dict, works: list[dict]):
    prefix = "../"
    fp = _fp(site, "about")
    scr = screen(kicker_html=kicker(*fp["kicker"]), title_html=_title(fp), art=art.etch_svg(art.ETCH_FOR["about"]),
                 lede=fp["text"], actions=link(fp["link"]["url"], fp["link"]["label"], prefix=prefix, cls="red-link"), cls="screen-compact")
    out = "about/index.html"
    return out, document(output=out, title=page_title(site, "About"), description=fp["description"],
                         canonical=site["site_origin"] + "/about/", current="about", body_class="page-about", paper="about",
                         main=scr + _about_record(site, works, prefix), foot=_foot(fp, prefix), site=site,
                         jsonld=[person_jsonld(site)], **share(site, "about"))


# --------------------------------------------------------------------------------------------- Contact

def render_contact(site: dict, works: list[dict]):
    prefix = "../"
    fp = _fp(site, "contact")
    email = link("mailto:" + site["email"], site["email"], prefix=prefix, cls="red-link email")
    profiles = (f'<p class="profiles">{link(site["github_profile"], "GitHub", prefix=prefix, cls="red-link")}'
                f'{link(site["linkedin"], "LinkedIn", prefix=prefix, cls="red-link")}</p>')
    scr = screen(kicker_html=kicker(*fp["kicker"]), title_html=_title(fp), art=art.etch_svg(art.ETCH_FOR["contact"]),
                 lede=fp["text"], actions=f'<p>{email}</p>{profiles}', cls="screen-contact screen-compact")
    out = "contact/index.html"
    return out, document(output=out, title=page_title(site, "Contact"), description=fp["description"],
                         canonical=site["site_origin"] + "/contact/", current="contact", body_class="page-contact", paper="contact",
                         main=scr, foot=_foot(fp, prefix), site=site, **share(site, "contact"))


# --------------------------------------------------------------------------------------------- Missing page (404)

def render_missing(site: dict, works: list[dict]):
    """404.html. GitHub Pages serves it with HTTP 404 at any depth, so every link and asset is root-absolute."""
    prefix = "/"
    fp = _fp(site, "missing")
    scr = screen(kicker_html=kicker(*fp["kicker"]), title_html=_title(fp), lede=fp["text"], cls="screen-missing")
    out = "404.html"
    return out, document(output=out, title=page_title(site, "Missing page"), description=fp["description"],
                         canonical=None, robots="noindex,follow", current=None, body_class="page-missing", paper="cream",
                         main=scr, foot=_foot(fp, prefix), site=site, prefix=prefix)


# --------------------------------------------------------------------------------------------- redirect stubs

def redirect_stub(old: str, target: str, origin: str) -> str:
    """Static redirect page at `old` (path under dist) pointing at `target` (path under dist). noindex, canonical = target."""
    canonical = origin + "/" + target.replace("index.html", "")
    rel = posixpath.relpath(target, start=posixpath.dirname(old) or ".")
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="robots" content="noindex,follow">'
            f'<link rel="canonical" href="{esc(canonical)}"><meta http-equiv="refresh" content="0;url={esc(rel)}">'
            f'<title>Redirecting — The Black Bird Field</title></head><body><script>(function(){{var t={rel!r};'
            f"location.replace(t+(location.search||'')+(location.hash||''));}})();</script>"
            f'<p>This page has moved. <a href="{esc(rel)}">Continue →</a></p></body></html>')
