"""Etchings: the nine thin red line drawings that sit beside page titles (port of the prototype's etch(j)).

API
    etch_path(j)             -> SVG path data string (j in 0..8), identical to the prototype's output
    etch_svg(j, cls='')      -> '<svg class="etch etch-J ..." aria-hidden="true">' string, 600x600 viewBox. Colour and
                                stroke width come from CSS (.etch path uses var(--red)), so dark papers recolour it for free.
    ETCH_FOR                 -> which variant each screen uses (practice 0, about 1, contact 7, research 8, archive 8)

The SVG is decorative: aria-hidden, not focusable, no title.
"""
from __future__ import annotations

import math
import re

ETCH_FOR = {"practice": 0, "about": 1, "contact": 7, "research": 8, "archive": 8}
VARIANTS = 9
_TRUNC = re.compile(r"(\.\d)\d+")


def _n(v: float) -> str:
    """Number -> string like JavaScript's String(number) (no trailing .0, no -0)."""
    if v == int(v):
        return str(int(v))
    return repr(v)


def etch_path(j: int) -> str:
    if not 0 <= j < VARIANTS:
        raise ValueError(f"etch variant must be 0..{VARIANTS - 1}, got {j}")
    r, c = math.sin, math.cos
    out: list[str] = []
    for i in range(78):
        a = i * 0.081
        b = 90 + 70 * r(3 * a)
        x = 300 + 185 * c(a)
        y = 300 + 185 * r(a)
        n = _n
        out.append([
            "M300 300L" + n(x) + " " + n(y) + "l" + n(b * c(5 * a)) + " " + n(b * r(5 * a)),
            "M" + n(160 + i * 4) + " 590 Q" + n(70 + i * 5) + " 390 348 25",
            "M90 " + n(50 + i * 6) + "h" + n(180 + b) + "m34 0h" + n(175 - b),
            "M" + n(x) + " " + n(y) + "Q300 " + n(120 + b) + " " + n(600 - x) + " " + n(600 - y),
            "M22 " + n(170 + i * 3) + "Q" + n(150 + b) + " " + n(i * 5) + " 300 300T578 " + n(170 + i * 3),
            "M" + n(42 + i * 3) + " " + n(60 + i * 2) + "h275v192h-275Z",
            "M300 20V" + n(70 + i * 5) + "l" + n(b * c(a * 8)) + " " + n(b * r(a * 8)),
            "M" + n(x) + " " + n(y) + "h" + n(b / 2) + "v" + n(b / 3) + "h-" + n(b / 2) + "Z",
            "M0 " + n(200 + i * 3) + "C200 " + n(b - 100) + " 400 " + n(600 - b) + " 600 " + n(160 + i * 3),
        ][j])
    return _TRUNC.sub(r"\1", "".join(out))


def etch_svg(j: int, cls: str = "") -> str:
    klass = f"etch etch-{j}" + (f" {cls}" if cls else "")
    return (f'<svg class="{klass}" viewBox="0 0 600 600" aria-hidden="true" focusable="false">'
            f'<path fill="none" d="{etch_path(j)}"/></svg>')
