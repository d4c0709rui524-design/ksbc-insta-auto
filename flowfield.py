"""数式（ノイズのベクトル場）で流線を描き、投稿の背景画像を作る。
同じ seed なら同じ絵になる。黒地に白線（invert=False）／白地に黒線（invert=True）。
"""
import math

import cairocffi as cairo
import numpy as np

W, H = 1080, 1350


def _noise(rng, cells, w, h):
    """なめらかな2次元ノイズ（格子の乱数をコサイン補間）"""
    g = rng.standard_normal((cells + 2, cells + 2))
    ys, xs = np.mgrid[0:h, 0:w]
    fx, fy = xs / w * cells, ys / h * cells
    x0, y0 = fx.astype(int), fy.astype(int)
    tx, ty = fx - x0, fy - y0
    sx, sy = (1 - np.cos(tx * math.pi)) / 2, (1 - np.cos(ty * math.pi)) / 2
    a = g[y0, x0] * (1 - sx) + g[y0, x0 + 1] * sx
    b = g[y0 + 1, x0] * (1 - sx) + g[y0 + 1, x0 + 1] * sx
    return a * (1 - sy) + b * sy


def draw(path, seed, invert=False, focus=(0.62, 0.62), quiet=(0.0, 0.0, 1.0, 0.36)):
    """focus: 線が渦を巻いて集まる中心（0〜1）。quiet: 文字を置くので線を薄くする範囲 (x0,y0,x1,y1)。"""
    rng = np.random.default_rng(seed)
    s = 4  # 場は1/4解像度で持つ
    fw, fh = W // s, H // s
    # 流れ関数（ノイズ＋上へ伸びる煙のすじ）の回転（curl）を速度にする：線が1か所に潰れない
    ys, xs = np.mgrid[0:fh, 0:fw]
    cx, cy = focus[0] * fw, focus[1] * fh
    plume = np.exp(-((xs - cx - (ys - cy) * 0.35) / (0.16 * fw)) ** 2) * np.clip((cy + 0.25 * fh - ys) / fh, 0, 1)
    psi = (_noise(rng, 4, fw, fh) * 26 + _noise(rng, 9, fw, fh) * 9 + _noise(rng, 23, fw, fh) * 1.5
           + np.exp(-((xs - cx) ** 2 + (ys - cy) ** 2) / (0.22 * fw) ** 2) * 30 + plume * 40)
    gy, gx = np.gradient(psi)
    vx, vy = gy, -gx
    sp = np.hypot(vx, vy) + 1e-6
    vx, vy = vx / sp, vy / sp - 0.25
    bg, fg = ((1, 1, 1), (0.07, 0.07, 0.07)) if invert else ((0, 0, 0), (1, 1, 1))
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    c = cairo.Context(surf)
    c.set_source_rgb(*bg)
    c.paint()
    c.set_line_cap(cairo.LINE_CAP_ROUND)

    n = 5200
    # 出発点：下半分と渦の中心に多く
    px = np.concatenate([rng.uniform(-40, W + 40, n // 2), rng.normal(focus[0] * W, 170, n // 2)])
    py = np.concatenate([rng.uniform(H * 0.45, H + 40, n // 2), rng.normal(focus[1] * H, 220, n // 2)])
    qx0, qy0, qx1, qy1 = (quiet[0] * W, quiet[1] * H, quiet[2] * W, quiet[3] * H)
    step = 3.0
    for i in range(n):
        x, y = px[i], py[i]
        alpha = rng.uniform(0.05, 0.2)
        c.set_line_width(rng.uniform(0.4, 1.1))
        c.move_to(x, y)
        alive = 0
        wob = 0.0
        steps = int(rng.integers(40, 170))
        for _ in range(steps):
            ix, iy = int(x / s), int(y / s)
            if not (0 <= ix < fw and 0 <= iy < fh):
                break
            wob += rng.normal(0, 0.06)
            x += (vx[iy, ix] + wob) * step
            y += (vy[iy, ix] - wob * 0.5) * step
            c.line_to(x, y)
            alive += 1
        if alive < 6:
            c.new_path()
            continue
        mx, my = (px[i] + x) / 2, (py[i] + y) / 2
        if qx0 <= mx <= qx1 and qy0 <= my <= qy1:
            alpha *= 0.25
        c.set_source_rgba(*fg, alpha)
        c.stroke()
    surf.write_to_png(path)


if __name__ == "__main__":
    import sys
    draw(sys.argv[1] if len(sys.argv) > 1 else "/tmp/ff.png", 7)


RED = (0.12, 0.36, 0.85)  # アクセント色（青）


def technical(path_in, path_out, seed, ui=(0.5, 0.88)):
    """流線の上に、透視の補助線・赤い作図線・点の格子・UI片・ハザード線を重ねる（白地用）"""
    rng = np.random.default_rng(seed + 991)
    src = cairo.ImageSurface.create_from_png(path_in)
    w, h = src.get_width(), src.get_height()
    c = cairo.Context(src)
    qy1, qy2 = ui[0] * h, ui[1] * h

    # 1. 透視の補助線：消失点から放射
    vx, vy = rng.uniform(0.55, 0.85) * w, rng.uniform(0.05, 0.25) * h
    for k in range(18):
        a = math.pi * (0.15 + 0.7 * k / 17) + rng.normal(0, 0.03)
        L = 2.2 * max(w, h)
        c.move_to(vx, vy)
        c.line_to(vx + math.cos(a) * L, vy + math.sin(a) * L)
        c.set_source_rgba(0, 0, 0, 0.16 if k % 3 else 0.32)
        c.set_line_width(0.8)
        c.stroke()
    # 地平線のような水平の帯（パースのかかった床）
    for k in range(7):
        y = h * 0.78 + (k ** 1.7) * 9
        c.move_to(0, y)
        c.line_to(w, y - 20)
        c.set_source_rgba(0, 0, 0, 0.18)
        c.set_line_width(0.7)
        c.stroke()

    # 2. 赤い作図線：消失点を通る2本の直線と大きな円弧
    c.set_source_rgba(*RED, 0.85)
    c.set_line_width(1.2)
    for a in (rng.uniform(2.0, 2.4), rng.uniform(0.9, 1.3)):
        c.move_to(vx - math.cos(a) * 3000, vy - math.sin(a) * 3000)
        c.line_to(vx + math.cos(a) * 3000, vy + math.sin(a) * 3000)
        c.stroke()
    c.arc(vx, vy + h * 0.55, h * rng.uniform(0.55, 0.7), math.pi * 1.05, math.pi * 1.85)
    c.stroke()

    # 3. 十字の作図マーク（黄金比の交点）
    c.set_source_rgba(0, 0, 0, 0.55)
    c.set_line_width(1)
    for gx in (0.382, 0.618):
        for gy in (0.382, 0.618):
            x, y = gx * w, gy * h
            c.move_to(x - 14, y); c.line_to(x + 14, y)
            c.move_to(x, y - 14); c.line_to(x, y + 14)
            c.stroke()
            c.arc(x, y, 6, 0, 2 * math.pi)
            c.stroke()

    # 4. 点の格子（いくつかの長方形の範囲だけ）
    c.set_source_rgba(0, 0, 0, 0.35)
    for _ in range(3):
        x0, y0 = rng.uniform(0, w * 0.7), rng.uniform(qy1, max(qy1 + 1, qy2 - 160))
        for gx in range(int(rng.integers(6, 14))):
            for gy in range(int(rng.integers(4, 9))):
                c.rectangle(x0 + gx * 22, y0 + gy * 22, 2, 2)
        c.fill()

    # 5. UI片：細い枠、黒いバー、点線
    for _ in range(6):
        bw, bh = rng.uniform(80, 320), rng.uniform(30, 140)
        x, y = rng.uniform(0, w * 0.85), rng.uniform(qy1, max(qy1 + 1, qy2 - bh))
        c.rectangle(x, y, bw, bh)
        c.set_source_rgba(0, 0, 0, 0.45)
        c.set_line_width(0.8)
        c.stroke()
        # 角のL字
        c.move_to(x - 8, y); c.line_to(x - 8, y - 8); c.line_to(x, y - 8)
        c.stroke()
    for _ in range(9):
        x, y = rng.uniform(0, w * 0.9), rng.uniform(qy1, qy2)
        c.rectangle(x, y, rng.uniform(30, 240), rng.choice([3, 5, 9, 14]))
        c.set_source_rgba(0, 0, 0, rng.uniform(0.55, 0.9))
        c.fill()
    c.set_dash([4, 6])
    for _ in range(4):
        x, y = rng.uniform(0, w * 0.6), rng.uniform(qy1, qy2)
        c.move_to(x, y); c.line_to(x + rng.uniform(120, 400), y)
        c.set_source_rgba(0, 0, 0, 0.5)
        c.set_line_width(1)
        c.stroke()
    c.set_dash([])
    # 縦のバーコード
    x, y = rng.uniform(w * 0.05, w * 0.3), rng.uniform(qy1, max(qy1 + 1, qy2 - 46))
    for k in range(int(rng.integers(10, 18))):
        c.rectangle(x + k * 7, y, rng.choice([1, 2, 3]), 46)
    c.set_source_rgba(0, 0, 0, 0.8)
    c.fill()

    # 6. 赤いハザード線
    hx, hy = rng.uniform(w * 0.45, w * 0.75), rng.uniform(qy1, max(qy1 + 1, qy2 - 40))
    c.set_source_rgba(*RED, 0.95)
    for k in range(9):
        x = hx + k * 22
        c.move_to(x, hy + 40); c.line_to(x + 16, hy); c.line_to(x + 26, hy); c.line_to(x + 10, hy + 40)
        c.close_path()
    c.fill()
    src.write_to_png(path_out)


def dark_math(path, seed, w=1080, h=1350, hero="attractor"):
    """黒地：パースのついたワイヤーフレームの床＋数式の主役（ストレンジアトラクタ or 完全グラフ）"""
    rng = np.random.default_rng(seed)
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h)
    c = cairo.Context(surf)
    c.set_source_rgb(0, 0, 0)
    c.paint()
    # 床：消失点に向かう線と、奥ほど詰まる横線
    vx, vy = w * rng.uniform(0.4, 0.6), h * 0.56
    c.set_line_width(0.8)
    for k in range(-30, 31):
        c.move_to(vx, vy)
        c.line_to(vx + k * 90, h + 40)
        c.set_source_rgba(1, 1, 1, 0.13)
        c.stroke()
    for k in range(1, 26):
        y = vy + (h - vy) * (k / 25) ** 2.2
        c.move_to(0, y); c.line_to(w, y)
        c.set_source_rgba(1, 1, 1, 0.10 + 0.12 * k / 25)
        c.stroke()

    if hero == "attractor":
        # Peter de Jong アトラクタ：x' = sin(a·y) − cos(b·x), y' = sin(c·x) − cos(d·y)
        a, b, cc, d = 1.4 + rng.normal(0, .05), -2.3 + rng.normal(0, .05), 2.4 + rng.normal(0, .05), -2.1 + rng.normal(0, .05)
        x = rng.uniform(-1, 1, 20000); y = rng.uniform(-1, 1, 20000)
        H = np.zeros((h, w), np.float32)
        cx, cy, s = w * 0.58, h * 0.68, h * 0.135
        for it in range(160):
            x, y = np.sin(a * y) - np.cos(b * x), np.sin(cc * x) - np.cos(d * y)
            if it > 10:
                px = (cx + x * s).astype(int); py = (cy + y * s * 0.9).astype(int)
                m = (px >= 0) & (px < w) & (py >= 0) & (py < h)
                np.add.at(H, (py[m], px[m]), 1)
        img = (np.log1p(H) / np.log1p(H.max())) ** 0.8
        buf = np.ndarray((h, w, 4), np.uint8, buffer=surf.get_data())
        surf.flush()
        add = (img * 255).astype(np.uint16)
        for ch in range(3):
            buf[..., ch] = np.minimum(255, buf[..., ch].astype(np.uint16) + add).astype(np.uint8)
        surf.mark_dirty()
    else:
        # 完全グラフ：格子点どうしをすべて結ぶ
        pts = []
        cx, cy = w * 0.6, h * 0.66
        for r in range(-3, 4):
            for q in range(-4, 5):
                if abs(r) + abs(q) * 0.6 > 4.2:
                    continue
                pts.append((cx + q * 84 + (r % 2) * 42, cy + r * 82))
        pts = np.array(pts)
        c.set_line_width(0.6)
        for i in range(len(pts)):
            for j in range(i + 1, len(pts)):
                c.move_to(*pts[i]); c.line_to(*pts[j])
                c.set_source_rgba(1, 1, 1, 0.07)
                c.stroke()
        c.set_source_rgba(1, 1, 1, 0.9)
        for p in pts:
            c.arc(p[0], p[1], 2.2, 0, 2 * math.pi); c.fill()

    # 赤い作図円と1点
    c.set_source_rgba(*RED, 0.8)
    c.set_line_width(1.1)
    c.arc(w * 0.6, h * 0.66, h * 0.27, math.pi * 1.1, math.pi * 1.9)
    c.stroke()
    c.arc(w * 0.6 + rng.uniform(-60, 60), h * 0.66 + rng.uniform(-60, 60), 5, 0, 2 * math.pi)
    c.fill()
    surf.write_to_png(path)


BLUE_D, BLUE_L = np.array([16, 70, 190]), np.array([110, 170, 245])
_SKY = {}


def sky_crop(rng, pw, ph, name="sky"):
    """assets/<name>.jpg（空の写真）から、pw×ph の範囲をランダムに切り出す（RGB float）"""
    from pathlib import Path
    from PIL import Image
    if name not in _SKY:
        _SKY[name] = Image.open(Path(__file__).with_name("assets") / f"{name}.jpg").convert("RGB")
    sky = _SKY[name]
    W, H = sky.size
    sc = max(pw / W, ph / H) * rng.uniform(1.0, 1.6)
    im = sky.resize((int(W * sc) + 1, int(H * sc) + 1), Image.LANCZOS)
    x = int(rng.uniform(0, im.width - pw)); y = int(rng.uniform(0, im.height - ph))
    a = np.asarray(im.crop((x, y, x + pw, y + ph)), np.float32)
    # 網点：暗い（青い）ところに点
    yy, xx = np.mgrid[0:ph, 0:pw]
    lum = a.mean(axis=2)
    dots = ((xx % 6) < 2) & ((yy % 6) < 2) & (lum < 170)
    a[dots] *= 0.82
    return a


def blue_layer(path_in, path_out, seed, ui=(0.5, 0.88)):
    """青い面（空のグラデーション＋雲状ノイズ＋網点）、白いリボン、点の格子、ざらつき"""
    rng = np.random.default_rng(seed + 77)
    src = cairo.ImageSurface.create_from_png(path_in)
    w, h = src.get_width(), src.get_height()
    buf = np.ndarray((h, w, 4), np.uint8, buffer=src.get_data())
    src.flush()
    rgb = buf[..., [2, 1, 0]].astype(np.float32)

    # 青い面：文字の下の帯に1〜2枚
    y0 = int(ui[0] * h) + int(rng.integers(0, 40))
    y1 = int(min(ui[1] * h, y0 + rng.uniform(0.16, 0.26) * h))
    panels = [(int(rng.uniform(0.30, 0.48) * w), y0, w + 10, y1)]
    for x0, a, x1, b in panels:
        ph, pw = b - a, min(x1, w) - x0
        col = sky_crop(rng, pw, ph)
        rgb[a:b, x0:x0 + pw] = col

    surf = rgb
    out = np.empty_like(buf)
    out[..., 0], out[..., 1], out[..., 2], out[..., 3] = surf[..., 2], surf[..., 1], surf[..., 0], 255
    buf[:] = np.clip(out, 0, 255)
    src.mark_dirty()

    c = cairo.Context(src)
    # 点の格子（全面）
    c.set_source_rgba(0, 0, 0, 0.4)
    for gx in range(23, w, 46):
        for gy in range(23, h, 46):
            c.rectangle(gx - 1, gy - 1, 2.4, 2.4)
    c.fill()

    # 白いリボン：左下から右上へ、1点を通ってうねる
    px, py = rng.uniform(0.55, 0.72) * w, rng.uniform(ui[0] + 0.04, ui[0] + 0.12) * h
    top = (ui[0] - 0.02) * h
    for k in range(11):
        sx, sy = rng.uniform(-0.3, -0.02) * w, rng.uniform(ui[0] + 0.06, ui[1] - 0.01) * h
        ex, ey = rng.uniform(1.02, 1.3) * w, rng.uniform(ui[0] * h, ui[1] * h)
        lo, hi = ui[0] * h, ui[1] * h
        c1 = (rng.uniform(0.15, 0.45) * w, rng.uniform(hi - 60, hi + 120))
        c2 = (rng.uniform(0.55, 0.85) * w, rng.uniform(lo - 140, lo + 60))
        wid = rng.choice([2, 4, 8, 14, 24])
        for lw, col in ((wid + 2.2, (0.05, 0.05, 0.08, 0.9)), (wid, (1, 1, 1, 1))):
            c.move_to(sx, sy)
            c.curve_to(c1[0], c1[1], c2[0], c2[1], ex, ey)
            c.set_line_width(lw)
            c.set_source_rgba(*col)
            c.stroke()
        if wid >= 14 and rng.random() < 0.6:  # 青い影
            c.move_to(sx, sy)
            c.curve_to(c1[0], c1[1] + 4, c2[0], c2[1] + 4, ex, ey + 4)
            c.set_line_width(wid * 0.35)
            c.set_source_rgba(0.12, 0.36, 0.85, 0.85)
            c.stroke()
    # 細い黒線の束
    for k in range(26):
        c.move_to(px + rng.normal(0, 20), py + rng.normal(0, 20))
        a = rng.uniform(-0.25, 0.9)
        L = rng.uniform(300, 900)
        c.line_to(px + math.cos(a) * L, py + math.sin(a) * L)
        c.set_source_rgba(0, 0, 0, 0.35)
        c.set_line_width(0.8)
        c.stroke()
    src.flush()

    # ざらつき
    g = rng.normal(0, 9, (h, w, 1))
    arr = np.ndarray((h, w, 4), np.uint8, buffer=src.get_data())
    arr[..., :3] = np.clip(arr[..., :3].astype(np.int16) + g, 0, 255).astype(np.uint8)
    src.mark_dirty()
    src.write_to_png(path_out)


def blue_full(path, seed, w=1080, h=1350, photo="sky", top=None, ribbons=True):
    """全面が空の写真：上は深い色をかぶせて文字を読みやすく、下に白いリボンと点の格子"""
    rng = np.random.default_rng(seed + 5)
    col = sky_crop(rng, w, h, photo)
    # 文字を置く上半分は、深い青をかぶせて雲を沈める
    yy = np.arange(h) / h
    k = np.maximum(np.clip(1 - yy / 0.72, 0, 1) ** 0.7 * 0.88, np.clip((yy - 0.86) / 0.1, 0, 1) * 0.75)[:, None, None]
    col = col * (1 - k) + (BLUE_D if top is None else np.array(top)) * k
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h)
    buf = np.ndarray((h, w, 4), np.uint8, buffer=surf.get_data())
    buf[..., 0], buf[..., 1], buf[..., 2] = col[..., 2], col[..., 1], col[..., 0]
    surf.mark_dirty()
    c = cairo.Context(surf)
    c.set_source_rgba(1, 1, 1, 0.45)
    for gx in range(23, w, 46):
        for gy in range(23, h, 46):
            c.rectangle(gx - 1, gy - 1, 2.4, 2.4)
    c.fill()
    lo, hi = 0.66 * h, 0.88 * h
    for k in range(12 if ribbons else 0):
        sx, sy = rng.uniform(-0.3, -0.02) * w, rng.uniform(lo, hi)
        ex, ey = rng.uniform(1.02, 1.3) * w, rng.uniform(lo - 80, hi)
        c1 = (rng.uniform(0.15, 0.45) * w, rng.uniform(hi - 60, hi + 100))
        c2 = (rng.uniform(0.55, 0.85) * w, rng.uniform(lo - 120, lo + 60))
        wid = rng.choice([2, 4, 8, 14, 24])
        for lw, cc in ((wid + 2.2, (0.04, 0.1, 0.3, 0.9)), (wid, (1, 1, 1, 1))):
            c.move_to(sx, sy); c.curve_to(*c1, *c2, ex, ey)
            c.set_line_width(lw); c.set_source_rgba(*cc); c.stroke()
    # 白い作図線
    c.set_source_rgba(1, 1, 1, 0.6); c.set_line_width(1)
    c.arc(w * 0.7, h * 0.95, h * 0.5, math.pi * 1.05, math.pi * 1.9); c.stroke()
    surf.flush()
    g = rng.normal(0, 9, (h, w, 1))
    buf[..., :3] = np.clip(buf[..., :3].astype(np.int16) + g, 0, 255).astype(np.uint8)
    surf.mark_dirty()
    surf.write_to_png(path)


def white_spiral(path, seed, w=1080, h=1350):
    """白地：黄金長方形の分割と黄金螺旋、点の格子、青い作図円、ざらつき"""
    rng = np.random.default_rng(seed + 9)
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h)
    c = cairo.Context(surf)
    c.set_source_rgb(0.97, 0.97, 0.96); c.paint()
    c.set_source_rgba(0, 0, 0, 0.4)
    for gx in range(23, w, 46):
        for gy in range(23, h, 46):
            c.rectangle(gx - 1, gy - 1, 2.4, 2.4)
    c.fill()
    phi = (1 + 5 ** 0.5) / 2
    W0 = w * 0.88
    x, y, ww, hh = (w - W0) / 2, h - W0 / phi - 150, W0, W0 / phi
    c.set_line_width(1)
    rects = []
    for k in range(10):  # 正方形を切り取りながら回る
        s = min(ww, hh)
        d = k % 4
        if d == 0:   sq = (x, y, s, s); x, ww = x + s, ww - s
        elif d == 1: sq = (x, y, s, s); y, hh = y + s, hh - s
        elif d == 2: sq = (x + ww - s, y, s, s); ww -= s
        else:        sq = (x, y + hh - s, s, s); hh -= s
        rects.append((sq, d))
    for (sx, sy, s, _), d in rects:
        c.rectangle(sx, sy, s, s); c.set_source_rgba(0, 0, 0, 0.45); c.stroke()
    c.set_line_width(2.2); c.set_source_rgba(0.05, 0.05, 0.05, 0.9)
    for (sx, sy, s, _), d in rects:  # 四分円をつなぐ
        cx, cy, a0 = {0: (sx + s, sy + s, math.pi), 1: (sx, sy + s, 1.5 * math.pi),
                      2: (sx, sy, 0), 3: (sx + s, sy, 0.5 * math.pi)}[d]
        c.arc(cx, cy, s, a0, a0 + math.pi / 2); c.stroke()
    c.set_source_rgba(*RED, 0.85); c.set_line_width(1.2)
    c.arc(w * 0.62, h * 0.7, h * 0.3, 0, 2 * math.pi); c.stroke()
    c.move_to(0, h * 0.618); c.line_to(w, h * 0.618); c.stroke()
    surf.flush()
    buf = np.ndarray((h, w, 4), np.uint8, buffer=surf.get_data())
    g = rng.normal(0, 8, (h, w, 1))
    buf[..., :3] = np.clip(buf[..., :3].astype(np.int16) + g, 0, 255).astype(np.uint8)
    surf.mark_dirty()
    surf.write_to_png(path)
