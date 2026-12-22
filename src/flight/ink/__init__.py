"""Broken-ink drawings: deterministic SVG generators shared by the site and the Figma file.

    field_html(kind)     kind 'home' | 'works' -> the resting field, wide and touch, inlined at build time
    drawing_html(slug)   the page's red drawing, wide and touch; '' for a slug that has none
    has_drawing(slug)

Everything is decorative (aria-hidden), complete without JavaScript, and has no inline style (the CSP forbids it). CSS shows
.ink-wide above 860px and .ink-touch below, colours strokes with var(--red), and JS may only move or fade [data-role=near].
"""
from __future__ import annotations

from functools import lru_cache

from . import field, works_a, works_b

DRAWINGS = {**works_a.DRAWINGS, **works_b.DRAWINGS}
DEPTHS = ("far", "middle", "near")


def has_drawing(slug: str) -> bool:
    return slug in DRAWINGS


@lru_cache(maxsize=None)
def field_html(kind: str) -> str:
    def svg(k: str, cls: str, box: str) -> str:
        groups = "".join(f'<g data-depth="{d}"><path fill="{fill}" opacity="{op}" d="{p}"/></g>'
                         for d, (p, fill, op) in zip(DEPTHS, field.field_paths(k)))
        return f'<svg class="{cls}" viewBox="{box}" aria-hidden="true" focusable="false">{groups}</svg>'
    return ('<div class="ink-field" data-ink-field aria-hidden="true">'
            + svg(kind, "ink-wide", "0 0 1440 940") + svg(kind + "-touch", "ink-touch", "0 0 390 844") + "</div>")


@lru_cache(maxsize=None)
def drawing_html(slug: str) -> str:
    if slug not in DRAWINGS:
        return ""

    def svg(kind: str) -> str:
        art = DRAWINGS[slug](kind)
        groups = "".join(f'<path data-role="{g["role"]}" data-name="{g["name"]}" stroke-width="{g["stroke_width"]}" '
                         f'opacity="{g["opacity"]}" d="{g["d"]}"/>' for g in art["groups"])
        return f'<svg class="ink-{kind}" viewBox="{art["viewBox"]}" aria-hidden="true" focusable="false">{groups}</svg>'
    return f'<div class="ink-drawing" data-ink-drawing="{slug}" aria-hidden="true">{svg("wide")}{svg("touch")}</div>'
