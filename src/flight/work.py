"""The eight work pages (and any later work: one record plus assets).

Stable signature (build.py calls it once per work, in order; returns (output_path, html)):

    render_work(site, works, w) -> ('works/<slug>/index.html', html)     '/works/<slug>/'   current='works'

Page = the first screen, "See inside", then a quieter record.

First screen (section.screen.screen-work)
    kicker "NN / FORM · 2026", ONE h1 (+ an optional Persian line on the title's baseline), the work's red ink drawing
    (flight.ink; a work without one gets the old etching), the introduction, the "before entry" line, one marked action
    ("Enter the work ↗"), then "See inside ↓", "Record ↓" and an optional related link. No screenshot.
See inside (section.see, only when the manifest has see_inside.frames)
    Real figures. Each frame: image (+ mobile_image below 861px), title, caption, "Full image" (a plain link to the file;
    public/js/30-viewer.js opens it in a dialog). A frame with reveal is inside a closed <details>.
Record (section.work-record)
    Context, reading conditions, optional annex, edition and identity, citation, repository link. A work without
    see_inside still shows its three views here.

Copy: w['flight'] (optional) holds the first-screen copy; without it the page falls back to title / form / summary,
so a freshly scaffolded work still builds. Keys (all optional):
    form            kicker form, sentence case ("Hypergraph research poem"); shown uppercase, used as JSON-LD genre
    title_lines     1-2 strings, the two display lines ("The Black", "Bird")
    intro           the introduction under the title          description   <meta description> (default meta_description)
    before_entry    one line above the action: what to know before entering
    still           image role used for sharing and JSON-LD   image_alt     description of that still
    related         {label, url}  one extra red link          persian_line  a Persian line shown rtl with lang=fa
    share_alt       description of the share image (must contain the title)        enter_label  default "Enter the work"
w['see_inside'] (optional): {intro, frames:[{title, caption, alt, image, mobile_image, mobile_alt, mobile_caption, full,
    mobile_full, note, width, place, ground, reveal}]}. File names are inside public/assets/<asset_slug>/.
Paper: document(paper=work_paper(order)). The editor preview (public/admin/preview-render.js) mirrors this module; it
reads the drawings from public/admin/drawings.json, which src/build.py rewrites from flight.ink.
"""
from __future__ import annotations

import re
import struct
from functools import lru_cache
from pathlib import Path

from renderers import esc, fa_runs

from . import ink
from .art import etch_svg
from .base import document, footer_nav, kern_w, link, page_title, share, work_paper

PUBLIC = Path(__file__).resolve().parents[2] / "public"
LONG_LINE = 9  # a title line this long is set a little smaller so it stays inside the copy column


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
        "before": fl.get("before_entry"),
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


def _dims(asset: str, name: str) -> str:
    size = image_size(str(PUBLIC / "assets" / asset / name))
    return f' width="{size[0]}" height="{size[1]}"' if size else ""


def _frame(w: dict, f: dict, prefix: str) -> str:
    asset = w["asset_slug"]
    base = f"{prefix}assets/{asset}/"
    image, mobile = f["image"], f.get("mobile_image") or f["image"]
    source = ""
    if mobile != image:
        source = f'<source media="(max-width:860px)" srcset="{esc(base + mobile)}"{_dims(asset, mobile)}>'
    narrow_alt = f' data-alt-narrow="{esc(f["mobile_alt"])}"' if f.get("mobile_alt") else ""
    img = (f'<img src="{esc(base + image)}" alt="{esc(f["alt"])}"{narrow_alt}{_dims(asset, image)} '
           f'loading="lazy" decoding="async">')
    note = f'<p class="see-note">{esc(f["note"])}</p>' if f.get("note") else ""
    if f.get("mobile_caption"):
        caption = (f'<p class="cap-wide">{fa_runs(esc(f["caption"]))}</p>'
                   f'<p class="cap-narrow">{fa_runs(esc(f["mobile_caption"]))}</p>')
    else:
        caption = f'<p>{fa_runs(esc(f["caption"]))}</p>'
    full = f.get("full") or image
    mobile_full = f.get("mobile_full") or full
    narrow_full = f' data-zoom-narrow="{esc(base + mobile_full)}"' if mobile_full != full else ""
    zoom = (f'<a class="see-full" href="{esc(base + full)}" data-zoom{narrow_full} data-zoom-title="{esc(f["title"])}">'
            f'Full image<span class="sr-only">: {esc(f["title"])}</span></a>')
    return (f'<figure><picture>{source}{img}</picture><figcaption><h3>{esc(f["title"])}</h3>{note}{caption}{zoom}'
            f'</figcaption></figure>')


def _see_inside(w: dict, prefix: str) -> str:
    si = w.get("see_inside") or {}
    frames = si.get("frames") or []
    if not frames:
        return ""
    rows = []
    for f in frames:
        ground = f" g-{f['ground']}" if f.get("ground") else ""
        layout = f"see-item w{f.get('width') or '100'} p-{f.get('place') or 'below'}"
        figure = _frame(w, f, prefix)
        if f.get("reveal"):
            item = (f'<details class="{esc(layout)}"><summary><span class="see-show">Show the ending</span> '
                    f'<span class="see-reveal-title">{esc(f["title"])}</span></summary>{figure}</details>')
        else:
            item = f'<div class="{esc(layout)}">{figure}</div>'
        rows.append(f'<div class="see-row{esc(ground)}">{item}</div>')
    intro = f'<p class="see-intro">{esc(si["intro"])}</p>' if si.get("intro") else ""
    return (f'<section class="see" id="see-inside" aria-labelledby="see-title"><div class="see-head">'
            f'<h2 class="kicker" id="see-title">See inside</h2>{intro}</div>{"".join(rows)}</section>')


def _view(w: dict, v: dict, prefix: str) -> str:
    base = f"{prefix}assets/{w['asset_slug']}/{v['role']}-desktop.webp"
    img = (f'<img src="{esc(base)}" alt="{esc(v["alt"])}"{_size_attrs(w["asset_slug"], v["role"])} loading="lazy" decoding="async">')
    return (f'<li class="record-view"><figure>{img}<figcaption><span class="view-no">{esc(v["number"])}</span>'
            f'<h3>{esc(v["title"])}</h3><p>{fa_runs(esc(v["text"]))}</p></figcaption></figure></li>')


def _views(w: dict, prefix: str) -> str:
    """The three selected views: only for a work that has no "See inside" frames yet."""
    if (w.get("see_inside") or {}).get("frames"):
        return ""
    views = "".join(_view(w, v, prefix) for v in w["views"]["items"])
    return (f'<div class="record-block record-views"><div class="rb-head"><p class="kicker"><span>Selected views</span></p><h2>{esc(w["views"]["title"])}</h2></div>'
            f'<div class="rb-body"><p class="views-intro">{esc(w["views"]["intro"])}</p><ol class="views">{views}</ol></div></div>')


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
        _views(w, prefix),
        annex,
        block("record-id", '<p class="kicker"><span>Edition and access</span></p>', "<h2>Work identity</h2>", f"<dl>{dl}</dl>"),
    ]
    return f'<section class="work-record" aria-labelledby="record-title">{"".join(parts)}</section>'


def render_work(site: dict, works: list[dict], w: dict):
    prefix = "../../"
    c = flight_copy(w)
    nxt = works[w["order"]] if w["order"] < len(works) else None
    foot = footer_nav(prefix, ("Works", "/works/"), (nxt["title"], f"/works/{nxt['slug']}/") if nxt else ("Field", "/"))

    actions = link(w["live_url"], c["enter"], prefix=prefix, cls="red-link work-enter")
    see = _see_inside(w, prefix)
    more = link("#see-inside", "See inside", prefix=prefix, arrow="↓", cls="work-jump") if see else ""
    more += link("#record-title", "Record", prefix=prefix, arrow="↓", cls="work-jump")
    if c["related"]:
        more += link(c["related"]["url"], c["related"]["label"], prefix=prefix, cls="red-link")
    persian = f'<p class="work-fa" lang="fa" dir="rtl">{esc(c["persian"])}</p>' if c["persian"] else ""
    before = f'<p class="work-before">{esc(c["before"])}</p>' if c["before"] else ""
    art = ink.drawing_html(w["slug"]) or etch_svg((w["order"] - 1) % 9)
    screen = (
        f'<section class="screen screen-work">{_kicker(w, c["form"])}'
        f'<div class="work-head">{_title_html(w, c["lines"])}{persian}</div>'
        f'<div class="work-media" aria-hidden="true">{art}</div>'
        f'<div class="lede"><p>{esc(c["intro"])}</p></div>{before}'
        f'<div class="actions">{actions}</div><div class="work-more">{more}</div></section>')
    main = screen + see + _record(site, w, prefix)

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
