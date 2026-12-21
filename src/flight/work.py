"""The eight work pages (and any later work: one record plus assets).

Stable signature (build.py calls it once per work, in order; returns (output_path, html)):

    render_work(site, works, w) -> ('works/<slug>/index.html', html)     '/works/<slug>/'   current='works'

Page = the Flight screen, then a quieter record.

Flight screen (section.screen.screen-work)
    kicker "NN / FORM · 2026", ONE h1 (line 1 roman, line 2 italic), the still (a link to the work, accessible name
    "Enter <title>") with the work's etching behind it, the introduction, "Enter the work ↗" (+ an optional related
    link, + an optional Persian line), then footer "← Works" and the next work ("Field →" after the last one).
Record (section.work-record)
    Everything else in the manifest, in the same typography: context, reading conditions, the three views (lazy),
    optional annex, edition and identity, citation, repository link.

Copy: w['flight'] (optional) holds the Flight copy; without it the page falls back to title / form / summary /
feature_image, so a freshly scaffolded work still builds. Keys (all optional):
    form            kicker form, sentence case ("Hypergraph research poem"); shown uppercase, used as JSON-LD genre
    title_lines     1-2 strings, the two display lines ("The Black", "Bird")
    intro           the introduction under the title          description   <meta description> (default meta_description)
    still           image role shown on the screen            image_alt     description of the still
    related         {label, url}  one extra red link          persian_line  a Persian line shown rtl with lang=fa
    share_alt       description of the share image (must contain the title)        enter_label  default "Enter the work"
Paper: document(paper=work_paper(order)). The editor preview (public/admin/preview-render.js) mirrors this module.
"""
from __future__ import annotations

import re
import struct
from functools import lru_cache
from pathlib import Path

from renderers import esc, fa_runs

from .art import etch_svg
from .base import NEW_TAB, document, footer_nav, kern_w, link, page_title, share, work_paper

PUBLIC = Path(__file__).resolve().parents[2] / "public"
LONG_LINE = 9  # a title line this long is set a little smaller so it never reaches the etching beside it


@lru_cache(maxsize=None)
def image_size(path: str) -> tuple[int, int] | None:
    """Width, height of a WebP file (VP8, VP8L or VP8X header), or None if it cannot be read."""
    try:
        with open(path, "rb") as f:
            head = f.read(32)
    except OSError:
        return None
    if len(head) < 30 or head[:4] != b"RIFF" or head[8:12] != b"WEBP":
        return None
    kind = head[12:16]
    if kind == b"VP8X":
        return int.from_bytes(head[24:27], "little") + 1, int.from_bytes(head[27:30], "little") + 1
    if kind == b"VP8L":
        bits = struct.unpack("<I", head[21:25])[0]
        return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
    if kind == b"VP8 ":
        w, h = struct.unpack("<HH", head[26:30])
        return w & 0x3FFF, h & 0x3FFF
    return None


def _size_attrs(asset: str, role: str) -> str:
    size = image_size(str(PUBLIC / "assets" / asset / f"{role}-desktop.webp"))
    return f' width="{size[0]}" height="{size[1]}"' if size else ""


def flight_copy(w: dict) -> dict:
    """The page copy: the work's flight block, every missing key falling back to the older manifest fields."""
    fl = w.get("flight") or {}
    still = fl.get("still") or w["feature_image"]
    view_alt = next((v["alt"] for v in w["views"]["items"] if v["role"] == still), "")
    return {
        "form": fl.get("form") or w["form"],
        "lines": fl.get("title_lines") or w.get("title_parts") or [w["title"]],
        "intro": fl.get("intro") or w["summary"],
        "description": fl.get("description") or w["meta_description"],
        "still": still,
        "image_alt": fl.get("image_alt") or view_alt or f"{w['title']} selected view",
        "related": fl.get("related"),
        "persian": fl.get("persian_line"),
        "enter": fl.get("enter_label") or "Enter the work",
        "share_alt": fl.get("share_alt"),
    }


def _title_html(w: dict, lines: list[str]) -> str:
    """One h1. The lines are blocks, so no space is needed between them; none is written after a hyphen or inside a
    one-word title ('Grave-' + 'Machine', 'Dead' + 'Search') so the heading reads as the real title."""
    long = " is-long" if max(len(x) for x in lines) >= LONG_LINE else ""
    inner = f'<span class="l1">{kern_w(lines[0])}</span>'
    if len(lines) > 1:
        glue = "" if lines[0].endswith("-") or "".join(lines) == w["title"] else " "
        inner += f'{glue}<span class="l2">{kern_w(lines[1])}</span>'
    return f'<h1 class="display{long}">{inner}</h1>'


def _kicker(w: dict, form: str) -> str:
    sep = '<span class="sep" aria-hidden="true">{}</span>'
    return (f'<p class="kicker"><span>{w["order"]:02d}</span>{sep.format("/")}<span class="kform">{esc(form)}</span>'
            f'<span class="ky">{sep.format("·")}<span>{esc(w["year"])}</span></span></p>')


def _still(w: dict, c: dict, prefix: str) -> str:
    src = f"{prefix}assets/{w['asset_slug']}/{c['still']}-desktop.webp"
    img = (f'<img src="{esc(src)}" alt="{esc(c["image_alt"])}"{_size_attrs(w["asset_slug"], c["still"])} '
           f'loading="lazy" decoding="async">')
    return (f'<a class="work-still" href="{esc(w["live_url"])}" target="_blank" rel="noopener noreferrer">'
            f'<span class="sr-only">Enter {esc(w["title"])} ({NEW_TAB}) </span>{img}</a>')


def _view(w: dict, v: dict, prefix: str) -> str:
    base = f"{prefix}assets/{w['asset_slug']}/{v['role']}-desktop.webp"
    img = (f'<img src="{esc(base)}" alt="{esc(v["alt"])}"{_size_attrs(w["asset_slug"], v["role"])} loading="lazy" decoding="async">')
    return (f'<li class="record-view"><figure>{img}<figcaption><span class="view-no">{esc(v["number"])}</span>'
            f'<h3>{esc(v["title"])}</h3><p>{fa_runs(esc(v["text"]))}</p></figcaption></figure></li>')


def _links(items, prefix: str) -> str:
    out = "".join(link(x["url"], x["label"], prefix=prefix, cls="red-link") for x in items)
    return f'<div class="actions record-links">{out}</div>' if out else ""


def _record(site: dict, w: dict, prefix: str) -> str:
    ctx = w["context"]
    paras = "".join(f"<p>{fa_runs(esc(p))}</p>" for p in ctx["paragraphs"])
    coda = f'<p class="coda">{esc(ctx["coda"])}</p>' if ctx.get("coda") else ""
    def cond(c: dict) -> str:
        note = f'<p class="note">{esc(c["note"])}</p>' if c["note"] else ""
        return f'<li><span class="step">{esc(c["label"])}</span><p>{esc(c["title"])}</p>{note}</li>'
    conds = "".join(cond(c) for c in w["prelude"]["items"])
    views = "".join(_view(w, v, prefix) for v in w["views"]["items"])
    def block(cls: str, kick: str, h2: str, body: str) -> str:
        return f'<div class="record-block {cls}"><div class="rb-head">{kick}{h2}</div><div class="rb-body">{body}</div></div>'
    annex = ""
    if w.get("annex"):
        ax = w["annex"]
        axp = "".join(f"<p>{esc(p)}</p>" for p in ax["paragraphs"])
        annex = block("record-annex", f'<p class="kicker"><span>{esc(ax["label"])}</span></p>', f'<h2>{esc(ax["title"])}</h2>',
                      f'<div class="prose">{axp}</div>{_links(ax.get("links", []), prefix)}')
    cite = w["citation"]
    citation = f'{esc(cite["author"])} <em>{fa_runs(esc(cite["title"]))}</em>. {esc(cite["rest"])}'
    rows = [
        ("Form", esc(w["form"])), ("Artist", esc(site["artistic_name"])), ("Citation name", esc(site["formal_name"])),
        ("Edition / build", esc(w["identity"]["edition"])), ("Language", esc(w["identity"]["language"])),
        ("Encounter", esc(w["identity"]["encounter"])),
        ("Live work", link(w["live_url"], "Open work", prefix=prefix)),
        ("Repository", link(w["repository_url"], "Open source record", prefix=prefix)),
        ("Citation", citation),
    ]
    dl = "".join(f"<div><dt>{k}</dt><dd>{v}</dd></div>" for k, v in rows)
    slash = '<span class="sep" aria-hidden="true">/</span>'
    parts = [
        block("record-context", f'<p class="kicker"><span>Record</span>{slash}<span>Context</span></p>',
              f'<h2 id="record-title">{esc(ctx["title"])}</h2>', f'<div class="prose">{paras}</div>{coda}{_links(ctx.get("links", []), prefix)}'),
        block("record-conditions", f'<p class="kicker"><span>{esc(w["prelude"]["label"])}</span></p>', "", f"<ol>{conds}</ol>"),
        (f'<div class="record-block record-views"><div class="rb-head"><p class="kicker"><span>Selected views</span></p><h2>{esc(w["views"]["title"])}</h2></div>'
         f'<div class="rb-body"><p class="views-intro">{esc(w["views"]["intro"])}</p><ol class="views">{views}</ol></div></div>'),
        annex,
        block("record-id", '<p class="kicker"><span>Edition and access</span></p>', "<h2>Work identity</h2>", f"<dl>{dl}</dl>"),
    ]
    return f'<section class="work-record" aria-labelledby="record-title">{"".join(parts)}</section>'


def render_work(site: dict, works: list[dict], w: dict):
    prefix = "../../"
    c = flight_copy(w)
    nxt = works[w["order"]] if w["order"] < len(works) else None
    foot = footer_nav(prefix, ("Works", "/works/"), (nxt["title"], f"/works/{nxt['slug']}/") if nxt else ("Field", "/"))

    actions = link(w["live_url"], c["enter"], prefix=prefix, cls="red-link")
    if c["related"]:
        actions += link(c["related"]["url"], c["related"]["label"], prefix=prefix, cls="red-link")
    persian = f'<p class="work-fa" lang="fa" dir="rtl">{esc(c["persian"])}</p>' if c["persian"] else ""
    art = f'<div class="work-art" aria-hidden="true">{etch_svg((w["order"] - 1) % 9)}</div>'
    screen = (
        f'<section class="screen screen-work">{_kicker(w, c["form"])}'
        f'<div class="work-top">{_title_html(w, c["lines"])}<div class="work-media">{art}{_still(w, c, prefix)}</div></div>'
        f'<div class="lede"><p>{esc(c["intro"])}</p></div><div class="actions">{actions}</div>{persian}</section>')
    main = screen + _record(site, w, prefix)

    out = f"works/{w['slug']}/index.html"
    still_url = f"{site['site_origin']}/assets/{w['asset_slug']}/{c['still']}-desktop.webp"
    ld = {"@context": "https://schema.org", "@type": "CreativeWork", "name": w["title"], "url": w["live_url"],
          "dateCreated": str(w["year"]), "datePublished": str(w["year"]), "genre": c["form"], "image": still_url,
          "description": c["description"],
          "creator": {"@type": "Person", "name": site["formal_name"], "alternateName": site["artistic_name"],
                      "url": site["site_origin"] + "/"}}
    img = share(site, w["slug"])
    if img:
        img["og_alt"] = c["share_alt"] or f"{w['title']}: {c['image_alt']}"
    else:
        img = {"og_image": f"assets/{w['asset_slug']}/{c['still']}-desktop.webp", "og_alt": c["share_alt"] or f"{w['title']}: {c['image_alt']}"}
    return out, document(output=out, title=page_title(site, w["title"]), description=c["description"],
                         canonical=site["site_origin"] + f"/works/{w['slug']}/", current="works", body_class="page-work",
                         paper=work_paper(w["order"]), main=main, foot=foot, site=site, jsonld=[ld], **img)
