"""1枚ずつ違う背景を作る：数式モチーフ × 配色。
make(path, style, palette, seed, region) で 1080×1350 のPNGを書き出す。
region = (x0, y0, x1, y1)（0〜1）にモチーフを描き、それ以外は地の色。
"""
import math

import cairocffi as cairo
import numpy as np

import flowfield

W, H = 1080, 1350


def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


# 配色：地の色・線の色・差し色・文字のモード
PALETTES = {
    "cream":  ("#ECE7DC", "#151515", "#D2232A", "light"),
    "white":  ("#F4F4F2", "#151515", "#1F5CD9", "light"),
    "black":  ("#0B0B0B", "#EDEDED", "#1F5CD9", "dark"),
    "gold":   ("#0B0B0B", "#D9B65A", "#F2E3B0", "dark"),
    "navy":   ("#121B3A", "#E8E8E8", "#F28C28", "dark"),
    "yellow": ("#F4C20D", "#151515", "#FFFFFF", "light"),
    "orange": ("#EE5A1C", "#151515", "#FFFFFF", "light"),
    "cyan":   ("#6FD3F5", "#151515", "#1F5CD9", "light"),
    "pink":   ("#F2A7C3", "#151515", "#5A2BD8", "light"),
    "green":  ("#1E6B3A", "#EDEDED", "#C6F03A", "dark"),
    "blue":   ("#1D55C4", "#FFFFFF", "#9FD3FF", "dark"),
    "violet": ("#F4F4F2", "#7B2BE2", "#E2246B", "light"),
}


def _ctx(bg):
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    c = cairo.Context(s)
    c.set_source_rgb(*hexrgb(bg))
    c.paint()
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    return s, c


def _box(region):
    x0, y0, x1, y1 = region
    return x0 * W, y0 * H, x1 * W, y1 * H


def _clip(c, b):
    c.rectangle(b[0], b[1], b[2] - b[0], b[3] - b[1])
    c.clip()


def _u(rng, a, b):
    return rng.uniform(a, b) if b > a else (a + b) / 2


# ---- モチーフ ---------------------------------------------------------------

def rose(c, b, ink, acc, rng):
    cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    R = min(b[2] - b[0], b[3] - b[1]) * 0.46
    k = rng.choice([5 / 3, 7 / 4, 3 / 2, 5 / 4, 7 / 3])
    for j in range(9):
        rot = j * 2 * math.pi / 9
        for t in np.linspace(0, 12 * math.pi, 1400):
            r = R * math.cos(k * t)
            x, y = cx + r * math.cos(t + rot), cy + r * math.sin(t + rot)
            c.line_to(x, y)
        c.set_source_rgba(*(acc if j == 3 else ink), 0.95 if j == 3 else 0.7)
        c.set_line_width(2.4 if j == 3 else 1.5)
        c.stroke()


def lissajous(c, b, ink, acc, rng):
    cols, rows = 6, 4
    cw, ch = (b[2] - b[0]) / cols, (b[3] - b[1]) / rows
    for i in range(cols):
        for j in range(rows):
            a, bb = i + 1, j + 1
            d = rng.uniform(0, math.pi)
            cx, cy = b[0] + (i + .5) * cw, b[1] + (j + .5) * ch
            for t in np.linspace(0, 2 * math.pi, 300):
                c.line_to(cx + cw * .38 * math.sin(a * t + d), cy + ch * .38 * math.sin(bb * t))
            c.close_path()
            c.set_source_rgb(*(acc if (i * 3 + j) % 7 == 2 else ink))
            c.set_line_width(1.4)
            c.stroke()


def golden(c, b, ink, acc, rng):
    phi = (1 + 5 ** .5) / 2
    w0 = min(b[2] - b[0], (b[3] - b[1]) * phi)
    x, y, ww, hh = b[0] + ((b[2] - b[0]) - w0) / 2, b[1] + ((b[3] - b[1]) - w0 / phi) / 2, w0, w0 / phi
    fills = [acc, None, ink, None, acc, None, ink, None, None, None]
    sq = []
    for k in range(10):
        s = min(ww, hh); d = k % 4
        if d == 0: q = (x, y, s); x, ww = x + s, ww - s
        elif d == 1: q = (x, y, s); y, hh = y + s, hh - s
        elif d == 2: q = (x + ww - s, y, s); ww -= s
        else: q = (x, y + hh - s, s); hh -= s
        sq.append((q, d))
    for n, ((qx, qy, s), d) in enumerate(sq):
        if fills[n]:
            c.rectangle(qx, qy, s, s); c.set_source_rgb(*fills[n]); c.fill()
        c.rectangle(qx, qy, s, s); c.set_source_rgb(*ink); c.set_line_width(2); c.stroke()
    c.set_line_width(3)
    for (qx, qy, s), d in sq:
        cx, cy, a0 = {0: (qx + s, qy + s, math.pi), 1: (qx, qy + s, 1.5 * math.pi),
                      2: (qx, qy, 0), 3: (qx + s, qy, .5 * math.pi)}[d]
        c.arc(cx, cy, s, a0, a0 + math.pi / 2)
        c.set_source_rgb(*ink); c.stroke()


def burst(c, b, ink, acc, rng):
    cx, cy = _u(rng, b[0] + 100, b[2] - 100), _u(rng, b[1] + 60, b[3] - 60)
    for _ in range(900):
        a = rng.uniform(0, 2 * math.pi); r0 = rng.uniform(20, 120); r1 = r0 + rng.exponential(260)
        c.move_to(cx + math.cos(a) * r0, cy + math.sin(a) * r0)
        c.line_to(cx + math.cos(a) * r1, cy + math.sin(a) * r1)
        c.set_source_rgba(*ink, rng.uniform(.2, .8)); c.set_line_width(rng.uniform(.5, 2.5)); c.stroke()
    c.arc(cx, cy, 14, 0, 2 * math.pi); c.set_source_rgb(*acc); c.fill()


def truchet(c, b, ink, acc, rng):
    s = 72
    c.set_line_width(16)
    for gx in np.arange(b[0], b[2], s):
        for gy in np.arange(b[1], b[3], s):
            c.set_source_rgb(*ink)
            if rng.random() < .5:
                c.arc(gx, gy, s / 2, 0, math.pi / 2); c.stroke()
                c.arc(gx + s, gy + s, s / 2, math.pi, 1.5 * math.pi); c.stroke()
            else:
                c.arc(gx + s, gy, s / 2, math.pi / 2, math.pi); c.stroke()
                c.arc(gx, gy + s, s / 2, 1.5 * math.pi, 2 * math.pi); c.stroke()
    for _ in range(3):
        gx, gy = _u(rng, b[0], b[2] - 2 * s), _u(rng, b[1], b[3] - s)
        c.rectangle(gx, gy, s, s); c.set_source_rgb(*acc); c.fill()


def moire(c, b, ink, acc, rng):
    for k, col in ((0, ink), (1, acc)):
        ox = b[0] + (b[2] - b[0]) * (0.38 + 0.24 * k)
        oy = b[1] + (b[3] - b[1]) * rng.uniform(.3, .7)
        for r in range(6, 900, 7):
            c.arc(ox, oy, r, 0, 2 * math.pi)
        c.set_source_rgba(*col, .85); c.set_line_width(1.6); c.stroke()


def eye(c, b, ink, acc, rng):
    cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    R = min(b[2] - b[0], b[3] - b[1]) * .5
    for _ in range(2200):
        a = rng.uniform(0, 2 * math.pi); r0 = R * rng.uniform(.18, .3); r1 = R * rng.uniform(.6, 1.0)
        c.move_to(cx + math.cos(a) * r0, cy + math.sin(a) * r0); c.line_to(cx + math.cos(a) * r1, cy + math.sin(a) * r1)
        c.set_source_rgba(*ink, .18); c.set_line_width(.8); c.stroke()
    c.arc(cx, cy, R * .17, 0, 2 * math.pi); c.set_source_rgb(0, 0, 0); c.fill()
    c.arc(cx + R * .06, cy - R * .07, R * .035, 0, 2 * math.pi); c.set_source_rgb(*acc); c.fill()


def voronoi(c, b, ink, acc, rng):
    from scipy.spatial import Voronoi
    pts = np.column_stack([rng.uniform(b[0] - 80, b[2] + 80, 70), rng.uniform(b[1] - 80, b[3] + 80, 70)])
    v = Voronoi(pts)
    for k, reg in enumerate(v.point_region):
        poly = v.regions[reg]
        if -1 in poly or not poly:
            continue
        P = v.vertices[poly]
        cen = P.mean(axis=0)
        P = cen + (P - cen) * 0.86
        c.move_to(*P[0])
        for p in P[1:]:
            c.line_to(*p)
        c.close_path()
        r = rng.random()
        c.set_source_rgb(*(acc if r < .18 else ink)) if r < .55 else c.set_source_rgba(*ink, .0)
        if r < .55:
            c.fill_preserve()
        c.set_source_rgb(*ink); c.set_line_width(1.2); c.stroke()


def polyhedron(c, b, ink, acc, rng):
    n = 170
    v = rng.normal(size=(n, 3)); v /= np.linalg.norm(v, axis=1)[:, None]
    a1, a2 = rng.uniform(0, 3, 2)
    R1 = np.array([[1, 0, 0], [0, math.cos(a1), -math.sin(a1)], [0, math.sin(a1), math.cos(a1)]])
    R2 = np.array([[math.cos(a2), 0, math.sin(a2)], [0, 1, 0], [-math.sin(a2), 0, math.cos(a2)]])
    v = v @ R1.T @ R2.T
    cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    R = min(b[2] - b[0], b[3] - b[1]) * .46
    P = np.column_stack([cx + v[:, 0] * R, cy + v[:, 1] * R])
    D = np.linalg.norm(v[:, None] - v[None], axis=2)
    for i in range(n):
        for j in range(i + 1, n):
            if D[i, j] < .36:
                c.move_to(*P[i]); c.line_to(*P[j])
                c.set_source_rgba(*ink, .35 + .5 * (v[i, 2] + 1) / 2); c.set_line_width(1.1); c.stroke()
    for i in range(n):
        c.arc(P[i, 0], P[i, 1], 2.5, 0, 2 * math.pi); c.set_source_rgb(*(acc if i % 11 == 0 else ink)); c.fill()


def ridges(c, b, ink, acc, rng):
    rows = 46
    xs = np.linspace(b[0] + 40, b[2] - 40, 220)
    mid = (b[0] + b[2]) / 2
    for r in range(rows):
        y0 = b[1] + 60 + r * (b[3] - b[1] - 80) / rows
        env = np.exp(-((xs - mid) / ((b[2] - b[0]) * .16)) ** 2)
        y = y0 - env * (rng.random(220) * 40 + 30 * np.abs(np.sin(xs / 37 + r)))
        c.move_to(xs[0], y[0])
        for x, yy in zip(xs[1:], y[1:]):
            c.line_to(x, yy)
        c.line_to(xs[-1], b[3] + 10); c.line_to(xs[0], b[3] + 10); c.close_path()
        c.set_source_rgb(*hexrgb(_BG[0])); c.fill_preserve()
        c.set_source_rgb(*(acc if r == rows // 2 else ink)); c.set_line_width(1.4); c.stroke()


def concentric(c, b, ink, acc, rng):
    cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    R = min(b[2] - b[0], b[3] - b[1]) * .5
    for k, r in enumerate(np.linspace(R, 6, 34)):
        t = k / 34
        c.arc(cx + t * 20, cy - t * 10, r, 0, 2 * math.pi)
        col = tuple(acc[i] * (1 - t) + ink[i] * t for i in range(3))
        c.set_source_rgb(*col); c.set_line_width(2.2); c.stroke()
    c.arc(cx + 20, cy - 10, 5, 0, 2 * math.pi); c.set_source_rgb(1, .1, .1); c.fill()


def tree(c, b, ink, acc, rng):
    def br(x, y, a, L, d):
        if d == 0 or L < 4:
            c.arc(x, y, 2.2, 0, 2 * math.pi); c.set_source_rgb(*acc); c.fill(); return
        x2, y2 = x + math.cos(a) * L, y + math.sin(a) * L
        c.move_to(x, y); c.line_to(x2, y2); c.set_source_rgb(*ink); c.set_line_width(max(.6, d * .5)); c.stroke()
        for s in (-1, 1):
            br(x2, y2, a + s * rng.uniform(.25, .6), L * rng.uniform(.62, .8), d - 1)
    cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    for k in range(5):
        br(cx, cy, k * 2 * math.pi / 5 + rng.uniform(-.2, .2), (b[3] - b[1]) * .17, 8)


def primes(c, b, ink, acc, rng):
    def isp(n):
        if n < 2: return False
        for p in range(2, int(n ** .5) + 1):
            if n % p == 0: return False
        return True
    s = 26
    cols = int((b[2] - b[0] - 40) / s)
    n = 1
    for gy in np.arange(b[1] + 30, b[3] - 20, s):
        for gx in range(cols):
            x = b[0] + 30 + gx * s
            if isp(n):
                c.arc(x, gy, 5.5, 0, 2 * math.pi); c.set_source_rgb(*(acc if n % 10 == 7 else ink)); c.fill()
            else:
                c.arc(x, gy, 1.2, 0, 2 * math.pi); c.set_source_rgba(*ink, .35); c.fill()
            n += 1


def bauhaus(c, b, ink, acc, rng):
    s = (b[2] - b[0]) / 5
    for gx in range(5):
        for gy in range(int((b[3] - b[1]) // s)):
            x, y = b[0] + gx * s, b[1] + gy * s
            col = [ink, acc, ink, None][rng.integers(0, 4)]
            if col is None:
                continue
            c.set_source_rgb(*col)
            t = rng.integers(0, 4)
            if t == 0: c.arc(x + s / 2, y + s / 2, s / 2, 0, 2 * math.pi)
            elif t == 1: c.move_to(x, y + s); c.arc(x, y + s, s, -math.pi / 2, 0); c.close_path()
            elif t == 2: c.rectangle(x, y, s, s / 2)
            else: c.move_to(x, y); c.line_to(x + s, y); c.line_to(x, y + s); c.close_path()
            c.fill()


def halftone(c, b, ink, acc, rng):
    cx, cy = _u(rng, b[0] + 200, b[2] - 200), _u(rng, b[1] + 100, b[3] - 100)
    s = 22
    for gx in np.arange(b[0], b[2], s):
        for gy in np.arange(b[1], b[3], s):
            d = math.hypot(gx - cx, gy - cy)
            r = max(0, s * .55 * (1 - d / 520))
            if r > .6:
                c.arc(gx, gy, r, 0, 2 * math.pi); c.set_source_rgb(*(acc if d < 120 else ink)); c.fill()


def cardioid(c, b, ink, acc, rng):
    cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    R = min(b[2] - b[0], b[3] - b[1]) * .47
    n, k = 300, rng.choice([2, 3, 4, 5, 7])
    for i in range(n):
        a1, a2 = 2 * math.pi * i / n, 2 * math.pi * (i * k % n) / n
        c.move_to(cx + R * math.cos(a1), cy + R * math.sin(a1)); c.line_to(cx + R * math.cos(a2), cy + R * math.sin(a2))
        c.set_source_rgba(*ink, .5); c.set_line_width(.8); c.stroke()
    c.arc(cx, cy, R, 0, 2 * math.pi); c.set_source_rgb(*acc); c.set_line_width(2); c.stroke()


def waves(c, b, ink, acc, rng):
    xs = np.linspace(b[0], b[2], 300)
    f1, f2 = rng.uniform(.01, .03, 2)
    for k, y0 in enumerate(np.arange(b[1] + 20, b[3] - 10, 14)):
        y = y0 + 18 * np.sin(xs * f1 + k * .3) * np.sin(xs * f2 - k * .2)
        c.move_to(xs[0], y[0])
        for x, yy in zip(xs[1:], y[1:]):
            c.line_to(x, yy)
        c.set_source_rgb(*(acc if k % 9 == 4 else ink)); c.set_line_width(1.6); c.stroke()


def spiro(c, b, ink, acc, rng):
    cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    R = min(b[2] - b[0], b[3] - b[1]) * .3
    r, d = R * rng.uniform(.25, .45), R * rng.uniform(.5, .9)
    for t in np.linspace(0, 60 * math.pi, 6000):
        c.line_to(cx + (R - r) * math.cos(t) + d * math.cos((R - r) / r * t), cy + (R - r) * math.sin(t) - d * math.sin((R - r) / r * t))
    c.set_source_rgba(*ink, .8); c.set_line_width(.9); c.stroke()
    c.arc(cx, cy, R * 1.6, 0, 2 * math.pi); c.set_source_rgb(*acc); c.set_line_width(1.5); c.stroke()


def barcode(c, b, ink, acc, rng):
    x = b[0] + 30
    seq = "KSBC2027ENTRY1231"
    while x < b[2] - 30:
        w = rng.choice([2, 3, 5, 8, 13])
        if rng.random() < .55:
            c.rectangle(x, b[1] + 30, w, b[3] - b[1] - 60); c.set_source_rgb(*(acc if rng.random() < .08 else ink)); c.fill()
        x += w + rng.choice([2, 3, 5])


def dragon(c, b, ink, acc, rng):
    seq = [1]
    for _ in range(12):
        seq = seq + [1] + [1 - s for s in reversed(seq)]
    x, y, a = 0.0, 0.0, 0
    pts = [(x, y)]
    for s in seq:
        a = (a + (1 if s else -1)) % 4
        x += (1, 0, -1, 0)[a]; y += (0, 1, 0, -1)[a]
        pts.append((x, y))
    P = np.array(pts, float)
    P -= P.min(axis=0)
    sc = min((b[2] - b[0] - 60) / P[:, 0].max(), (b[3] - b[1] - 60) / P[:, 1].max())
    P = P * sc + [b[0] + 30, b[1] + 30]
    n = len(P)
    for i in range(0, n - 1, 512):
        seg = P[i:i + 513]
        c.move_to(*seg[0])
        for p in seg[1:]:
            c.line_to(*p)
        t = i / n
        c.set_source_rgb(*tuple(ink[k] * (1 - t) + acc[k] * t for k in range(3))); c.set_line_width(1.6); c.stroke()


def sun(c, b, ink, acc, rng):
    cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    R = min(b[2] - b[0], b[3] - b[1]) * .22
    for i in range(72):
        a = i * 2 * math.pi / 72
        L = R * (1.5 + .6 * (i % 2))
        c.move_to(cx + math.cos(a) * R * 1.15, cy + math.sin(a) * R * 1.15)
        c.line_to(cx + math.cos(a) * L * 1.2, cy + math.sin(a) * L * 1.2)
        c.set_source_rgb(*ink); c.set_line_width(5); c.stroke()
    c.arc(cx, cy, R, 0, 2 * math.pi); c.set_source_rgb(*acc); c.fill_preserve()
    c.set_source_rgb(*ink); c.set_line_width(3); c.stroke()


def hilbert(c, b, ink, acc, rng):
    order = 6
    n = 2 ** order

    def d2xy(d):
        x = y = 0; s = 1; t = d
        while s < n:
            rx = 1 & (t // 2); ry = 1 & (t ^ rx)
            if ry == 0:
                if rx == 1: x, y = s - 1 - x, s - 1 - y
                x, y = y, x
            x += s * rx; y += s * ry; t //= 4; s *= 2
        return x, y
    side = min(b[2] - b[0], b[3] - b[1]) - 60
    st = side / (n - 1)
    ox, oy = (b[0] + b[2] - side) / 2, (b[1] + b[3] - side) / 2
    for d in range(n * n):
        x, y = d2xy(d)
        c.line_to(ox + x * st, oy + y * st)
    c.set_source_rgb(*ink); c.set_line_width(2); c.stroke()
    c.arc(ox + side / 2, oy + side / 2, side * .2, 0, 2 * math.pi); c.set_source_rgb(*acc); c.set_line_width(3); c.stroke()


def squares(c, b, ink, acc, rng):
    cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    S = min(b[2] - b[0], b[3] - b[1]) * .9
    rot = rng.uniform(.04, .09)
    for k in range(40):
        s = S * (.93 ** k)
        c.save(); c.translate(cx, cy); c.rotate(k * rot)
        c.rectangle(-s / 2, -s / 2, s, s); c.restore()
        c.set_source_rgb(*(acc if k % 8 == 5 else ink)); c.set_line_width(1.5); c.stroke()


def circles(c, b, ink, acc, rng):
    placed = []
    for _ in range(4000):
        x, y = rng.uniform(b[0], b[2]), rng.uniform(b[1], b[3])
        r = min([math.hypot(x - px, y - py) - pr for px, py, pr in placed] + [70]) - 3
        if r < 5:
            continue
        placed.append((x, y, r))
        if len(placed) > 260:
            break
    for x, y, r in placed:
        c.arc(x, y, r, 0, 2 * math.pi)
        if rng.random() < .12:
            c.set_source_rgb(*acc); c.fill()
        else:
            c.set_source_rgb(*ink); c.set_line_width(1.4); c.stroke()


def contour(c, b, ink, acc, rng):
    import contourpy
    nx, ny = 160, 90
    f = flowfield._noise(rng, 4, nx, ny) + .5 * flowfield._noise(rng, 9, nx, ny)
    gen = contourpy.contour_generator(z=f)
    for k, lv in enumerate(np.linspace(f.min(), f.max(), 26)[1:-1]):
        for line in gen.lines(lv):
            xs = b[0] + line[:, 0] / (nx - 1) * (b[2] - b[0]); ys = b[1] + line[:, 1] / (ny - 1) * (b[3] - b[1])
            c.move_to(xs[0], ys[0])
            for x, y in zip(xs[1:], ys[1:]):
                c.line_to(x, y)
            c.set_source_rgb(*(acc if k % 6 == 3 else ink)); c.set_line_width(1.8 if k % 6 == 3 else 1.1); c.stroke()


def city(c, b, ink, acc, rng):
    """ワイヤーフレームの街：奥行きのある床と、箱のビル"""
    vx, vy = (b[0] + b[2]) / 2 + rng.uniform(-150, 150), b[1] + (b[3] - b[1]) * .25
    c.set_line_width(.8)
    for k in range(-24, 25):
        c.move_to(vx, vy); c.line_to(vx + k * 70, b[3]); c.set_source_rgba(*ink, .35); c.stroke()
    for k in range(1, 16):
        y = vy + (b[3] - vy) * (k / 15) ** 2
        c.move_to(b[0], y); c.line_to(b[2], y); c.set_source_rgba(*ink, .35); c.stroke()
    boxes = sorted([(rng.uniform(b[0] + 20, b[2] - 120), rng.uniform(.35, 1.0)) for _ in range(16)], key=lambda t: t[1])
    for x, t in boxes:
        base = vy + (b[3] - vy) * t ** 2
        w = 40 + 90 * t; h = (b[3] - b[1]) * rng.uniform(.25, .7) * t
        c.rectangle(x, base - h, w, h); c.set_source_rgb(*hexrgb(_BG[0])); c.fill_preserve()
        c.set_source_rgb(*ink); c.set_line_width(1.2); c.stroke()
        for fy in np.arange(base - h + 8, base - 4, 10):
            c.move_to(x + 4, fy); c.line_to(x + w - 4, fy)
        c.set_source_rgba(*ink, .5); c.set_line_width(.6); c.stroke()
    x, t = boxes[-1]
    c.arc(x + 20, vy + (b[3] - vy) * t ** 2 - 30, 6, 0, 2 * math.pi); c.set_source_rgb(*acc); c.fill()


# 既存のモチーフ（flowfield.py）を、領域に合わせて使う
def _attractor(path, pal, seed, b):
    flowfield.dark_math(path, seed, hero="attractor")


STYLES = ["rose", "lissajous", "golden", "burst", "truchet", "moire", "eye", "voronoi", "polyhedron",
          "ridges", "concentric", "tree", "primes", "bauhaus", "halftone", "cardioid", "waves", "spiro",
          "barcode", "dragon", "sun", "hilbert", "squares", "circles", "contour", "city"]
SPECIAL = ["flowdark", "attractor", "dusk", "graph", "sky", "twilight", "flowlight"]  # 黒地の数式・空・流線（カウントダウンの表紙用）
FUNCS = {k: globals()[k] for k in STYLES}
# 形ごとに合う配色（順に使う）
PAL_FOR = {
    "rose": ["cream", "white", "pink", "navy", "green"], "lissajous": ["navy", "black", "white", "orange", "cyan"],
    "golden": ["cream", "white", "cyan", "black", "pink"], "burst": ["black", "white", "blue", "orange", "violet"],
    "truchet": ["orange", "cyan", "yellow", "black", "green"], "moire": ["violet", "white", "pink", "black", "yellow"],
    "eye": ["black", "navy", "gold", "blue", "green"], "voronoi": ["green", "white", "orange", "navy", "pink"],
    "polyhedron": ["white", "black", "cyan", "cream", "navy"], "ridges": ["black", "navy", "cream", "orange", "blue"],
    "concentric": ["pink", "black", "cyan", "yellow", "white"], "tree": ["cyan", "black", "cream", "green", "violet"],
    "primes": ["cream", "black", "white", "yellow", "navy"], "bauhaus": ["white", "cream", "yellow", "cyan", "pink"],
    "halftone": ["yellow", "cyan", "pink", "orange", "black"], "cardioid": ["gold", "navy", "white", "green", "cream"],
    "waves": ["blue", "white", "orange", "black", "pink"], "spiro": ["black", "cream", "violet", "navy", "cyan"],
    "barcode": ["white", "yellow", "cyan", "black", "orange"], "dragon": ["navy", "white", "green", "cream", "black"],
    "sun": ["yellow", "orange", "cream", "navy", "blue"], "hilbert": ["white", "black", "pink", "cyan", "violet"],
    "squares": ["black", "white", "yellow", "violet", "green"], "circles": ["cream", "orange", "cyan", "black", "white"],
    "contour": ["white", "navy", "green", "cream", "orange"], "city": ["black", "white", "navy", "cyan", "cream"],
}
# 7通りまで足す（まだ使っていない配色から）
_ORDER = list(PALETTES)
for _n, (_k, _v) in enumerate(PAL_FOR.items()):
    _rest = [q for q in _ORDER[_n % 12:] + _ORDER[:_n % 12] if q not in _v]
    PAL_FOR[_k] = _v + _rest[:2]
_BG = ["#000000"]


def make(path, style, pal, seed, region):
    rng = np.random.default_rng(seed)
    if style in ("flowdark", "flowlight"):  # カウントダウンの表紙用：全面に描く
        flowfield.draw(path, seed, invert=(style == "flowlight"), quiet=(0, 0, 1, 0.5), focus=(0.6, 0.72))
        if style == "flowlight":
            flowfield.technical(path, path, seed, ui=(0.67, 0.78))
        return
    if style in ("attractor", "graph"):
        flowfield.dark_math(path, seed, hero=style)
        return
    if style == "sky":
        flowfield.blue_full(path, seed, ribbons=False)
        return
    if style in ("flag", "stage"):  # 写真を全面に。下は文字のために深い色を重ねる
        from pathlib import Path
        from PIL import Image, ImageOps
        im = ImageOps.exif_transpose(Image.open(Path(__file__).with_name("assets") / f"{style}.jpg")).convert("RGB")
        sc = max(W / im.width, H / im.height)
        im = im.resize((int(im.width * sc) + 1, int(im.height * sc) + 1), Image.LANCZOS)
        x0 = (im.width - W) // 2
        a = np.asarray(im.crop((x0, 0, x0 + W, H)), np.float32)
        yy = (np.arange(H) / H)[:, None, None]
        tint = np.array([20, 45, 110]) if style == "flag" else np.array([8, 8, 10])
        k = np.clip((yy - 0.40) / 0.38, 0, 1) ** 1.2 * (0.82 if style == "flag" else 0.9)
        a = a * (1 - k) + tint * k
        hk = np.clip(1 - yy / 0.19, 0, 1) ** 0.8 * 0.6  # ロゴと日付のまわりを暗く
        a = a * (1 - hk) + 6 * hk
        a += rng.normal(0, 6, (H, W, 1))
        Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(path)
        return
    if style.startswith("ph_"):  # 運営メンバーの写真。上に写真、下は文字のため黒へ
        from pathlib import Path
        from PIL import Image, ImageOps
        im = ImageOps.exif_transpose(Image.open(Path(__file__).with_name("assets") / f"{style}.jpg")).convert("RGB")
        fx, fy, ph = PHOTO_FOCUS.get(style, (0.5, 0.0, H))
        sc = max(W / im.width, ph / im.height)
        im = im.resize((int(im.width * sc) + 1, int(im.height * sc) + 1), Image.LANCZOS)
        x0 = int((im.width - W) * fx)
        y0 = int((im.height - ph) * fy)
        a = np.zeros((H, W, 3), np.float32) + 10
        a[:ph] = np.asarray(im.crop((x0, y0, x0 + W, y0 + ph)), np.float32)
        yy = (np.arange(H) / H)[:, None, None]
        end = ph / H
        top = end - 0.32
        k = np.clip((yy - top) / (end - top), 0, 1) ** 1.2
        a = a * (1 - k) + np.array([8, 9, 12]) * k
        hk = np.clip(1 - yy / 0.19, 0, 1) ** 0.8 * 0.62  # ロゴのまわりをなだらかに暗く
        a = a * (1 - hk) + 6 * hk
        a += rng.normal(0, 5, (H, W, 1))
        Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(path)
        return
    if style == "duo":  # 青背景の2人の写真を上に、同じ青で地を塗る
        from pathlib import Path
        from PIL import Image, ImageOps
        im = ImageOps.exif_transpose(Image.open(Path(__file__).with_name("assets") / "duo.jpg")).convert("RGB")
        im = im.resize((W, int(im.height * W / im.width)), Image.LANCZOS)
        a = np.zeros((H, W, 3), np.float32) + np.array([40, 120, 240], np.float32)
        y0 = 150
        ph = min(im.height, H - y0)
        a[y0:y0 + ph] = np.asarray(im, np.float32)[:ph]
        # 写真の下端を地の青になじませる
        fade = np.clip((np.arange(ph) - (ph - 140)) / 140, 0, 1)[:, None, None]
        a[y0:y0 + ph] = a[y0:y0 + ph] * (1 - fade) + np.array([28, 92, 200]) * fade
        a[y0 + ph:] = np.array([28, 92, 200])
        a[:y0] = np.asarray(im, np.float32)[:6].mean(axis=(0, 1))  # 上の帯も写真の青に
        a += rng.normal(0, 5, (H, W, 1))
        Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(path)
        return
    if style == "dusk":
        flowfield.blue_full(path, seed, photo="sky-dusk", top=(30, 40, 110), ribbons=False)
        return
    if style == "twilight":
        flowfield.blue_full(path, seed, photo="sky-twilight", top=(14, 18, 60), ribbons=False)
        return
    bg, ink, acc, _ = PALETTES[pal]
    _BG[0] = bg
    s, c = _ctx(bg)
    b = _box(region)
    c.save(); _clip(c, b)
    FUNCS[style](c, b, hexrgb(ink), hexrgb(acc), rng)
    c.restore()
    # 細い枠と番号の目印
    c.set_source_rgb(*hexrgb(ink)); c.set_line_width(1)
    c.move_to(b[0], b[3] + 10); c.line_to(b[2], b[3] + 10); c.stroke()
    # 紙のざらつき
    s.flush()
    buf = np.ndarray((H, W, 4), np.uint8, buffer=s.get_data())
    g = rng.normal(0, 6, (H, W, 1))
    buf[..., :3] = np.clip(buf[..., :3].astype(np.int16) + g, 0, 255).astype(np.uint8)
    s.mark_dirty()
    s.write_to_png(path)


# 写真ごとの切り出し：(横の位置, 縦の位置, 写真を置く高さ)
PHOTO_FOCUS = {
    "ph_huddle": (0.45, 0.0, 980), "ph_laugh": (0.30, 0.0, 860), "ph_work": (0.35, 0.0, 860),
    "ph_temple": (0.5, 0.69, 920), "ph_team5": (0.5, 0.81, 920), "ph_green": (0.5, 0.78, 920), "ph_brick": (0.5, 0.56, 900),
}


def mode_of(style, pal):
    if style.startswith("ph_"):
        return "dark", "#08090C"
    if style in ("flowdark", "attractor", "graph"):
        return "dark", "#000000"
    if style == "flowlight":
        return "light", "#FFFFFF"
    if style == "sky":
        return "dark", "#1D55C4"
    if style in ("dusk", "twilight"):
        return "dark", "#1A2060"
    if style == "flag":
        return "dark", "#2E5AA8"
    if style == "stage":
        return "dark", "#0A0A0C"
    if style == "duo":
        return "dark", "#1C5CC8"
    bg, ink, acc, m = PALETTES[pal]
    return m, bg
