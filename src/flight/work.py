"""The eight work pages.   STUB from the foundation lane: the work lane replaces the body.

Stable signature (build.py calls it once per work, in order; returns (output_path, html)):

    render_work(site, works, w) -> ('works/<slug>/index.html', html)     '/works/<slug>/'   current='works'

Paper: document(paper=work_paper(w['order'])) picks the work's page colour (w1..w8; w1, w2, w4, w7 are dark; a ninth and
later work cycle through the eight).
Order: footer '← Works' + next work; the last work (DeadSearch) ends with '← Works' and 'Field →'.
Per-work Flight copy lives in w['flight'] (optional; the stub falls back to the existing fields).
"""
from __future__ import annotations

from renderers import esc

from .base import display_title, document, footer_nav, kicker, link, page_title, work_paper


def render_work(site: dict, works: list[dict], w: dict):
    prefix = "../../"
    fl = w.get("flight") or {}
    parts = w.get("title_parts") or [w["title"]]
    nxt = works[w["order"]] if w["order"] < len(works) else None
    foot = footer_nav(prefix, ("Works", "/works/"), (nxt["title"], f"/works/{nxt['slug']}/") if nxt else ("Field", "/"))
    kick = kicker(format(w["order"], "02d"), w["form"].upper(), str(w["year"]))
    title = display_title(parts[0], parts[1] if len(parts) > 1 else None)
    enter = link(w["live_url"], fl.get("enter_label", "Enter the work"), prefix=prefix, cls="red-link")
    main = (f'<section class="screen screen-work">{kick}{title}'
            f'<div class="lede"><p>{esc(fl.get("lede") or w["summary"])}</p></div>'
            f'<div class="actions">{enter}</div></section>')
    out = f"works/{w['slug']}/index.html"
    ld = {"@context": "https://schema.org", "@type": "CreativeWork", "name": w["title"], "creator": {"@type": "Person", "name": site["formal_name"], "alternateName": site["artistic_name"]},
          "dateCreated": str(w["year"]), "genre": w["form"], "url": w["live_url"]}
    return out, document(output=out, title=page_title(site, w["title"]), description=fl.get("description") or w["meta_description"],
                         canonical=site["site_origin"] + f"/works/{w['slug']}/", current="works", body_class="page-work",
                         paper=work_paper(w["order"]), main=main, foot=foot, site=site, jsonld=[ld],
                         og_image=f"assets/{w['asset_slug']}/poster-desktop.webp", og_alt=w["title"])
