"""Practice, About, Contact and the Missing page (404) as Flight screens, plus the redirect stub helper.

Every render_* returns (output_path, html) and build.py writes dist/<output_path>.

    render_practice(site, works) -> ('practice/index.html', html)
    render_about(site, works)    -> ('about/index.html', html)       Person JSON-LD; CV download kept in the record section
    render_contact(site, works)  -> ('contact/index.html', html)     email first, then GitHub ↗ and LinkedIn ↗ on one line
    render_missing(site, works)  -> ('404.html', html)               root-absolute links/assets, robots noindex
    redirect_stub(old, target, origin) -> html                       noindex canonical + refresh stub (used for /writing/, /research/, legacy .html)

Copy comes from content/site.json -> flight.pages.<screen> (the spec's screen copy). The quieter "record" section under
Practice and About is the pre-Flight page content (practice modules; about paragraphs, facts and CV), kept so editor fields keep meaning.

Optional Ink keys (a page builds without them): practice.work_links / practice.examples (per module id), about.byline /
about.record_paragraphs (indexes into [mast, *paragraphs] of the paragraphs shown).
"""
from __future__ import annotations

import json
import posixpath
import re
from pathlib import Path

from renderers import esc, fmt, fa_runs  # noqa: F401  (fa_runs re-exported for lanes)

from . import ink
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

_WRITING_DIR = Path(__file__).resolve().parents[2] / "content" / "writing"


def _position_svg(n: int, module_id: str) -> str:
    """Marginal drawing: the practice line at position n (the same geometry as the first-screen drawing), cropped to it."""
    groups = {g["name"]: g for g in ink.DRAWINGS["practice"]("wide")["groups"]}
    group = groups.get(f"position-{n}")
    if not group:
        return ""
    x = y = 0.0
    xs, ys = [], []
    for cmd, body in re.findall(r"([Ml])([^Ml]*)", group["d"]):
        nums = [float(v) for v in re.findall(r"-?(?:\d+\.?\d*|\.\d+)", body)]
        for i in range(0, len(nums) - 1, 2):
            x, y = (nums[i], nums[i + 1]) if cmd == "M" and i == 0 else (x + nums[i], y + nums[i + 1])
            xs.append(x)
            ys.append(y)
    edge = max(xs) + 12
    box = f"{min(xs) - 8:.0f} {min(ys) - 12:.0f} {edge - min(xs) + 10:.0f} {max(ys) - min(ys) + 24:.0f}"
    return (f'<svg class="position-mark" data-position="{esc(module_id)}" viewBox="{box}" aria-hidden="true" focusable="false">'
            f'<path class="position-margin" d="M{edge:.0f} {min(ys) - 8:.0f}V{max(ys) + 8:.0f}"/>'
            f'<path class="position-line" d="{group["d"]}"/></svg>')


def _source_example(ex: dict) -> tuple[str, str]:
    """A source passage beside the lines it became, read from the writing file (never retyped)."""
    path = _WRITING_DIR / f'{ex["writing"]}.json'
    if not path.is_file():
        return "", ""
    r = json.loads(path.read_text(encoding="utf-8"))["flight"]["reading"]
    lines = "".join(f"<span>{esc(line)}</span>" for line in r["poem"])
    return f'<p lang="fa" dir="rtl">{esc(r["excerpt"])}</p>', f'<p lang="fa" dir="rtl">{lines}</p>'


def _example(ex: dict | None, prefix: str) -> str:
    """One visible example, set as live text: what goes in (a) beside what comes of it (b)."""
    if not ex:
        return ""
    kind = ex.get("kind")
    if kind == "source":
        first, second = _source_example(ex)
    elif kind == "rule":
        rows = "".join(f"<div><dt>{esc(k)}</dt><dd>{esc(v)}</dd></div>" for k, v in ex["rule"])
        first, second = f"<dl>{rows}</dl>", f'<p>{esc(ex["output"])}</p>'
    else:
        log = "".join(f"<li>{esc(x)}</li>" for x in ex["consequence"])
        first, second = f'<p>{esc(ex["notice"])}</p>', f"<ul>{log}</ul>"
    if not first:
        return ""
    cols = "".join(f'<div class="ex-{side}"><p class="ex-label">{esc(label)}</p>{body}</div>'
                   for side, label, body in zip(("a", "b"), ex["labels"], (first, second)))
    note = f'<p class="ex-note">{esc(ex["note"])}</p>' if ex.get("note") else ""
    more = ""
    if ex.get("link"):
        more = f'<p class="ex-more">{link(ex["link"]["url"], ex["link"]["label"], prefix=prefix)}</p>'
    caption = f"<figcaption>{note}{more}</figcaption>" if note or more else ""
    return f'<figure class="example example-{esc(kind)}"><div class="ex-pair">{cols}</div>{caption}</figure>'


def _once(intro: list[str], lede: str) -> list[str]:
    """Keep the opening sentence once: drop it from the paragraph below when it stands there as a clause of its own
    ("... container. <lede without its full stop>; a short poem ..." -> "... container. A short poem ...")."""
    clause = lede.rstrip(".") + "; "
    out = []
    for para in intro:
        head, found, tail = para.partition(clause)
        out.append(head + tail[:1].upper() + tail[1:] if found else para)
    return out


def _practice_index(site: dict, fp: dict, prefix: str) -> str:
    rows = []
    works_links = fp.get("work_links") or {}
    for m in site["practice"]["modules"]:
        work = works_links.get(m["id"])
        work = link(work["url"], work["label"], prefix=prefix, cls="pindex-work") if work else ""
        rows.append(f'<li><span class="pindex-no" aria-hidden="true">{esc(m["index"])}</span>'
                    f'<a class="pindex-title" href="#{esc(m["id"])}">{esc(m["title"])} <span class="arr" aria-hidden="true">↓</span></a>'
                    f'<p>{esc(m.get("home_text", ""))}</p>{work}</li>')
    return f'<ol class="pindex">{"".join(rows)}</ol>'


def _practice_record(site: dict, works: list[dict], prefix: str) -> str:
    p = site["practice"]
    fp = _fp(site, "practice")
    intro = "".join(f"<p>{esc(x)}</p>" for x in _once(p["intro"], fp["text"]))
    examples = fp.get("examples") or {}
    mods = []
    for n, m in enumerate(p["modules"], start=1):
        links = "".join(link(l["url"], l["label"], prefix=prefix) for l in (m.get("links") or []))
        links = f'<div class="record-links">{links}</div>' if links else ""
        shown = _example(examples.get(m["id"]), prefix)
        if not shown and m.get("image"):   # a module without a text example keeps its picture
            shown = (f'<figure class="example"><img loading="lazy" alt="{esc(m["alt"])}" src="{esc(prefix + m["image"])}">'
                     f'<figcaption>{esc(m["caption"])}</figcaption></figure>')
        mods.append(
            f'<article class="module" id="{esc(m["id"])}"><header><span class="module-no">{esc(m["index"])}</span>'
            f'<h3>{esc(m["title"])}</h3>{_position_svg(n, m["id"])}</header>{shown}'
            f'<div class="module-text"><p>{esc(m["text"])}</p>{links}</div></article>')
    return (f'<section class="record" aria-labelledby="record-h"><h2 id="record-h" class="record-title">{esc(fp.get("record_title", "The practice in full"))}</h2>'
            f'<div class="record-lede"><p>{esc(fmt(p["mast"], works))}</p>{intro}</div>{"".join(mods)}</section>')


def render_practice(site: dict, works: list[dict]):
    prefix = "../"
    fp = _fp(site, "practice")
    scr = screen(kicker_html=kicker(*fp["kicker"]), title_html=_title(fp), art=ink.drawing_html("practice"),
                 lede=fp["text"], actions=_practice_index(site, fp, prefix), cls="ink-screen screen-practice")
    main = scr + _practice_record(site, works, prefix)
    out = "practice/index.html"
    return out, document(output=out, title=page_title(site, "Practice"), description=fp["description"],
                         canonical=site["site_origin"] + "/practice/", current="practice", body_class="page-practice", paper="practice",
                         main=main, foot=_foot(fp, prefix), site=site, **share(site, "practice"))


# --------------------------------------------------------------------------------------------- About

def _about_record(site: dict, works: list[dict], prefix: str) -> str:
    a = site["about"]
    fp = _fp(site, "about")
    everything = [a["mast"], *a["paragraphs"]]
    keep = fp.get("record_paragraphs")
    shown = [everything[i] for i in keep if 0 <= i < len(everything)] if keep else everything
    paras = "".join(f"<p>{esc(fmt(x, works))}</p>" for x in shown)
    cv_path = site["documents"]["cv"]["path"].lstrip("/")
    facts = []
    for fact in a["facts"]:
        lines = "<br>".join(esc(x) for x in fact["detail"].split("\n"))
        url = fact.get("url")
        if url:
            if url.endswith(cv_path):   # the one CV target downloads, like the link at the top
                attrs, hidden = ' download="Mohammad_Zare_AcademicCV.pdf"', ""
            else:
                ext = is_external(url)
                attrs = ' target="_blank" rel="noopener noreferrer"' if ext else ""
                hidden = f'<span class="sr-only"> ({NEW_TAB})</span>' if ext else ""
            lines = f'<a href="{esc(site_href(url, prefix))}"{attrs}>{lines}{hidden}</a>'
        facts.append(f'<div class="fact"><dt>{esc(fact["term"])}</dt><dd>{lines}</dd></div>')
    return (f'<section class="record" aria-labelledby="record-h"><h2 id="record-h" class="record-title">{esc(fp.get("record_title", "Biography and records"))}</h2>'
            f'<div class="record-lede">{paras}</div><dl class="facts">{"".join(facts)}</dl></section>')


def render_about(site: dict, works: list[dict]):
    prefix = "../"
    fp = _fp(site, "about")
    title = _title(fp)
    if fp.get("byline"):
        title = title.replace("<h1 ", '<h1 aria-describedby="about-name" ', 1) + f'<p class="byline" id="about-name">{esc(fp["byline"])}</p>'
    cv = site["documents"]["cv"]
    cv_href = site["site_origin"].rstrip("/") + "/" + cv["path"].lstrip("/")
    actions = (link(fp["link"]["url"], fp["link"]["label"], prefix=prefix, cls="ink-link ink-link-main")
               + f'<a class="ink-link" href="{esc(cv_href)}" download="Mohammad_Zare_AcademicCV.pdf">Academic CV (PDF)</a>'
               + link("/contact/", "Contact", prefix=prefix, cls="ink-link"))
    scr = screen(kicker_html=kicker(*fp["kicker"]), title_html=title, art=ink.drawing_html("about"),
                 lede=fp["text"], actions=actions, cls="ink-screen screen-about")
    out = "about/index.html"
    return out, document(output=out, title=page_title(site, "About"), description=fp["description"],
                         canonical=site["site_origin"] + "/about/", current="about", body_class="page-about", paper="about",
                         main=scr + _about_record(site, works, prefix), foot=_foot(fp, prefix), site=site,
                         jsonld=[person_jsonld(site)], **share(site, "about"))


# --------------------------------------------------------------------------------------------- Contact

def render_contact(site: dict, works: list[dict]):
    prefix = "../"
    fp = _fp(site, "contact")
    address = esc(site["email"])
    copy = ('<div class="copy-row"><button type="button" class="ink-link ink-link-main copy-btn" data-copy-email>Copy email</button>'
            '<p class="copy-status" role="status" aria-live="polite" data-copy-status '
            'data-ok="Email address copied." data-fail="Copying was blocked. The address is selected; copy it by hand."></p></div>')
    profiles = (f'<p class="profiles">{link(site["github_profile"], "GitHub", prefix=prefix)}'
                f'{link(site["linkedin"], "LinkedIn", prefix=prefix)}</p>')
    actions = (f'<p class="email-line"><a class="email" data-email href="mailto:{address}">{address}</a></p>{copy}'
               f'<p class="prompt">{esc(fp["text"])}</p>{profiles}')
    scr = screen(kicker_html=kicker(*fp["kicker"]), title_html=_title(fp), art=ink.drawing_html("contact"),
                 actions=actions, cls="ink-screen screen-contact")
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
