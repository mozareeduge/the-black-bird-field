"""Broken-ink drawings, second set: works 05-08, Research, Practice, About, Contact.

DRAWINGS[slug](kind) with kind 'wide' (760x700) or 'touch' (346x180) returns
    {'viewBox': str, 'groups': [{'name', 'role': 'rest'|'near'|'accent', 'd', 'stroke_width', 'opacity'}]}
Strokes only (fill none); the caller applies colour. 'near' is the family that answers the pointer.
svg(slug, kind, color) returns a standalone SVG string. Seeded and deterministic.
"""
from __future__ import annotations

import math
import random

VIEW = {"wide": "0 0 760 700", "touch": "0 0 346 180"}
PI = math.pi


# ---------- path helpers ----------
def _f(tenths: int) -> str:
    sign = "-" if tenths < 0 else ""
    a, b = divmod(abs(tenths), 10)
    if not b:
        return f"{sign}{a}"
    return f"{sign}{a or ''}.{b}"


def _join(nums) -> str:
    out = ""
    for n in nums:
        s = _f(n)
        out += s if (not out or s.startswith("-")) else " " + s
    return out


def _poly(pts) -> str:
    """One polyline as M + relative l (1 decimal, no rounding drift)."""
    q = [(round(x * 10), round(y * 10)) for x, y in pts]
    if len(q) < 2:
        return ""
    deltas = []
    for (ax, ay), (bx, by) in zip(q, q[1:]):
        if ax != bx or ay != by:
            deltas += [bx - ax, by - ay]
    return "M" + _join(q[0]) + ("l" + _join(deltas) if deltas else "")


def _d(lines) -> str:
    return "".join(_poly(p) for p in lines)


def _broken(pts, rng, gaps: int, size=(2, 5)):
    """Cut a few short gaps into a polyline: the pen lifting."""
    n = len(pts)
    if n < 12 or gaps <= 0:
        return [pts]
    cut = set()
    for _ in range(gaps):
        a = rng.randrange(3, n - 6)
        cut.update(range(a, a + rng.randint(*size)))
    runs, run = [], []
    for i, p in enumerate(pts):
        if i in cut:
            if len(run) > 1:
                runs.append(run)
            run = []
        else:
            run.append(p)
    if len(run) > 1:
        runs.append(run)
    return runs


def _smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def _cubic(p, t):
    a, b, c, d = p
    s = 1 - t
    return tuple(s * s * s * a[i] + 3 * s * s * t * b[i] + 3 * s * t * t * c[i] + t * t * t * d[i] for i in (0, 1))


def _normal(p, t):
    x0, y0 = _cubic(p, max(0, t - .004))
    x1, y1 = _cubic(p, min(1, t + .004))
    dx, dy = x1 - x0, y1 - y0
    m = math.hypot(dx, dy) or 1
    return -dy / m, dx / m


def _offset(p, t, off):
    x, y = _cubic(p, t)
    nx, ny = _normal(p, t)
    return x + nx * off, y + ny * off


def _through(pts, per):
    """Catmull-Rom through the points, `per` samples each segment: a drawn line, not a ruled one."""
    ext = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for a, b, c, d in zip(ext, ext[1:], ext[2:], ext[3:]):
        for j in range(per):
            t = j / per
            out.append(tuple(.5 * (2 * b[i] + (c[i] - a[i]) * t + (2 * a[i] - 5 * b[i] + 4 * c[i] - d[i]) * t * t
                                   + (3 * b[i] - a[i] - 3 * c[i] + d[i]) * t ** 3) for i in (0, 1)))
    out.append(pts[-1])
    return out


def _g(name, role, lines, width, opacity):
    return {"name": name, "role": role, "d": _d(lines), "stroke_width": width, "opacity": opacity}


def _doc(kind, groups):
    if kind not in VIEW:
        raise ValueError(f"kind must be 'wide' or 'touch', got {kind!r}")
    return {"viewBox": VIEW[kind], "groups": [g for g in groups if g["d"]]}


# ---------- 05 Taroko Remixer: twisted ribbon, pinch, one strand leaves ----------
def taroko_remixer(kind):
    rng = random.Random(505)
    wide = kind == "wide"
    if wide:
        spine = ((24, 206), (262, 62), (322, 620), (744, 452))
        count, steps, pinch = 58, 88, .47
    else:
        spine = ((8, 62), (150, 6), (150, 178), (338, 108))
        count, steps, pinch = 19, 46, .47
    k = 1.0 if wide else .34

    def half(t):
        # signed width: positive before the pinch, negative after, so the ribbon turns over
        if t < pinch:
            u = t / pinch
            return k * (62 + 100 * math.sin(PI * u * .92)) * (1 - _smooth(.45, 1.0, u))
        u = (t - pinch) / (1 - pinch)
        return -k * 292 * math.sin(PI * min(u * .66, 1)) ** 1.1 * (1 - .12 * u)

    def strand(v, t, phase):
        c = v - .5
        off = half(t) * c + k * 30 * math.sin(PI * v) * math.sin(2 * PI * t) \
            + k * 3 * math.sin(2 * PI * t + phase) * c
        return _offset(spine, t, off)

    rest, near = [], []
    for i in range(count):
        v = i / (count - 1)
        v = min(1, max(0, v + rng.uniform(-.35, .35) / count))
        ph = v * 5.0
        a = rng.uniform(0, .07)
        b = 1 - rng.uniform(0, .09) * (1 if i % 3 else .2)
        pts = [strand(v, a + (b - a) * j / steps, ph) for j in range(steps + 1)]
        runs = _broken(pts, rng, 1 if i % 4 == 1 else 0)
        (near if i % 6 == 2 else rest).extend(runs)

    # the changed input: it enters outside the family, runs with it, then keeps its own course
    def changed(t):
        x, y = strand(.04, t, .2)
        lead = 1 - _smooth(0, .30, t)
        nx, ny = _normal(spine, t)
        x += nx * lead * 58 * k
        y += ny * lead * 58 * k
        return x, y

    fork = pinch + .05
    p0, p_ = changed(fork), changed(fork - .02)
    reach = 7.0 if wide else 5.0
    p1 = (p0[0] + (p0[0] - p_[0]) * reach, p0[1] + (p0[1] - p_[1]) * reach)
    course = (p0, p1, (588, 330), (708, 58)) if wide else (p0, p1, (270, 74), (330, 12))
    acc = [[changed(fork * j / 60) for j in range(61)] + [_cubic(course, j / 60) for j in range(1, 61)]]
    w = .75 if wide else .7
    return _doc(kind, [
        _g("ribbon", "rest", rest, w, .62 if wide else .7),
        _g("family", "near", near, w + .25, .92),
        _g("changed-strand", "accent", acc, 2.3 if wide else 1.6, 1.0),
    ])


# ---------- Research: the same family, one curve branching into three ----------
def research(kind):
    rng = random.Random(2009)
    wide = kind == "wide"
    if wide:
        stem = ((22, 392), (120, 372), (206, 320), (318, 352))
        arms = [((318, 352), (452, 388), (444, 64), (738, 96)),
                ((318, 352), (444, 388), (560, 250), (742, 372)),
                ((318, 352), (430, 390), (420, 676), (708, 628))]
        per, k = [17, 15, 21], 1.0
        widths = [118, 76, 150]
    else:
        stem = ((8, 92), (50, 88), (84, 76), (130, 88))
        arms = [((130, 88), (196, 104), (206, 6), (336, 22)),
                ((130, 88), (192, 104), (252, 70), (338, 94)),
                ((130, 88), (184, 104), (200, 180), (326, 164))]
        per, k = [6, 5, 6], 1.0
        widths = [32, 20, 38]
    rest, near = [], []
    for n, (arm, m, wid) in enumerate(zip(arms, per, widths)):
        for i in range(m):
            v = i / (m - 1) - .5 + rng.uniform(-.3, .3) / m
            end = 1 - rng.uniform(0, .11)
            start = rng.uniform(.0, .10)
            pts = []
            stem_w = wid * .2
            for j in range(31):  # stem: a loose thread of the same strands
                t = start + (1 - start) * j / 30
                off = v * stem_w * (1 - .85 * _smooth(.45, 1, t)) * (1 + .6 * math.sin(PI * t))
                pts.append(_offset(stem, t, off + (n - 1) * stem_w * .34 * (1 - t)))
            for j in range(1, 55):
                t = end * j / 54
                turn = math.cos(PI * _smooth(.38, .92, t) * (1.0 if n != 1 else .85))
                off = v * wid * math.sin(PI * min(.93, t * .9)) ** 1.25 * turn \
                    + wid * .05 * math.sin(2.6 * PI * t + v * 5) * t
                pts.append(_offset(arm, t, off))
            runs = _broken(pts, rng, 1 if i % 5 == 2 else 0)
            (near if i % 5 == 1 else rest).extend(runs)
    # the one curve that becomes three
    one = [[_cubic(stem, j / 34) for j in range(35)]]
    for arm, e in zip(arms, (.97, 1.0, .93)):
        one.append([_cubic(arm, e * j / 60) for j in range(61)])
    w = .75 if wide else .7
    return _doc(kind, [
        _g("ribbons", "rest", rest, w, .58 if wide else .66),
        _g("family", "near", near, w + .2, .88),
        _g("one-into-three", "accent", one, 1.9 if wide else 1.4, 1.0),
    ])


# ---------- 06 Hamlet Pop-Upper: two window edges, the second a beat late ----------
def _edge(rng, x0, y0, x1, y1, n, spread, lean=.0, steps=26, over=30):
    """A top-and-right window edge as n hairlines; thickness falls inward, ends run past the corner."""
    top, side = [], []
    for i in range(n):
        u = (i / max(1, n - 1)) ** 1.7
        d = u * spread + rng.uniform(-.8, .8)
        a = x0 + rng.uniform(0, (x1 - x0) * (.06 + .42 * u))
        b = x1 - d + rng.uniform(-3, over * (1 - u))
        sag = rng.uniform(-1.6, 2.6)
        top.append(_broken([(a + (b - a) * j / steps,
                             y0 + d + lean * ((a + (b - a) * j / steps) - x1) + sag * math.sin(PI * j / steps))
                            for j in range(steps + 1)], rng, int(i % 4 == 3), (1, 2)))
        a = y0 + d - rng.uniform(-2, over * (1 - u))
        b = y1 - rng.uniform(0, (y1 - y0) * (.08 + .5 * u))
        sag = rng.uniform(-2.6, 1.6)
        side.append(_broken([(x1 - d - lean * ((a + (b - a) * j / steps) - y0) + sag * math.sin(PI * j / steps),
                              a + (b - a) * j / steps) for j in range(steps + 1)], rng, int(i % 4 == 1), (1, 2)))
    return [run for group in top + side for run in group]


def hamlet_pop_upper(kind):
    rng = random.Random(1603)
    wide = kind == "wide"
    if wide:
        first = (92, 116, 540, 472)
        second = (214, 244, 696, 650)
        n1, n2, sp1, sp2, over, lean = 24, 34, 44, 74, 46, .028
        trail = [0, .34, .57, .72, .825, .90]
    else:
        first = (26, 20, 250, 132)
        second = (76, 56, 324, 172)
        n1, n2, sp1, sp2, over, lean = 7, 10, 11, 20, 14, .022
        trail = [.34, .68, .86]
    A = _edge(rng, *first, n1, sp1, lean, 14, over)
    B = _edge(rng, *second, n2, sp2, lean, 14, over)

    ghosts = []  # the second edge on its way: intervals close up as it settles
    for t in trail:
        x0, y0, x1, y1 = (first[i] + (second[i] - first[i]) * t for i in range(4))
        x0 += (second[0] - first[0]) * .15
        ghosts += _edge(rng, x0, y0, x1, y1, 1, 0, lean, 14, 4)

    # the faint edge it leaves behind, one step past where it settled
    dx, dy = (30, -0) if wide else (12, 0)
    x0, y0, x1, y1 = second
    left = [[(x1 + dx - lean * j * (y1 - y0) / 20, y0 + 18 * (1 if wide else .3) + j * (y1 - y0) / 20)
             for j in range(21)]]
    firm = [[(second[0] + 20 + j * (x1 + 8 - second[0] - 20) / 20, y0 + lean * (j * (x1 + 8 - second[0] - 20) / 20 + second[0] + 20 - x1)) for j in range(21)],
            [(x1 - lean * (j * (y1 - y0 - 10) / 20 - 8), y0 - 8 + j * (y1 - y0 - 10) / 20) for j in range(21)]]

    hatch = []  # drypoint shade gathered where the late window covers the first
    cx, cy = first[2], second[1]
    rows = 34 if wide else 8
    deep = 150 if wide else 40
    for i in range(rows):
        u = i / rows
        y = cy + sp2 * .55 + u * deep
        x = cx - 4 - rng.uniform(0, 5)
        ln = ((116 if wide else 30) * (1 - u) ** 1.4 + 5) * rng.uniform(.72, 1.12)
        hatch.append([(x, y), (x - ln * .8, y + ln * .42 + rng.uniform(-1.5, 1.5))])
    w = .8 if wide else .7
    return _doc(kind, [
        _g("first-window", "rest", A, w, .62),
        _g("arrival", "rest", ghosts, w, .42),
        _g("shade", "rest", hatch, w * .8, .5),
        _g("late-window", "near", B, w, .86),
        _g("left-behind", "rest", left, w, .30),
        _g("late-edge", "accent", firm, 1.9 if wide else 1.4, 1.0),
    ])


# ---------- 07 Power Outage: spine, an uneven line that chooses, a section without ink ----------
def power_outage(kind):
    rng = random.Random(1401)
    wide = kind == "wide"
    if wide:
        sx, top, bot = 508, 18, 684
        gap0, gap1, n, spread = 398, 486, 34, 19
    else:
        sx, top, bot = 226, 6, 175
        gap0, gap1, n, spread = 104, 128, 10, 7

    def lean(y):
        return (y - top) / (bot - top)

    def x_at(y, off):
        t = lean(y)
        return sx + off * (.45 + .95 * abs(math.sin(2.3 * t + .5))) + (14 if wide else 5) * math.sin(3.4 * t)

    def run(off, a, b, jit):
        steps = max(4, int((b - a) / (9 if wide else 6)))
        ph = rng.uniform(0, 6)
        return [(x_at(a + (b - a) * j / steps, off) + jit * math.sin(ph + j * .7),
                 a + (b - a) * j / steps) for j in range(steps + 1)]

    spine = []
    for i in range(n):
        off = (i / (n - 1) - .5) * 2 * spread + rng.uniform(-1.6, 1.6)
        j = .7 if wide else .3
        a = top + rng.uniform(0, (gap0 - top) * .34) * (abs(off) / spread)
        stop = gap0 - rng.random() ** 2 * (130 if wide else 30)
        spine.extend(_broken(run(off, a, stop, j), rng, 1 if i % 3 == 0 else 0))
        go = gap1 + rng.random() ** 2 * (100 if wide else 24)
        b = bot - rng.uniform(0, (bot - gap1) * .42) * (abs(off) / spread)
        spine.append(run(off, go, b, j))
        if i % 4 == 1:  # dry fragments trailing into the loss
            y = stop + (7 if wide else 3)
            spine.append(run(off, y, y + (10 if wide else 3), 0))

    # the neighbouring sliver that survives
    so = spread * 1.75
    so = spread * 2.2
    sliver = [run(so, gap0 - (70 if wide else 18), gap1 + (84 if wide else 22), .2),
              run(so + (4 if wide else 2), gap0 - (30 if wide else 8), gap1 + (30 if wide else 8), .2)]

    # short twigs, the family that answers
    twigs = []
    for i in range(46 if wide else 13):
        y = top + (bot - top) * (i + rng.random()) / (46 if wide else 13)
        if gap0 - 12 < y < gap1 + 6:
            continue
        side = -1 if (i % 5 in (0, 2)) else 1
        t = lean(y)
        ln = (26 + 215 * rng.random() ** 2.1 * (.35 + math.sin(PI * t))) * (1 if wide else .34)
        if side < 0:
            ln *= .55
        x = x_at(y, side * spread * .5)
        rise = -rng.uniform(.16, .52) * ln
        pts = [(x + side * ln * u, y + rise * u * u) for u in (j / 9 for j in range(10))]
        twigs.append(pts)
        if ln > (60 if wide else 22):
            ex, ey = pts[6]
            twigs.append([(ex + side * ln * .26 * u, ey - ln * .25 * u ** 1.4) for u in (0, .25, .5, .75, 1)])

    # the line that extends unevenly: advances, hesitates, chooses
    if wide:
        way = [(x_at(222, 0), 222), (452, 214), (404, 227), (384, 224), (330, 250), (306, 249), (262, 268)]
        fork = way[-1]
        taken = (fork, (170, 312), (232, 408), (70, 452))
        passed = (fork, (214, 274), (178, 232), (112, 214))
    else:
        way = [(x_at(56, 0), 56), (194, 53), (168, 61), (158, 60), (134, 72), (122, 71), (102, 80)]
        fork = way[-1]
        taken = (fork, (62, 100), (86, 128), (18, 144))
        passed = (fork, (78, 80), (64, 62), (38, 54))
    k = 1 if wide else .4
    walk = _through(way, 9)
    walk = [(x, y + rng.uniform(-.8, .8) * k) for x, y in walk]
    line = walk + [_cubic(taken, j / 40) for j in range(1, 41)]
    hes = []  # where it hesitated: short restarts beside the line
    for i, (dx, dy) in ((1, (44, -7)), (2, (36, 8)), (4, (52, 9))):
        x, y = way[i]
        hes.append(_through([(x + dx * k, y + dy * k), (x + dx * .3 * k, y + dy * .9 * k), (x - 14 * k, y + dy * k)], 6))
    stub = _broken([_cubic(passed, j / 30) for j in range(31)], random.Random(9), 2, (2, 3))

    w = .8 if wide else .7
    return _doc(kind, [
        _g("spine", "rest", spine, w, .7),
        _g("sliver", "rest", sliver, w, .95),
        _g("twigs", "near", twigs, w, .82),
        _g("not-taken", "rest", stub + hes, w, .68),
        _g("chosen-line", "accent", [line], 2.0 if wide else 1.4, 1.0),
    ])


# ---------- 08 DeadSearch: opened loop of planes, one volume set back, a vacancy ----------
def deadsearch(kind):
    rng = random.Random(23)
    wide = kind == "wide"
    if wide:
        cx, cy, R, H, sc = 418, 392, 270, 178, 1.0
    else:
        cx, cy, R, H, sc = 176, 108, 140, 74, .5
    squash = .50 if wide else .36

    def P(a, r, z):  # ground angle (degrees), radius, height
        t = math.radians(a)
        depth = math.sin(t)  # +1 = near
        s = 1 + .14 * depth
        return cx + r * math.cos(t) * s, cy + r * math.sin(t) * squash * s - z * s

    def lerp(a, b, u):
        return a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u

    planes, edges = [], []
    # ring angles: the loop is open on the left; the vacancy sits front right
    slots = [(214, .50), (242, .72), (272, 1.08), (308, .84), (340, 1.20), (16, 1.0), (92, .90), (124, .58)]
    if not wide:
        slots = [(200, .6), (250, .95), (305, .9), (352, 1.1), (100, .85), (142, .62)]
    quads = []
    radii = [1.0, .94, 1.04, .90, 1.0, 1.0, 1.0, .93]
    for idx, (a, hk) in enumerate(slots):
        da = 12.5 if wide else 16
        h = H * hk
        rr = R * radii[idx]
        q = [P(a - da, rr, 0), P(a + da, rr, 0), P(a + da, rr, h), P(a - da, rr, h)]
        quads.append(q)
        dense = max(.32, math.cos(math.radians(a - 5))) if wide else .5 + .5 * max(0, math.cos(math.radians(a)))
        m = int((30 if wide else 9) * dense) + 5
        for i in range(m):
            u = (i + rng.uniform(-.2, .2)) / (m - 1)
            u = min(1, max(0, u))
            lo, hi = lerp(q[0], q[1], u), lerp(q[3], q[2], u)
            s, e = rng.uniform(0, .07), 1 - rng.uniform(0, .10 if i % 4 else .55)
            planes.append([lerp(lo, hi, s), lerp(lo, hi, e)])
        edges.append([q[0], q[1], q[2], q[3], q[0]])
    links = []
    for p, q, (a, _), (b, _) in zip(quads, quads[1:], slots, slots[1:]):
        if a == (16 if wide else 352):  # the vacancy interrupts the chain here
            continue
        links.append([p[2], q[3]])
        links.append([p[1], q[0]])

    # vacancy: its footprint and height remain measurable
    va, vd, vh = (54, 12.5, H * .98) if wide else (48, 17, H)
    f = [P(va - vd, R - 18 * sc, 0), P(va + vd, R - 18 * sc, 0), P(va + vd, R + 18 * sc, 0), P(va - vd, R + 18 * sc, 0)]
    vac = []
    for i in range(4):
        a, b = f[i], f[(i + 1) % 4]
        for j in range(0, 9, 2):
            vac.append([lerp(a, b, j / 9), lerp(a, b, (j + 1) / 9)])
    base = P(va + vd, R + 18 * sc, 0)
    for corner in (f[2], f[3]):
        t = va + vd if corner == f[2] else va - vd
        topc = P(t, R + 18 * sc, vh)
        vac.append([corner, lerp(corner, topc, .16)])
        vac.append([lerp(corner, topc, .86), topc])
    top4 = [P(va - vd, R - 18 * sc, vh), P(va + vd, R - 18 * sc, vh), P(va + vd, R + 18 * sc, vh), P(va - vd, R + 18 * sc, vh)]
    for i in range(4):  # the missing volume's upper face, only dotted
        a, b = top4[i], top4[(i + 1) % 4]
        for j in range(0, 12, 2):
            vac.append([lerp(a, b, j / 12), lerp(a, b, (j + .5) / 12)])
    # a ruled measure beside the empty place
    mx = base[0] + 0
    a, b = P(va - vd, R + 56 * sc, 0), P(va + vd, R + 56 * sc, 0)
    vac.append([a, b])
    for j in range(7):
        x, y = lerp(a, b, j / 6)
        vac.append([(x, y), (x, y + (11 if j in (0, 6) else 5) * sc)])

    # the volume taken out: smaller, further back, lifted out of the ring
    if wide:
        ox, oy, bw, bh, ddx, ddy = 640, 72, 58, 86, 34, -22
    else:
        ox, oy, bw, bh, ddx, ddy = 306, 10, 22, 30, 12, -7
    front = [(ox, oy + bh), (ox + bw, oy + bh + bw * .16), (ox + bw, oy + bw * .16), (ox, oy)]
    back = [(x + ddx, y + ddy) for x, y in front]
    vol = [front + [front[0]], [front[3], back[3], back[2], front[2]], [back[2], back[1], front[1]]]
    for i in range(1, 9 if wide else 4):
        u = i / (9 if wide else 4)
        vol.append([lerp(front[1], back[1], u), lerp(front[2], back[2], u)])
    # path of recession
    mid = P(va, R, vh)
    for k in (0, 1):
        a = lerp(mid, (ox + bw * (.1 + .7 * k), oy + bh), .18)
        b = lerp(mid, (ox + bw * (.1 + .7 * k), oy + bh), .88)
        for j in range(0, 14, 2):
            vol.append([lerp(a, b, j / 14), lerp(a, b, (j + .55) / 14)])

    # two relations still point into the empty place
    i16 = next(i for i, s in enumerate(slots) if s[0] == (16 if wide else 352))
    before, after = quads[i16], quads[i16 + 1]
    t1, t2 = P(va - 3, R, vh * .56), P(va + 4, R, vh * .34)
    into = [[before[2], t1],
            [after[0] if not wide else lerp(after[0], after[3], .12), t2]]

    w = .8 if wide else .7
    return _doc(kind, [
        _g("planes", "near", planes, w, .66),
        _g("edges", "rest", edges, w, .9),
        _g("relations", "rest", links, w, .75),
        _g("vacancy", "rest", vac, w, .85),
        _g("receded-volume", "rest", vol, w * .85, .46),
        _g("still-pointing", "accent", into, 2.0 if wide else 1.4, 1.0),
    ])


# ---------- Practice: one line leaves a margin, changes its interval, returns ----------
def practice(kind):
    rng = random.Random(3)
    wide = kind == "wide"

    def passes(a0, gaps, reach, back):
        """Out-and-back passes from the margin. a = position along margin, b = distance from it."""
        pts, a = [(a0, 0.0)], a0
        for i, (g, r) in enumerate(zip(gaps, reach)):
            out = i % 2 == 0
            far = r
            nxt = a + g
            start_b = pts[-1][1]
            end_b = far if out else back + rng.uniform(-4, 4) * (1 if wide else .4)
            turn = g * .32
            sag = rng.uniform(-.45, .75) * g
            ph = rng.uniform(0, 6)
            steps = 30 if wide else 16
            for j in range(1, steps + 1):
                t = j / steps
                e = t * t * (3 - 2 * t) * .35 + t * .65
                tremble = (1.7 if wide else .5) * math.sin(ph + t * 11) * math.sin(PI * t)
                pts.append((a + sag * math.sin(PI * t) + tremble, start_b + (end_b - start_b) * e))
            d = 1 if out else -1
            for j in range(1, 9):
                th = PI * j / 8
                pts.append((a + g * (1 - math.cos(th)) / 2, end_b + d * turn * math.sin(th)))
            a = nxt
        return pts, a

    def excursion(a0, a1, gaps, reach, back):
        lead = [(a0 + (j / 10) * 6, 0.0) for j in range(11)]
        pts, a = passes(a0 + 6, gaps, reach, back)
        last_a, last_b = pts[-1]
        ctl = ((last_a, last_b), (last_a, last_b * .3), ((last_a + a1) / 2, 0), (a1, 0))
        tail = [_cubic(ctl, j / 24) for j in range(1, 25)]
        return lead + pts[1:] + tail

    if wide:
        mx, top = 690, 14
        specs = [
            (14, 228, [8] * 4 + [8.5, 9, 9.5, 10, 11, 12], [392, 30, 430, 0, 366, 0, 402, 0, 300, 0], 54),
            (228, 452, [31, 29, 27, 24, 21, 18], [548, 0, 604, 0, 470, 0], 96),
            (452, 690, [5, 5, 5.5, 6, 6.5, 7, 8, 9.5, 11.5, 14, 17, 21],
             [236, 0, 262, 0, 298, 0, 330, 0, 352, 0, 322, 0], 30),
        ]

        def place(a, b, tilt):
            return mx - b, a + tilt * b
        tilts = (.075, -.03, .11)
        w = 1.1
    else:
        mx = 324
        specs = [
            (8, 56, [6, 6, 6.5, 7], [176, 8, 196, 0], 26),
            (56, 124, [14, 13, 11, 10, 9], [250, 92, 222, 74, 180], 52),
            (124, 172, [3.6, 4, 4.6, 5.6, 7, 8.5], [96, 0, 124, 0, 140, 0], 12),
        ]

        def place(a, b, tilt):
            return mx - b, a + tilt * b
        tilts = (.028, -.022, .04)
        w = .9
    groups = []
    for n, (a0, a1, gaps, reach, back) in enumerate(specs, 1):
        pts = [place(a, b, tilts[n - 1]) for a, b in excursion(a0, a1, gaps, reach, back)]
        groups.append(_g(f"position-{n}", "near", [pts], w, .95))
    if wide:
        rule = [[(mx + 22, 14 + j * 67.6) for j in range(11)]]
    else:
        rule = [[(mx + 12, 8 + j * 16.4) for j in range(11)]]
    groups.insert(0, _g("margin", "rest", rule, .7, .34))
    return _doc(kind, groups)


# ---------- About: two impressions of one line, almost in register ----------
def about(kind):
    rng = random.Random(1997)
    wide = kind == "wide"
    if wide:
        way = [(676, 30), (606, 88), (578, 150), (512, 196), (500, 282), (548, 352), (550, 420),
               (486, 468), (470, 540), (492, 594), (440, 668)]
        k, per, n1, n2, shift = 1.0, 14, 24, 9, (25, 8)
    else:
        way = [(14, 146), (62, 122), (104, 126), (150, 94), (204, 92), (246, 64), (286, 58), (332, 24)]
        k, per, n1, n2, shift = .55, 10, 9, 4, (5, 12)
    line = _through(way, per)
    m = len(line)

    def normal(i):
        ax, ay = line[max(0, i - 3)]
        bx, by = line[min(m - 1, i + 3)]
        d = math.hypot(bx - ax, by - ay) or 1
        return -(by - ay) / d, (bx - ax) / d

    def impression(n, press, dx, dy, drift, gaps):
        out = []
        for i in range(n):
            v = i / (n - 1) - .5 + rng.uniform(-.4, .4) / n
            edge = abs(v) * 2
            s = int(m * rng.uniform(0, .015 + .10 * edge ** 2))
            e = m - int(m * rng.uniform(0, .015 + .13 * edge ** 2))
            ph, ph2 = rng.uniform(0, 6), rng.uniform(0, 6)
            pts = []
            for j in range(s, e):
                t = j / (m - 1)
                x, y = line[j]
                nx, ny = normal(j)
                off = (v * press(t) + .7 * math.sin(ph + j * .23) + .4 * math.sin(ph2 + j * .71)) * k
                off += drift * k * math.sin(2 * PI * t + .6)
                pts.append((x + nx * off + dx, y + ny * off + dy))
            out.extend(_broken(pts, rng, int(rng.random() < gaps * (.25 + edge)) * (1 + int(3 * edge * rng.random())), (3, 9)))
        return out

    heavy = impression(n1, lambda t: 4 + 19 * abs(math.sin(PI * (2.3 * t + .1))) ** 2, 0, 0, 0, 1.6)
    light = impression(n2, lambda t: 2 + 9 * abs(math.cos(PI * (2.1 * t + .15))) ** 2, *shift, 7, 1.3)
    w = .75 if wide else .7
    return _doc(kind, [
        _g("first-impression", "rest", heavy, w, .76),
        _g("second-impression", "near", light, w, .95),
    ])


# ---------- Contact: one rule that ends early ----------
def contact(kind):
    wide = kind == "wide"
    if wide:
        x0, x1, x2, y = 760, 262, 196, 446
    else:
        x0, x1, x2, y = 346, 96, 66, 112

    def yy(x):
        return y - (x0 - x) * .006

    body = [[(x0 - (x0 - x1) * j / 24, yy(x0 - (x0 - x1) * j / 24)) for j in range(25)]]
    tip = [[(x1 - (x1 - x2) * j / 6, yy(x1 - (x1 - x2) * j / 6)) for j in range(7)]]
    w = 1.0 if wide else .9
    return _doc(kind, [_g("rule", "rest", body, w, .9), _g("rule-end", "near", tip, w, .9)])


DRAWINGS = {
    "taroko-remixer": taroko_remixer,
    "hamlet-pop-upper": hamlet_pop_upper,
    "power-outage": power_outage,
    "deadsearch": deadsearch,
    "research": research,
    "practice": practice,
    "about": about,
    "contact": contact,
}


def svg(slug: str, kind: str, color: str) -> str:
    d = DRAWINGS[slug](kind)
    w, h = d["viewBox"].split()[2:]
    body = "".join(
        f'<path class="ink-{g["role"]}" data-name="{g["name"]}" d="{g["d"]}" '
        f'stroke-width="{g["stroke_width"]}" opacity="{g["opacity"]}"/>' for g in d["groups"])
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{d["viewBox"]}" width="{w}" height="{h}" '
            f'fill="none" stroke="{color}" stroke-linecap="round" stroke-linejoin="round">{body}</svg>')
