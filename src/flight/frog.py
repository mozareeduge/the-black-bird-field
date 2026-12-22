"""The red glass-frog drawing (port of plate(1) in the Flight prototype), as a static decorative SVG.

    frog_defs()        -> '<defs><g id="glass-frog">...</g></defs>' (three dot layers, deterministic)
    frog_svg(cls='', *, define=True)
                       -> aria-hidden <svg> with viewBox "380 90 880 830". define=True also carries the <defs>;
                          define=False draws it with <use href="#glass-frog"> (the page must contain a define=True one).

The body dots around PATCH (beside the "Source 01" mark) are a separate path, class "frog-patch", whose opacity follows the
CSS variable --patch, so they can thin once when the mark is focused.

The prototype scatters ~25k diamond dots at a 3.8 px pitch. Here the pitch is STEP px and the dot size grows with it, so the
coverage stays the same while the markup stays small (every dot is a relative sub-path, about 25 bytes). The generator is a
copy of the prototype's linear congruential random numbers, so the drawing is the same on every build.
"""
from __future__ import annotations

import math
from functools import lru_cache

VIEWBOX = "380 90 880 830"
STEP = 7.4                      # dot pitch in plate pixels (prototype: 3.8)
_SCALE = STEP / 3.8 * 0.82      # dot size grows with the pitch, a little less than the area would suggest (airier)
PATCH = (925, 452, 74)          # x, y, radius in plate pixels
_COLORS = ("#DB371F", "#732718", "#FFF1C9")   # body, ribs/eyes shadow, highlights


class _Plate:
    def __init__(self) -> None:
        self.seed = 837
        self.layers: list[list[tuple[int, int, float]]] = [[], [], []]

    def rnd(self) -> float:
        self.seed = (self.seed * 1664525 + 1013904223) & 0xFFFFFFFF
        return self.seed / 4294967296

    def dot(self, x: float, y: float, r: float, layer: int) -> None:
        r = max(1.0, round(r * _SCALE * 2) / 2)   # quantised to 0.5 px so the shapes repeat (smaller markup)
        self.layers[layer - 1].append((round(x), round(y), r))

    def limb(self, x, y, u, v, r, s, shade) -> None:
        n = math.hypot(u - x, v - y)
        a, b = (u - x) / n, (v - y) / n
        j = 0.0
        while j <= n:
            m = j / n
            w = r + (s - r) * m + math.sin(m * 3.14) * r * 0.34
            k = -w
            while k < w:
                l = k / w
                if self.rnd() >= 0.1:
                    px = x + j * a - k * b + self.rnd()
                    py = y + j * b + k * a + self.rnd()
                    self.dot(px, py, 0.8 + (l + 1) * 1.12 + self.rnd() * 0.6, shade)
                k += STEP
            j += STEP

    def oval(self, x, y, w, b, a, shade) -> None:
        j = -w
        while j < w:
            k = -b
            while k < b:
                d = (j / w) ** 2 + (k / b) ** 2
                if d <= 1 and self.rnd() >= 0.06:
                    px = x + j * math.cos(a) - k * math.sin(a) + self.rnd()
                    py = y + j * math.sin(a) + k * math.cos(a) + self.rnd()
                    self.dot(px, py, 1.1 + 1.6 * d + 0.8 * k / b + self.rnd() * 0.6, shade)
                k += STEP
            j += STEP

    def toes(self, x, y, ends) -> None:
        for u, v in ends:
            i, j = (x + u) / 2 + 7, (y + v) / 2 + 9
            self.limb(x, y, i, j, 6, 3, 1)
            self.limb(i, j, u, v, 3, 4, 1)
            self.oval(u, v, 10, 8, 0, 1)


def _num(v: float) -> str:
    s = f"{v:.1f}".rstrip("0").rstrip(".")
    if s.startswith("0."):
        s = s[1:]
    elif s.startswith("-0."):
        s = "-" + s[2:]
    return "0" if s in ("", "-0") else s


def _join(*vals: str) -> str:
    out = vals[0]
    for v in vals[1:]:
        out += v if v.startswith("-") else " " + v
    return out


def _shape(r: float) -> str:
    return "l" + _join(_num(r), _num(r * 0.36), "-.3", _num(r), _num(-r), "-.3") + "z"


def _layer_path(dots: list[tuple[int, int, float]]) -> str:
    out: list[str] = []
    shapes: dict[float, str] = {}
    px = py = 0
    for i, (x, y, r) in enumerate(dots):
        sh = shapes.get(r) or shapes.setdefault(r, _shape(r))
        out.append(f"M{x} {y}" + sh if i == 0 else "m" + _join(str(x - px), str(y - py)) + sh)
        px, py = x, y
    return "".join(out)


@lru_cache(maxsize=1)
def _paths() -> tuple[str, str, str, str]:
    p = _Plate()
    p.limb(745, 534, 537, 456, 63, 38, 1); p.limb(537, 456, 649, 710, 38, 14, 1); p.limb(649, 710, 530, 796, 12, 8, 1)
    p.toes(530, 796, [[416, 769], [404, 814], [449, 864], [534, 880]])
    p.limb(761, 540, 949, 680, 68, 35, 1); p.limb(949, 680, 680, 700, 34, 13, 1); p.limb(680, 700, 607, 800, 12, 8, 1)
    p.toes(607, 800, [[555, 885], [626, 894], [701, 865], [750, 810]])
    p.limb(820, 354, 636, 311, 32, 17, 1); p.limb(636, 311, 653, 194, 20, 7, 1)
    p.toes(653, 194, [[562, 187], [592, 128], [657, 108], [724, 141]])
    p.limb(934, 407, 1045, 561, 28, 16, 1); p.limb(1045, 561, 1135, 535, 17, 8, 1)
    p.toes(1135, 535, [[1154, 463], [1213, 487], [1233, 539], [1202, 598]])
    p.oval(824, 450, 200, 119, -0.81, 1); p.oval(952, 310, 145, 111, -0.6, 1)
    p.oval(883, 235, 54, 49, -0.4, 1); p.oval(1049, 360, 54, 49, -0.4, 1)
    p.oval(885, 234, 37, 35, 0, 2); p.oval(1052, 360, 37, 34, 0, 2)
    p.oval(890, 230, 21, 15, -0.4, 3); p.oval(1058, 356, 21, 14, -0.4, 3)
    for i in range(10):
        x, y = 738 + 14 * i, 550 - 16 * i
        p.limb(x, y, x + 12, y - 11, 6, 4, 2); p.limb(x, y, x - 48, y - 41, 3, 1, 2); p.limb(x, y, x + 51, y + 44, 4, 1, 2)
    px, py, pr = PATCH
    near = [(x - px) ** 2 + (y - py) ** 2 <= pr * pr for x, y, _ in p.layers[0]]
    patch = [d for d, inside in zip(p.layers[0], near) if inside]
    p.layers[0] = [d for d, inside in zip(p.layers[0], near) if not inside]
    a, b, c = (_layer_path(layer) for layer in p.layers)
    return a, b, c, _layer_path(patch)


def frog_defs() -> str:
    *layers, patch = _paths()
    paths = "".join(f'<path fill="{col}" d="{d}"/>' for d, col in zip(layers, _COLORS) if d)
    if patch:   # drawn right after the body layer it was cut from
        first = paths.index("/>") + 2
        paths = paths[:first] + f'<path class="frog-patch" fill="{_COLORS[0]}" d="{patch}"/>' + paths[first:]
    return f'<defs><g id="glass-frog">{paths}</g></defs>'


def frog_svg(cls: str = "", *, define: bool = True) -> str:
    klass = "frog" + (f" {cls}" if cls else "")
    inner = frog_defs() + '<use href="#glass-frog"/>' if define else '<use href="#glass-frog"/>'
    return f'<svg class="{klass}" viewBox="{VIEWBOX}" aria-hidden="true" focusable="false">{inner}</svg>'
