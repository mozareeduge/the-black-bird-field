"""Broken ink, work drawings 01-04: the-black-bird, winter-road, unhappy-scenario, grave-machine.

API
    DRAWINGS[slug](kind)      -> {'viewBox': str, 'groups': [{'name','role','d','stroke_width','opacity'}]}
                                 kind: 'wide' (760x700) or 'touch' (346x180). role: 'rest' | 'near' | 'accent'.
                                 grave-machine also takes 'wide-rtl' and 'touch-rtl' (composed, not mirrored).
    svg(slug, kind, color)    -> complete <svg> string (strokes only, fill none)

Deterministic (seeded), standard library only. Each kind is composed separately.
"""
from __future__ import annotations

import math
import random

VIEW = {"wide": "0 0 760 700", "touch": "0 0 346 180",
        "wide-rtl": "0 0 760 700", "touch-rtl": "0 0 346 180"}
TAU = math.tau


def _f(v: float) -> str:
    s = f"{v:.1f}"
    s = s[:-2] if s.endswith(".0") else s
    return "0" if s == "-0" else s


def _poly(pts) -> str:
    """Points -> one smooth open subpath (Catmull-Rom as cubic Béziers)."""
    n = len(pts)
    out = [f"M{_f(pts[0][0])} {_f(pts[0][1])}"]
    if n == 2:
        return out[0] + f"L{_f(pts[1][0])} {_f(pts[1][1])}"
    for i in range(n - 1):
        p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, n - 1)]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        out.append("C" + " ".join(f"{_f(a)} {_f(b)}" for a, b in (c1, c2, p2)))
    return "".join(out)


def _line(x0, y0, x1, y1) -> str:
    return f"M{_f(x0)} {_f(y0)}L{_f(x1)} {_f(y1)}"


def _cubic(a, b, c, d) -> str:
    return f"M{_f(a[0])} {_f(a[1])}C{_f(b[0])} {_f(b[1])} {_f(c[0])} {_f(c[1])} {_f(d[0])} {_f(d[1])}"


def _g(name, role, parts, width, opacity):
    return {"name": name, "role": role, "d": "".join(parts), "stroke_width": width, "opacity": opacity}


# ---------------------------------------------------------------- 01 The Black Bird

def _knot(rng, cx, cy, rx, ry, tilt, turns, step):
    """A knot of wound thread: open windings, every size from the core outwards, axis drifting with depth."""
    parts = []
    ph = rng.uniform(0, TAU)
    lx, ly = rng.uniform(-0.22, 0.22) * rx, rng.uniform(-0.22, 0.22) * ry    # the core sits off centre
    for i in range(turns):
        size = 0.18 + 0.9 * rng.random() ** 0.7
        a0 = rng.uniform(0, TAU)
        span = rng.uniform(2.2, 5.0)
        swing = math.sin(i * 0.21 + ph)
        rot = tilt + (1.25 if swing > 0.35 else 0.0) + 0.45 * swing + rng.uniform(-0.18, 0.18)
        sx = rx * size * rng.uniform(0.9, 1.16)
        sy = ry * size * rng.uniform(0.32, 0.7)
        ox = lx * (1 - size) + rng.gauss(0, rx * 0.06)
        oy = ly * (1 - size) + rng.gauss(0, ry * 0.06)
        n = max(1, math.ceil(span / step))               # true elliptical arcs, so no winding has a corner
        dt = span / n
        h = 4 / 3 * math.tan(dt / 4)
        ca, sa = math.cos(rot), math.sin(rot)
        at = lambda x, y: f"{_f(cx + ox + x * ca - y * sa)} {_f(cy + oy + x * sa + y * ca)}"
        d = ["M" + at(sx * math.cos(a0), sy * math.sin(a0))]
        for k in range(n):
            t0, t1 = a0 + k * dt, a0 + (k + 1) * dt
            c0, s0, c1, s1 = math.cos(t0), math.sin(t0), math.cos(t1), math.sin(t1)
            d.append("C" + " ".join((at(sx * (c0 - h * s0), sy * (s0 + h * c0)),
                                     at(sx * (c1 + h * s1), sy * (s1 - h * c1)), at(sx * c1, sy * s1))))
        parts.append("".join(d))
    return parts


def _bundle(rng, a, b, ra, rb, n, sag, twist):
    """Threads drawn out of one knot and wound into another; they cross once, slackly, on the way."""
    parts = []
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux
    for i in range(n):
        u = (i + 0.5) / n - 0.5
        ja = u * ra * 1.3 + rng.uniform(-ra, ra) * 0.16
        jb = -u * rb * 1.2 + rng.uniform(-rb, rb) * 0.16
        ta = rng.uniform(-0.55, 0.65) * ra
        tb = rng.uniform(-0.55, 0.65) * rb
        p0 = (a[0] + nx * ja + ux * ta, a[1] + ny * ja + uy * ta)
        p3 = (b[0] + nx * jb - ux * tb, b[1] + ny * jb - uy * tb)
        k1 = sag * (1 + rng.uniform(-0.14, 0.14)) + u * twist
        k2 = sag * (0.45 + rng.uniform(-0.12, 0.12)) - u * twist * 0.7
        p1 = (a[0] + dx * 0.3 + nx * k1, a[1] + dy * 0.3 + ny * k1)
        p2 = (a[0] + dx * 0.72 + nx * k2, a[1] + dy * 0.72 + ny * k2)
        parts.append(_cubic(p0, p1, p2, p3))
    return parts


def the_black_bird(kind: str) -> dict:
    rng = random.Random(1117)
    wide = kind == "wide"
    if wide:
        # centre, rx, ry, tilt, windings
        K = {"a": ((566, 184), 126, 94, -0.62, 88), "b": ((628, 494), 82, 112, 1.15, 66),
             "c": ((356, 416), 80, 56, 0.3, 46), "d": ((262, 162), 36, 25, -1.0, 17),
             "e": ((430, 622), 52, 27, -0.15, 20), "f": ((120, 530), 19, 11, 0.7, 8)}
        step = 1.6
    else:
        K = {"a": ((262, 62), 46, 37, -0.55, 27), "b": ((297, 137), 24, 33, 1.15, 16),
             "c": ((160, 111), 33, 22, 0.3, 16), "d": ((86, 46), 17, 12, -1.0, 8),
             "f": ((26, 140), 10, 6, 0.7, 4)}
        step = 1.75
    knots = []
    for key, (c, rx, ry, tilt, turns) in K.items():
        knots += _knot(rng, c[0], c[1], rx, ry, tilt, turns, step)

    def edge(p, q, n, sag, twist):
        P, Q = K[p], K[q]
        return _bundle(rng, P[0], Q[0], (P[1] + P[2]) * 0.3, (Q[1] + Q[2]) * 0.3, n, sag, twist)

    if wide:
        rest = edge("a", "b", 12, -62, 36) + edge("c", "e", 7, 30, 16) + edge("e", "b", 7, 46, 14) + edge("f", "c", 5, 36, 10)
        dark = edge("c", "b", 18, 62, 30)
        near = edge("d", "a", 10, -46, 18) + edge("c", "a", 8, -52, 22)
        faint = edge("d", "c", 7, 58, 20) + edge("f", "e", 3, 66, 10)
        w, wk = 0.7, 0.62
    else:
        rest = edge("a", "b", 4, -17, 10) + edge("f", "c", 3, 11, 5)
        dark = edge("c", "b", 7, 18, 9)
        near = edge("d", "a", 3, -14, 7) + edge("c", "a", 3, -16, 8)
        faint = edge("d", "c", 3, 16, 7)
        w, wk = 0.7, 0.55
    return {"viewBox": VIEW[kind], "groups": [
        _g("knots", "rest", knots, wk, 0.74),
        _g("relations", "rest", rest, w, 0.62),
        _g("relation-faint", "rest", faint, w, 0.3),
        _g("relation-approach", "near", near, w, 0.62),
        _g("relation-dark", "accent", dark, 1.15 if wide else 1.0, 1.0),
    ]}


# ---------------------------------------------------------------- 02 Winter Road

def winter_road(kind: str) -> dict:
    rng = random.Random(212)
    wide = kind == "wide"
    if wide:
        vx, vy, x_left = 806.0, 322.0, 24.0
        top, bot, neck = -262.0, 298.0, 9.0
    else:
        vx, vy, x_left = 366.0, 84.0, 4.0
        top, bot, neck = -76.0, 88.0, 3.0

    def pt(x, u, lift=0.0):
        """A point in lane u (0..1): a taper lying on its side that narrows but never quite closes."""
        s = max(0.0, (vx - x) / (vx - x_left))
        h = (top + (bot - top) * u) * (s ** 1.22) + (u - 0.5) * 2 * neck
        return (x, vy + h + (30 if wide else 9) * math.sin(s * 2.7) * s + lift)

    def stroke(u, x0, x1, wind, ph):
        n = max(3, int(abs(x1 - x0) / (46 if wide else 32)) + 2)
        pts = []
        for k in range(n):
            x = x0 + (x1 - x0) * k / (n - 1)
            pts.append(pt(x, u, wind * math.sin(x * (0.021 if wide else 0.047) + ph)))
        return _poly(pts)

    def cluster(xa, xb, ua, ub, n, ragged, ph):
        slack = 46 if wide else 20
        out = []
        um, uh = (ua + ub) / 2, (ub - ua) / 2
        for i in range(n):
            v = max(-1.5, min(1.5, rng.gauss(0, 0.62)))       # loose: thick at the heart, frayed outside
            u = um + uh * v
            half = (xb - xa) / 2 * (1.05 - 0.4 * abs(v)) * rng.uniform(0.3, 1.0)
            c = (xa + xb) / 2 + rng.uniform(-ragged, ragged) + v * ragged * 0.8
            x0, x1 = max(x_left, c - half), min(xb - rng.uniform(0, slack), c + half)
            x0 = min(x0, x1 - (16 if wide else 8))
            out.append(stroke(u, x0, x1, (2.6 if wide else 1.0) * rng.uniform(0.6, 1.3), ph + rng.uniform(-0.4, 0.4)))
        return out

    groups = []
    if wide:
        # x from, x to, lane from, lane to, hairlines, raggedness, opacity : nine concentrations
        C = [(30, 214, 0.05, 0.19, 17, 30, 0.36),
             (52, 290, 0.70, 0.90, 24, 34, 0.42),
             (148, 366, 0.34, 0.46, 17, 28, 0.42),
             (262, 488, 0.91, 1.02, 18, 26, 0.45),
             (300, 532, 0.01, 0.17, 28, 30, 0.56),
             (470, 668, 0.66, 0.86, 36, 26, 0.66),
             (500, 612, 0.14, 0.34, 34, 18, 0.70),
             (572, 704, 0.76, 1.00, 26, 16, 0.55)]
        resolved = (330, 590, 0.485, 0.60)
        nres, ragres = 58, 16
        w = 0.65
    else:
        C = [(4, 98, 0.04, 0.19, 6, 10, 0.42),
             (18, 126, 0.72, 0.92, 8, 10, 0.46),
             (60, 160, 0.34, 0.46, 5, 9, 0.45),
             (114, 210, 0.90, 1.00, 5, 8, 0.48),
             (128, 238, 0.01, 0.17, 8, 9, 0.6),
             (212, 304, 0.66, 0.86, 8, 7, 0.68),
             (228, 280, 0.12, 0.34, 8, 6, 0.72),
             (262, 320, 0.76, 1.00, 7, 5, 0.62)]
        resolved = (146, 268, 0.48, 0.62)
        nres, ragres = 13, 5
        w = 0.7
    for i, (xa, xb, ua, ub, n, rag, op) in enumerate(C):
        groups.append(_g(f"concentration-{i + 1}", "rest", cluster(xa, xb, ua, ub, n, rag, i * 1.9), w, op))
    xa, xb, ua, ub = resolved
    groups.append(_g("band-resolved", "near", cluster(xa, xb, ua, ub, nres, ragres, 0.6), 0.9 if wide else 0.85, 0.96))
    guides = [stroke(0.0, 190 if wide else 84, 540 if wide else 246, 1.5, 0),
              stroke(1.0, 120 if wide else 56, 610 if wide else 278, 1.5, 2)]
    groups.append(_g("taper", "rest", guides, 0.5, 0.24))
    return {"viewBox": VIEW[kind], "groups": groups}


# ---------------------------------------------------------------- 03 Unhappy Scenario

def unhappy_scenario(kind: str) -> dict:
    rng = random.Random(303)
    wide = kind == "wide"
    if wide:
        rows, y0, dy = 41, 62.0, 14.4
        right, gap, travel = 748.0, 46.0, 24
        cut_at = lambda y: 540 - (y - 62) * 0.29
    else:
        rows, y0, dy = 15, 13.0, 11.0
        right, gap, travel = 342.0, 25.0, 9
        cut_at = lambda y: 246 - (y - 13) * 0.38

    rules, under, fine, lone, stub = [], [], [], [], []
    for i in range(rows):
        y = y0 + i * dy
        t = i / (rows - 1)
        # the fault is not a ruled edge: it wanders a little
        cx = cut_at(y) + (9 if wide else 3) * math.sin(i * 0.9) + rng.uniform(-1, 1) * (5 if wide else 2)
        g = gap * (0.82 + 0.36 * math.sin(t * math.pi))
        lx, rx = cx - g / 2, cx + g / 2
        if wide:
            start = 232 - 196 * math.sin(t * math.pi) ** 0.7 + rng.uniform(-38, 62)
            end = right - rng.choice([0, 0, 0, 3, 9, 26])
        else:
            start = 92 - 80 * math.sin(t * math.pi) ** 0.7 + rng.uniform(-10, 26)
            end = right - rng.choice([0, 0, 2, 9])
        drop = 3.2 if wide else 1.6                     # the right side has slipped
        if i == travel:
            goal = rx + (40 if wide else 17)            # where its missing segment would begin
            lone.append(_line(start - (40 if wide else 14), y, goal - (17 if wide else 8), y))
            stub.append(_line(goal, y + drop, end, y + drop))
            continue
        rules.append(_line(start, y, lx, y))
        under.append(_line(rx, y + drop, end, y + drop))
        # half rules thicken the engraving around the cut, away from the left edge
        heavy = math.sin(t * math.pi)
        if i < rows - 1 and abs(i - travel + 0.5) > 1:
            if wide:
                for k, off in enumerate((dy / 3, 2 * dy / 3)):
                    ncx = cx - (cut_at(y) - cut_at(y + off))
                    reach = (60 + 230 * heavy) * (1.0 - 0.35 * k) * rng.uniform(0.75, 1.15)
                    fine.append(_line(max(start + 14, ncx - g / 2 - reach), y + off, ncx - g / 2, y + off))
                    fine.append(_line(ncx + g / 2, y + drop + off,
                                      min(right, ncx + g / 2 + reach * 1.05), y + drop + off))
            elif 0.15 < t < 0.85:
                off = dy / 2
                ncx = cx - (cut_at(y) - cut_at(y + off))
                fine.append(_line(ncx - g / 2 - 66 * heavy, y + off, ncx - g / 2, y + off))
                fine.append(_line(ncx + g / 2, y + drop + off, min(right, ncx + g / 2 + 66 * heavy), y + drop + off))
    return {"viewBox": VIEW[kind], "groups": [
        _g("rules-before", "rest", rules, 0.8 if wide else 0.75, 0.78),
        _g("rules-after", "rest", under + stub, 0.8 if wide else 0.75, 0.78),
        _g("engraving", "rest", fine, 0.5, 0.42),
        _g("row-travelling", "near", lone, 1.7 if wide else 1.5, 1.0),
    ]}


# ---------------------------------------------------------------- 04 Grave-Machine

# one phrase: (height it leaves the gutter, hairlines, how far it goes, where its return gives out, fall)
# distances are measured from the gutter; no two neighbours reach alike, so no outer curve can form
_GRAVE = {
    "wide": [(92, 12, 272, 132, 44), (190, 6, 134, 62, 20), (248, 15, 344, 196, 66),
             (392, 7, 188, 70, 30), (466, 13, 298, 92, 56), (586, 5, 116, 48, 22)],
    "wide-rtl": [(70, 8, 208, 60, 28), (134, 15, 340, 150, 58), (262, 5, 128, 66, 18),
                 (316, 11, 262, 172, 40), (414, 7, 318, 224, 26), (482, 14, 176, 54, 62), (612, 5, 270, 104, 20)],
    "touch": [(10, 4, 124, 54, 14), (46, 2, 62, 28, 9), (70, 5, 164, 92, 20),
              (118, 3, 90, 36, 12), (146, 3, 138, 50, 16)],
    "touch-rtl": [(8, 3, 96, 30, 10), (34, 5, 150, 70, 18), (80, 2, 60, 30, 8),
                  (102, 4, 122, 82, 14), (138, 4, 146, 40, 20)],
}


def grave_machine(kind: str) -> dict:
    """At a gutter the line family divides. On one side it lands as a short ruled row; on the other it goes
    out in phrases of unequal length, each turning back and giving out well before it gets home.
    Left to right the row is on the left and lands high; right to left it is on the right and lands low."""
    rng = random.Random(404 if "rtl" not in kind else 440)
    wide, rtl = kind.startswith("wide"), kind.endswith("-rtl")
    side = -1 if rtl else 1                      # +1: phrases run rightwards
    formal, back, paper, ground = [], [], [], []
    if wide:
        gl, gr = (372.0, 402.0) if not rtl else (384.0, 414.0)
        plots, per, pw, gapx = (7, 6, 3.4, 12.0) if not rtl else (6, 7, 3.3, 14.0)
        base, head, y_top, pitch = (378.0, 300.0, 96.0, 2.9) if not rtl else (566.0, 496.0, 316.0, 2.7)
        inset, lead = 30, 2.9
    else:
        gl, gr = (154.0, 170.0) if not rtl else (182.0, 198.0)
        plots, per, pw, gapx = (6, 3, 3.6, 9.0) if not rtl else (5, 4, 3.3, 10.0)
        base, head, y_top, pitch = (104.0, 66.0, 12.0, 2.6) if not rtl else (140.0, 108.0, 58.0, 2.4)
        inset, lead = 12, 2.7
    row_edge = gl if side > 0 else gr            # the row leaves the gutter on this edge
    out_edge = gr if side > 0 else gl            # the phrases on the other
    total = plots * per
    for i in range(total):
        plot, j = divmod(i, per)                 # plot 0 is the nearest to the gutter
        away = inset + plot * (per * pw + gapx) + j * pw
        x = row_edge - side * away
        y = y_top + i * pitch
        # leaves the gutter flat, turns, comes down upright and stops on the common baseline
        r = min(away, head - y)
        k = 0.55
        formal.append(f"M{_f(row_edge)} {_f(y)}L{_f(x + side * r)} {_f(y)}"
                      f"C{_f(x + side * r * (1 - k))} {_f(y)} {_f(x)} {_f(y + r * (1 - k))} {_f(x)} {_f(y + r)}"
                      f"L{_f(x)} {_f(base)}")
    span = inset + (plots - 1) * (per * pw + gapx) + (per - 1) * pw
    far_edge = row_edge - side * (span + (8 if wide else 4))
    ground.append(_line(far_edge, base + (7 if wide else 4), row_edge, base + (7 if wide else 4)))

    for p, (top, n, reach, home, fall) in enumerate(_GRAVE[kind]):
        lift = (p % 3 - 1) * (3.0 if wide else 1.2)          # each phrase leans its own way
        for i in range(n):
            y = top + i * lead
            f = reach - i * (2.6 if wide else 1.5) * (1 if p % 2 else -0.6) + rng.uniform(-3, 3) * (1 if wide else 0.4)
            h = home + rng.uniform(0, 26 if wide else 10) + (i % 3) * (5 if wide else 2)
            turn = min(fall * 1.1, (f - h) * 0.4)
            X = lambda d: _f(out_edge + side * d)
            back.append(f"M{X(0)} {_f(y)}"
                        f"C{X(f * 0.45)} {_f(y - lift)} {X(f - turn)} {_f(y + lift)} {X(f - turn * 0.3)} {_f(y + fall * 0.14)}"
                        f"C{X(f + turn * 0.1)} {_f(y + fall * 0.3)} {X(f - turn * 0.2)} {_f(y + fall * 0.62)} "
                        f"{X(f - turn)} {_f(y + fall * 0.78)}"
                        f"C{X(h + (f - turn - h) * 0.7)} {_f(y + fall * 0.92)} {X(h + (f - turn - h) * 0.35)} {_f(y + fall + lift * 0.4)} "
                        f"{X(h)} {_f(y + fall)}")

    # the paper trail: a continuing sheet beneath the row, its folds opening as it falls
    y, step, grow, k = (base + 30, 9.0, 1.085, 0) if wide else (base + 13, 6.5, 1.13, 0)
    limit = 652 if wide else 174
    while y < limit:
        slip = k * (2.2 if wide else 3.0)
        paper.append(_line(far_edge + side * slip, y + k * (0.9 if wide else 0.6), row_edge, y))
        y += step
        step *= grow
        k += 1
    rule = (72, 660) if wide else (6, 174)
    gutter = [_line(gl, rule[0], gl, rule[1]), _line(gr, rule[0], gr, rule[1])]
    widths = (0.75, 0.7) if wide else (0.8, 0.7)
    return {"viewBox": VIEW[kind], "groups": [
        _g("row-formal", "rest", formal, widths[0], 0.86),
        _g("ground", "rest", ground, 1.1, 0.95),
        _g("paper-trail", "rest", paper, 0.6, 0.36),
        _g("gutter", "rest", gutter, 0.5, 0.3),
        _g("phrase-returning", "near", back, widths[1], 0.8),
    ]}


DRAWINGS = {"the-black-bird": the_black_bird, "winter-road": winter_road,
            "unhappy-scenario": unhappy_scenario, "grave-machine": grave_machine}


def svg(slug: str, kind: str, color: str) -> str:
    d = DRAWINGS[slug](kind)
    paths = "".join(
        f'<path class="ink-{g["role"]}" data-name="{g["name"]}" d="{g["d"]}" stroke-width="{g["stroke_width"]}" '
        f'opacity="{g["opacity"]}"/>' for g in d["groups"])
    w, h = d["viewBox"].split()[2:]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{d["viewBox"]}" width="{w}" height="{h}" fill="none" '
            f'stroke="{color}" stroke-linecap="round" stroke-linejoin="round">{paths}</svg>')
