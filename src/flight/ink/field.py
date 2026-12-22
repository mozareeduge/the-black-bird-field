"""Broken-ink field: the current on Home and Works, drawn as thin pen exits instead of birds.

Public API:
    field_paths(kind) -> [(path_d, fill, opacity), ...]   three depth groups, far to near
    field_svg(kind)   -> complete <svg> document
kinds: 'home', 'works' (1440x940), 'home-touch', 'works-touch' (390x844), 'guide' (720x420).

Pure standard library and deterministic (seeded). The composition is the one of plate() in the Flight field script:
a current rising from the lower left, through a valley, up to the right edge, with quiet water under the title and
around every label.
"""
from __future__ import annotations

import math
import random

__all__ = ["KINDS", "field_paths", "field_svg", "keep_outs"]

GREY = "#716E63"
BLACK = "#161714"
TONES = ((GREY, 0.62), (GREY, 0.95), (BLACK, 0.93))  # far, middle, near

SIZES = {"home": (1440, 940), "works": (1440, 940), "home-touch": (390, 844),
         "works-touch": (390, 844), "guide": (720, 420)}
KINDS = tuple(SIZES)

# Label boxes (x, y, w, h). Desktop Works positions are the percentages of public/css/20-field.css on the
# 1440x771 stage that starts at y=90.
_HOME_LABELS = ((697, 381, 169, 44), (1064, 180, 152, 44), (962, 560, 204, 44), (333, 659, 238, 44))
# Controls, from the Figma "Ink / ..." frames: (x, y, w, h).
_HOME_CONTROLS = ((58, 787, 238, 18), (50, 810, 178, 44), (1267, 810, 123, 44))  # caption, title list, pause
_WORKS_CONTROLS = ((324, 139, 85, 44), (1267, 810, 123, 44))  # Index, pause
# Narrow Home (390x844): the four featured labels at y 326, 388, 450, 512, as public/css/20-field.css places them.
_HOME_TOUCH_LABELS = ((27, 326, 155, 44), (185, 388, 155, 44), (151, 450, 203, 44), (34, 512, 234, 44))
_WORKS_LABELS = ((150, 417, 156, 44), (484, 284, 138, 44), (790, 183, 180, 44), (1120, 287, 156, 44),
                 (1045, 527, 164, 44), (724, 655, 182, 44), (389, 713, 148, 44), (101, 613, 134, 44))


def keep_outs(kind: str) -> list[tuple[float, float, float, float, float]]:
    """Quiet rectangles as (x0, y0, x1, y1, feather)."""
    def box(x, y, w, h, f, pad=6):
        return (x - pad, y - pad, x + w + pad, y + h + pad, f)

    if kind == "home":
        return [(-400, -400, 570, 560, 110), (-400, -400, 1900, 90, 34), (-400, 850, 1900, 1400, 40)] + \
               [box(*r, 46) for r in _HOME_LABELS] + \
               [box(*r, 30) for r in _HOME_CONTROLS]
    if kind == "works":
        return [(-400, -400, 330, 210, 100), (-400, -400, 1900, 90, 34), (-400, 850, 1900, 1400, 40)] + \
               [box(*r, 46) for r in _WORKS_LABELS] + \
               [box(*r, 30) for r in _WORKS_CONTROLS]
    if kind == "home-touch":
        # title and lede above, then the staggered list of the narrow layout; caption, controls and foot links below
        return [(-99, -99, 500, 312, 40), (-99, 682, 500, 999, 20)] + [box(*r, 22, 4) for r in _HOME_TOUCH_LABELS]
    if kind == "works-touch":
        return [(-99, -99, 258, 999, 16), (-99, -99, 500, 72, 30), (-99, 814, 500, 999, 30)]
    return []


# ------------------------------------------------------------------------------------------------------- helpers

def _smooth(a: float) -> float:
    a = 0.0 if a < 0 else 1.0 if a > 1 else a
    return a * a * (3 - 2 * a)


def _noise(x: float, y: float) -> float:
    """Cheap smooth noise in about -1..1."""
    return (math.sin(x * 0.0171 + y * 0.0093 + 1.3) + math.sin(x * -0.0079 + y * 0.0233 + 4.1)
            + 0.7 * math.sin(x * 0.0411 + y * 0.0317 + 2.2)) / 2.7


class _Quiet:
    def __init__(self, kind: str):
        self.rects = keep_outs(kind)
        self.warp = 0.35 if kind.endswith("touch") else 1.0

    def level(self, x: float, y: float) -> float:
        """0 inside a keep-out, rising to 1 in open water, with an uneven shore."""
        value = 1.0
        for x0, y0, x1, y1, feather in self.rects:
            dx = max(x0 - x, 0, x - x1)
            dy = max(y0 - y, 0, y - y1)
            if dx == 0 and dy == 0:
                return 0.0
            shore = feather * (1 + 0.55 * _noise(x * 2.3, y * 2.3) * self.warp)
            value *= _smooth(math.hypot(dx, dy) / shore)
        return value

    def clear(self, points) -> bool:
        for x0, y0, x1, y1, _ in self.rects:
            for x, y in points:
                if x0 < x < x1 and y0 < y < y1:
                    return False
        return True


# ------------------------------------------------------------------------------------------------------ currents

def _width(t: float) -> float:
    return 52 + 88 * math.sin(5 * t - 0.3) ** 2  # never pinched: a knot would read as an object


def _spine(t: float) -> tuple[float, float]:
    """The spine of plate(): x, y in the 1440x940 frame."""
    return (235 + t * 1310,
            633 - 385 * t + 133 * math.sin(t * 5.7 + 0.3) + 47 * math.sin(t * 11.5 + 0.2))


def _home_current(t: float, z: float) -> tuple[float, float]:
    """A lane of the current: z is the cross-stream position in band widths (about -2..2)."""
    x, y = _spine(t)
    y += z * _width(t) + 20 * math.sin(t * 17 + 2 * z)
    return x + z * 36, y


def _touch_home_current(t: float, z: float) -> tuple[float, float]:
    x = 70 + t * 330 + 9 * z
    y = 668 - 205 * t + 26 * math.sin(t * 5.7 + 0.6) + 9 * math.sin(t * 11.5) + z * (20 + 24 * math.sin(4 * t) ** 2)
    return x, y


def _touch_works_current(t: float, z: float) -> tuple[float, float]:
    y = 860 - t * 850
    x = 327 + 24 * math.sin(t * 7.3 + 0.4) + 9 * math.sin(t * 17) + z * (13 + 17 * math.sin(5 * t - 0.3) ** 2)
    return x, y + 8 * z


def _guide_current(t: float, z: float) -> tuple[float, float]:
    x, y = _home_current(t, z)
    return x * 0.5, (y - 90) * 0.5 + 14


def _angle(current, t: float, z: float) -> float:
    ax, ay = current(t - 0.004, z)
    bx, by = current(t + 0.004, z)
    return math.atan2(by - ay, bx - ax)


# ------------------------------------------------------------------------------------------------------- strokes

def _num(v: int) -> str:
    """Tenths to the shortest SVG number."""
    sign, v = ("-" if v < 0 else ""), abs(v)
    whole, tenth = divmod(v, 10)
    if not tenth:
        return sign + str(whole)
    return f"{sign}{whole or ''}.{tenth}"


def _join(values) -> str:
    out = ""
    for v in values:
        s = _num(v)
        out += s if not out or s[0] == "-" else " " + s
    return out


def _outline(x, y, angle, length, half, bend):
    """A tapered pen exit: blunt entry at (x, y), pointed tip at the far end. Returns the five control points."""
    ux, uy = math.cos(angle), math.sin(angle)
    nx, ny = -uy, ux

    def at(along, across):
        return (x + ux * along + nx * across, y + uy * along + ny * across)

    head_a = at(0, -half * 0.75)
    ctrl_a = at(length * 0.36, bend - half * 1.15)
    tip = at(length, bend * 0.45)
    ctrl_b = at(length * 0.34, bend + half * 0.85)
    head_b = at(length * 0.04, half * 0.7)
    return head_a, ctrl_a, tip, ctrl_b, head_b


def _path(points) -> str:
    p = [(round(px * 10), round(py * 10)) for px, py in points]
    a, c1, tip, c2, b = p
    return ("M" + _join(a)
            + "q" + _join((c1[0] - a[0], c1[1] - a[1], tip[0] - a[0], tip[1] - a[1]))
            + "q" + _join((c2[0] - tip[0], c2[1] - tip[1], b[0] - tip[0], b[1] - tip[1])) + "z")


class _Pen:
    def __init__(self, seed: int, quiet: _Quiet):
        self.random = random.Random(seed).random
        self.quiet = quiet
        self.layers: list[list[str]] = [[], [], []]

    def gauss(self) -> float:
        r = self.random
        return r() + r() + r() + r() - 2

    def mark(self, layer, x, y, angle, length, half, bend) -> bool:
        pts = _outline(x, y, angle, length, half, bend)
        if not self.quiet.clear(pts):
            return False
        self.layers[layer].append(_path(pts))
        return True

    def stroke(self, current, t, z, length, half, layer, noise=0.3, gap=0.16):
        """One stroke at (t, z) turning with the local current; now and then the pen lifts and leaves a gap."""
        r = self.random
        x, y = current(t, z)
        level = self.quiet.level(x, y)
        if level <= 0 or r() > level:
            return False
        if level < 0.75:  # near the shore the marks thin out, shorten and recede
            length *= 0.45 + 0.55 * level
            half *= 0.5 + 0.5 * level
            if layer and r() > level:
                layer -= 1
        angle = _angle(current, t, z) + 0.22 * _noise(x * 1.7, y * 1.7) + self.gauss() * noise
        bend = (r() - 0.5) * length * 0.16
        x -= math.cos(angle) * length / 2
        y -= math.sin(angle) * length / 2
        if length > 7 and r() < gap:
            cut = 0.46 + 0.22 * r()
            done = self.mark(layer, x, y, angle, length * cut, half, bend)
            start = length * (cut + 0.14 + 0.14 * r())
            self.mark(layer, x + math.cos(angle) * start, y + math.sin(angle) * start,
                      angle + (r() - 0.5) * 0.12, length * (0.2 + 0.2 * r()), half * 0.6, bend * 0.4)
            return done
        return self.mark(layer, x, y, angle, length, half, bend)

    def scar(self, current, t, z, length, half) -> bool:
        """A longer dry drag of the pen along the current: broken in two or three, with a hair line beside it."""
        r = self.random
        x0, y0 = current(t - 0.004, z)
        x1, y1 = current(t + 0.004, z)
        speed = math.hypot(x1 - x0, y1 - y0) / 0.008
        step = length / speed
        parts = ((0.0, 0.50, 1.0), (0.55, 0.80, 0.66), (0.86, 1.0, 0.38))
        marks = []
        for a, b, weight in parts:
            ta, tb = t + step * (a - 0.5), t + step * (b - 0.5)
            ax, ay = current(ta, z)
            bx, by = current(tb, z)
            mx, my = current((ta + tb) / 2, z)
            span = math.hypot(bx - ax, by - ay)
            angle = math.atan2(by - ay, bx - ax)
            bend = 2 * ((my - (ay + by) / 2) * math.cos(angle) - (mx - (ax + bx) / 2) * math.sin(angle))
            marks.append(_outline(ax, ay, angle, span, half * weight, bend))
        ax, ay = current(t - step * 0.28, z)
        angle = _angle(current, t - step * 0.1, z)
        side = half * 1.9 + 1.2
        hair = _outline(ax - math.sin(angle) * side, ay + math.cos(angle) * side, angle + 0.015,
                        length * 0.44, half * 0.24, 0)
        if not all(self.quiet.clear(m) and min(self.quiet.level(*p) for p in m) > 0.55 for m in marks):
            return False
        for m in marks:
            self.layers[2].append(_path(m))
        if self.quiet.clear(hair):
            self.layers[1].append(_path(hair))
        return True


def _size(r, scale: float, long_share: float = 1.0):
    """Length and half width, heavily skewed to small."""
    k = r() ** 3
    length = (2.2 + 21 * k * long_share + 3.5 * r()) * scale
    half = (0.38 + 1.05 * r() * (0.35 + k)) * (0.55 + 0.45 * scale)
    return length, half


def _field(pen: _Pen, current, *, t_range, haze, drifts, per_drift, scale, spread):
    """Haze over the whole current, then drifts: filaments that gather along one lane."""
    r = pen.random
    t0, t1 = t_range
    span = t1 - t0

    done = tries = 0
    while done < haze and tries < haze * 4:
        tries += 1
        t = t0 + r() * span
        z = pen.gauss() * 1.2
        length, half = _size(r, scale, 0.55)
        q = r()
        layer = 0 if q < 0.66 else 1 if q < 0.93 else 2
        if layer == 0:
            half *= 0.85
        done += pen.stroke(current, t, z, length, half, layer, noise=0.34)

    made = tries = 0
    while made < drifts and tries < drifts * 8:
        tries += 1
        # stratified along the current so that no stretch is starved and none repeats
        t = t0 + span * ((made * 0.618034 + 0.13 + 0.05 * r()) % 1.0)
        z = pen.gauss() * spread
        cx, cy = current(t, z)
        if pen.quiet.level(cx, cy) < 0.5:
            made += 1 if tries % 3 == 0 else 0
            continue
        made += 1
        weight = r()  # how dark this drift is
        reach = 0.028 + 0.075 * r() ** 1.5  # length along the current, in t
        thick = 0.11 + 0.2 * r()  # width across it, in band widths
        count = int(per_drift * (0.35 + 1.5 * weight ** 1.6))
        for _ in range(count):
            u = pen.gauss() * 0.75
            v = pen.gauss()
            tt = t + u * reach
            zz = z + v * thick + u * u * 0.05
            core = math.exp(-(u * u * 1.3 + v * v * 1.6))  # dense and dark in the middle, fraying outward
            length, half = _size(r, scale * (0.8 + 0.45 * core))
            q = r()
            dark = core * (0.25 + 1.0 * weight)
            layer = 2 if q < dark * 0.72 else 1 if q < dark * 0.72 + 0.44 else 0
            if layer == 2:
                half *= 1.18
            pen.stroke(current, tt, zz, length, half, layer, noise=0.2)


def _turns(t0: float, t1: float) -> list[float]:
    """Where the spine changes direction: valleys and crests, then changes of bend."""
    ts = [t0 + i * 0.004 for i in range(int((t1 - t0) / 0.004) + 1)]
    ys = [_spine(t)[1] for t in ts]
    d1 = [b - a for a, b in zip(ys, ys[1:])]
    d2 = [b - a for a, b in zip(d1, d1[1:])]
    out = [ts[i + 1] for i in range(len(d1) - 1) if d1[i] * d1[i + 1] < 0]
    out += [ts[i + 1] for i in range(len(d2) - 1) if d2[i] * d2[i + 1] < 0]
    return out


def _scars(pen: _Pen, current, anchors, *, count, length, half, jitter, spacing):
    r = pen.random
    placed: list[tuple[float, float]] = []
    tries = 0
    while len(placed) < count and tries < 1500:
        t = anchors[tries % len(anchors)] + (r() - 0.5) * jitter
        tries += 1
        z = pen.gauss() * 0.55
        x, y = current(t, z)
        if not (8 < x < pen.width - 8) or any(math.hypot(x - px, y - py) < spacing for px, py in placed):
            continue
        k = r()
        if pen.scar(current, t, z, length[0] + (length[1] - length[0]) * k * k, half * (0.7 + 0.6 * r())):
            placed.append((x, y))


def field_paths(kind: str) -> list[tuple[str, str, float]]:
    """Three depth groups (far, middle, near) as (path data, fill, opacity)."""
    if kind not in SIZES:
        raise ValueError(f"unknown field kind: {kind!r}")
    seed = {"home": 837, "works": 2411, "home-touch": 5023, "works-touch": 911, "guide": 370}[kind]
    pen = _Pen(seed, _Quiet(kind))
    pen.width = SIZES[kind][0]

    if kind in ("home", "works"):
        _field(pen, _home_current, t_range=(-0.26, 1.09), haze=1120, drifts=74, per_drift=26, scale=1.22, spread=0.82)
        _scars(pen, _home_current, _turns(-0.16, 1.0), count=13, length=(84, 180), half=2.45, jitter=0.17,
               spacing=108)
    elif kind == "home-touch":
        _field(pen, _touch_home_current, t_range=(-0.05, 1.08), haze=360, drifts=30, per_drift=23, scale=0.82,
               spread=0.7)
        _scars(pen, _touch_home_current, [0.62, 0.8, 0.93, 0.7], count=4, length=(24, 48), half=1.25,
               jitter=0.16, spacing=60)
    elif kind == "works-touch":
        _field(pen, _touch_works_current, t_range=(0.0, 1.0), haze=240, drifts=32, per_drift=17, scale=0.8,
               spread=0.6)
        _scars(pen, _touch_works_current, [0.17, 0.39, 0.6, 0.82], count=5, length=(24, 46), half=1.15,
               jitter=0.12, spacing=110)
    else:
        _field(pen, _guide_current, t_range=(-0.22, 1.06), haze=420, drifts=42, per_drift=21, scale=0.8, spread=0.72)
        _scars(pen, _guide_current, _turns(-0.12, 0.98), count=8, length=(26, 58), half=1.35, jitter=0.1,
               spacing=62)

    return [("".join(paths), fill, opacity) for paths, (fill, opacity) in zip(pen.layers, TONES)]


def field_svg(kind: str) -> str:
    """The whole drawing as a standalone SVG document (transparent ground)."""
    paths = field_paths(kind)
    w, h = SIZES[kind]
    body = "".join(f'<path fill="{fill}" fill-opacity="{opacity}" d="{d}"/>' for d, fill, opacity in paths)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
            f'{body}</svg>')
