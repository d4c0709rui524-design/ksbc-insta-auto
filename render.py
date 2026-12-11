"""posts.json から投稿画像（1080x1350 JPEG）と確認用ギャラリーを docs/ に作る。
1投稿＝3枚のカルーセル。白黒＋青、数式で描く背景（flowfield.py）を6種類入れ替える。
画像は docs/img/<投稿ID>-1.jpg 〜 -3.jpg。
使い方: pip install playwright cairocffi numpy && playwright install chromium && python3 render.py
"""
import base64
import html
import json
from datetime import date
from pathlib import Path

from playwright.sync_api import sync_playwright

import flowfield
import patterns

ROOT = Path(__file__).parent
POSTS = json.loads((ROOT / "content/posts.json").read_text(encoding="utf-8"))
OUT = ROOT / "docs/img"
BG = ROOT / "build/bg"
UI = {"count": (0.67, 0.78), "info": (0.78, 0.88), "steps": (0.70, 0.88), "qa": (0.67, 0.88),
      "big": (0.66, 0.88), "msg": (0.69, 0.88), "partners": (0.74, 0.88), "cta": (0.70, 0.88), "members": (0.80, 0.88), "person": (0.80, 0.88)}
# 背景の種類：flow=白地の流線＋青、spiral=白地の黄金螺旋、blue=全面の青、attr=黒地のアトラクタ、graph=黒地の完全グラフ、dflow=黒地の流線
MODE = {"flow": "light", "spiral": "light", "blue": "blue", "attr": "dark", "graph": "dark", "dflow": "dark"}
SECOND = ["blue", "dflow", "spiral", "graph", "flow", "attr"]
THIRD = ["dflow", "blue", "attr", "spiral", "graph", "flow"]
WD = "MON TUE WED THU FRI SAT SUN".split()

FORMULAS = [
    "φ = (1+√5) / 2", "lim<sub>t→3.13</sub> x(t)", "1 ≤ n ≤ 5", "∂(idea)/∂t > 0", "∫ x(t) dt",
    "Δt = t<sub>deadline</sub> − t<sub>now</sub>", "∇ × v", "e<sup>iπ</sup> + 1 = 0", "f : 想像 → 創造",
    "Σ team", "r = a·e<sup>bθ</sup>", "x(t+1) = x(t) + v·Δt", "dy/dx = f(x, y)", "∀ student ∈ 全国",
]


def b64(path):
    return "data:image/png;base64," + base64.b64encode(Path(path).read_bytes()).decode()


LOGO_W, LOGO_B = b64(ROOT / "assets/logo-white.png"), b64(ROOT / "assets/logo-black.png")
PHOTO = {k: "data:image/jpeg;base64," + base64.b64encode((ROOT / f"assets/people/{k}.jpg").read_bytes()).decode()
         for k in ("p1", "p2", "p3")}


def css(mode, bg="#FFFFFF", accent="#1F5CD9"):
    dark = mode != "light"
    ink = "#FFFFFF" if dark else "#111111"
    sub = "#D0D0D0" if dark else "#333333"
    hair = "rgba(255,255,255,.25)" if dark else "rgba(0,0,0,.22)"
    halo = f"0 0 18px {bg}, 0 0 36px {bg}"
    return f"""
*{{box-sizing:border-box}} body{{margin:0}}
.f{{width:1080px;height:1350px;position:relative;overflow:hidden;color:{ink};background:{bg};
  font-family:'Noto Sans CJK JP',sans-serif}}
.bg{{position:absolute;inset:0;width:100%;height:100%}}
.grid{{position:absolute;inset:0}}
.grid i{{position:absolute;background:{hair}}}
.fx{{position:absolute;font-family:'Latin Modern Mono Light','DejaVu Sans Mono',monospace;font-size:21px;color:{sub};white-space:nowrap;text-shadow:{halo}}}
.wrap{{position:absolute;inset:0;padding:64px 72px;display:flex;flex-direction:column}}
.top{{display:flex;justify-content:space-between;align-items:flex-start}}
.logo{{height:132px}}
.code{{font-family:'Latin Modern Mono Light','DejaVu Sans Mono',monospace;font-size:20px;line-height:1.6;text-align:right;color:{sub}}}
.content{{margin-top:84px;text-shadow:{halo}}}
.eyebrow{{font-family:'Latin Modern Mono Light',monospace;font-size:24px;letter-spacing:.12em;color:{sub};display:flex;gap:18px;align-items:center}}
.eyebrow::before{{content:"";width:14px;height:14px;background:{accent};flex:0 0 14px}}
.eyebrow::after{{content:"";flex:0 0 120px;height:1px;background:{sub}}}
h1{{margin:26px 0 0;font-family:'Noto Serif CJK JP',serif;font-weight:900;line-height:1.24;letter-spacing:.02em;white-space:pre-line}}
.big{{margin-top:30px;font-family:'Noto Serif CJK JP',serif;font-weight:900;line-height:1.08;letter-spacing:-.01em;white-space:pre-line}}
.lead{{margin-top:36px;font-weight:300;font-size:34px;line-height:1.75;max-width:820px}}
.ans{{margin-top:44px;display:flex;align-items:baseline;gap:26px}}
.ans b{{font-family:'Latin Modern Mono Light',monospace;font-weight:400;font-size:34px;border:1px solid {ink};padding:2px 14px}}
.ans span{{font-family:'Noto Serif CJK JP',serif;font-weight:900;font-size:76px}}
.rows{{margin-top:40px;border-top:1px solid {ink}}}
.row{{display:flex;gap:40px;align-items:baseline;padding:22px 0;border-bottom:1px solid {hair}}}
.row .k{{width:130px;flex-shrink:0;font-family:'Latin Modern Mono Light',monospace;font-size:22px;color:{sub}}}
.row .v{{font-family:'Noto Serif CJK JP',serif;font-weight:900;font-size:44px}}
.steps .row .k{{font-size:40px;color:{ink}}}
.name{{margin-top:36px;font-family:'Noto Serif CJK JP',serif;font-weight:900;font-size:150px;line-height:1;border-top:1px solid {ink};border-bottom:1px solid {ink};padding:44px 0}}
.count{{display:flex;align-items:flex-end;gap:16px;margin-top:6px}}
.count .n{{font-family:'Noto Serif CJK JP',serif;font-weight:900;font-size:430px;line-height:.86;letter-spacing:-.03em}}
.count .u{{font-family:'Noto Serif CJK JP',serif;font-weight:900;font-size:110px;line-height:1.2}}
.axis{{margin-top:auto;margin-bottom:34px;position:relative;height:92px;text-shadow:{halo}}}
.axis .l{{position:absolute;left:0;right:0;top:40px;height:1px;background:{ink}}}
.axis .t{{position:absolute;top:32px;width:1px;height:17px;background:{ink}}}
.axis .dot{{position:absolute;top:30px;width:21px;height:21px;margin-left:-10px;border-radius:50%;background:{accent}}}
.axis .lab{{position:absolute;top:62px;font-family:'Latin Modern Mono Light',monospace;font-size:20px;color:{sub};transform:translateX(-50%)}}
.axis .now{{position:absolute;top:0;font-family:'Latin Modern Mono Light',monospace;font-size:22px;white-space:nowrap;transform:translateX(-50%)}}
.bar{{margin-top:40px;position:relative;height:18px;border:1px solid {ink}}}
.bar i{{position:absolute;left:0;top:0;bottom:0;background:{accent}}}
.barlab{{display:flex;justify-content:space-between;margin-top:12px;font-family:'Latin Modern Mono Light',monospace;font-size:22px;color:{sub}}}
.box{{margin-top:44px;display:inline-flex;gap:28px;align-items:baseline;border:1px solid {ink};padding:22px 30px}}
.box b{{font-family:'Noto Serif CJK JP',serif;font-weight:900;font-size:52px}}
.box span{{font-family:'Latin Modern Mono Light',monospace;font-size:22px;color:{sub}}}
.ppl{{margin-top:44px;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:24px}}
.ph{{width:100%;aspect-ratio:4/5;object-fit:cover;display:block;border:1px solid {ink}}}
.ppl .ph{{aspect-ratio:1/1;object-position:50% 20%}}
.ppl .r{{margin-top:14px;font-family:'Latin Modern Mono Light',monospace;font-size:20px;color:{sub}}}
.ppl .n{{margin-top:4px;font-family:'Noto Serif CJK JP',serif;font-weight:900;font-size:40px}}
.one{{margin-top:36px;display:grid;grid-template-columns:480px minmax(0,1fr);gap:40px;align-items:end}}
.one .en{{font-family:'Latin Modern Mono Light',monospace;font-size:24px;letter-spacing:.1em;color:{sub}}}
.one .n{{font-family:'Noto Serif CJK JP',serif;font-weight:900;font-size:76px;line-height:1.15;writing-mode:vertical-rl;margin:0 0 18px}}
.one .r{{display:inline-block;margin-top:14px;border:1px solid {ink};padding:6px 16px;font-size:26px;font-weight:700}}
.tagbar{{position:absolute;width:120px;height:8px;background:{accent}}}
.label{{position:absolute;right:20px;top:470px;writing-mode:vertical-rl;font-family:'Latin Modern Mono Light',monospace;
  font-size:150px;letter-spacing:.02em;color:{"rgba(255,255,255,.30)" if dark else "rgba(0,0,0,.30)"};line-height:1}}
.foot{{margin-top:auto;border-top:1px solid {ink};padding-top:22px;display:flex;justify-content:space-between;align-items:baseline;
  font-weight:300;font-size:25px;text-shadow:{halo}}}
.foot b{{font-weight:700}}
.tight .row{{padding:13px 0}}
.artTop .content{{margin-top:auto}}
.artTop .foot{{margin-top:30px}}
"""


def esc(s):
    return html.escape(s)


def rows_html(pairs, cls="rows"):
    if len(pairs) >= 5:
        cls += " tight"
    return f'<div class="{cls}">' + "".join(f'<div class="row"><div class="k">{esc(a)}</div><div class="v"{" style=&quot;font-size:36px&quot;".replace("&quot;", chr(34)) if len(b) > 15 else ""}>{esc(b)}</div></div>' for a, b in pairs) + "</div>"


def inner(p):
    k = p["kind"]
    if k == "msg":
        ml = max(len(x) for x in p["title"].split("\n"))
        size = 104 if ml <= 8 else int(min(86, 880 / ml))
        return f'<div class="eyebrow">{esc(p.get("eyebrow", "MESSAGE"))}</div><h1 style="font-size:{size}px">{esc(p["title"])}</h1><div class="lead">{esc(p["body"])}</div>'
    if k == "qa":
        return (f'<div class="eyebrow">Q&amp;A</div><h1 style="font-size:96px">{esc(p["q"])}</h1>'
                f'<div class="ans"><b>A.</b><span>{esc(p["a"])}</span></div><div class="lead" style="margin-top:20px">{esc(p["body"])}</div>')
    if k == "company":
        return (f'<div class="eyebrow">THEME PARTNER ／ テーマ提供企業</div><div class="name">{esc(p["name"])}</div>'
                f'<div class="lead">{esc(p["body"])}</div>')
    if k == "tip":
        return (f'<div class="eyebrow">HINT N°{p["no"]} ／ アイデアのヒント</div>'
                f'<h1 style="font-size:92px">{esc(p["title"])}</h1><div class="lead">{esc(p["body"])}</div>')
    if k == "info":
        return f'<div class="eyebrow">{esc(p.get("eyebrow", "OVERVIEW"))}</div><h1 style="font-size:96px">{esc(p["title"])}</h1>' + rows_html(p["rows"])
    if k == "steps":
        return (f'<div class="eyebrow">{esc(p.get("eyebrow", "HOW TO ENTRY"))}</div><h1 style="font-size:{86 if len(p["steps"]) > 3 or "\n" in p["title"] else 96}px">{esc(p["title"])}</h1>'
                + rows_html([(f"0{i}", s) for i, s in enumerate(p["steps"], 1)], "rows steps"))
    if k == "count":
        if p["num"] == "LAST":
            n = '<div class="n" style="font-size:290px">LAST</div>'
        else:
            n = f'<div class="n">{p["num"]}</div><div class="u">日</div>'
        return (f'<div class="eyebrow">COUNTDOWN ／ t → 2026.12.31</div>'
                f'<h1 style="font-size:66px">{esc(p["label"])}</h1><div class="count">{n}</div>'
                f'<div class="lead" style="margin-top:20px">{esc(p["body"])}</div>')
    if k == "big":
        return (f'<div class="eyebrow">{esc(p["eyebrow"])}</div><div class="big" style="font-size:{p["size"]}px">{esc(p["big"])}</div>'
                f'<div class="lead">{esc(p["body"])}</div>')
    if k == "partners":
        return (f'<div class="eyebrow">{esc(p["eyebrow"])}</div><h1 style="font-size:84px">{esc(p["title"])}</h1>'
                + rows_html([(f"0{i}", n) for i, n in enumerate(p["names"], 1)]).replace('class="v"', 'class="v" style="font-size:64px"'))
    if k == "members":
        cards = "".join(f'<div><img class="ph" src="{PHOTO[ph]}" alt="{esc(n)}"><div class="r">{esc(role)}</div><div class="n">{esc(n)}</div></div>'
                        for ph, n, role in p["people"])
        return f'<div class="eyebrow">{esc(p["eyebrow"])}</div><h1 style="font-size:84px">{esc(p["title"])}</h1><div class="ppl">{cards}</div>'
    if k == "person":
        return (f'<div class="eyebrow">{esc(p["eyebrow"])}</div><div class="one">'
                f'<img class="ph" src="{PHOTO[p["photo"]]}" alt="{esc(p["name"])}">'
                f'<div><div class="n">{esc(p["name"])}</div><div class="en">ORGANIZER</div>'
                f'<div class="r">KSBC2027 {esc(p["role"])}</div><div class="en" style="margin-top:18px;font-family:inherit;letter-spacing:0;font-size:22px;line-height:1.5">{esc(p.get("school", ""))}</div></div></div>')
    if k == "cta":
        v = p["v"]
        eb = '<div class="eyebrow">ENTRY ／ エントリー</div>'
        if v == 0:
            return (eb + f'<div class="big" style="font-size:210px;font-family:\'Latin Modern Mono Light\',monospace;font-weight:400;letter-spacing:-.04em">ENTRY</div>'
                    f'<div class="lead">{esc(p["body"])}</div><div class="box"><span>DEADLINE</span><b>2026.12.31</b><span>THU</span></div>')
        if v == 1:
            pct = max(p["progress"], 0.02) * 100
            return (eb + f'<div class="big" style="font-size:170px">{esc(p["big"])}</div>'
                    f'<div class="bar"><i style="width:{pct:.1f}%"></i></div><div class="barlab"><span>12.12</span><span>12.31</span></div>'
                    f'<div class="lead">{esc(p["body"])}</div>')
        if v == 2:
            return (eb + f'<div class="big" style="font-size:104px;line-height:1.24">{esc(p["big"])}</div>'
                    + rows_html([(f"0{i}", s) for i, s in enumerate(p["steps"], 1)], "rows steps"))
        return (eb + f'<div class="big" style="font-size:190px;font-family:\'Latin Modern Mono Light\',monospace;font-weight:400;line-height:1">{esc(p["big"])}</div>'
                f'<div class="lead">{esc(p["body"])}</div><div class="box"><span>DEADLINE</span><b>2026.12.31</b><span>THU</span></div>')
    raise ValueError(k)


def axis(p):
    """12/12 → 12/31 の時間軸と、いまの位置"""
    d0, d1 = date(2026, 12, 12), date(2026, 12, 31)
    d = date.fromisoformat(p["date"])
    span = (d1 - d0).days
    ticks = "".join(f'<i class="t" style="left:{i / span * 100:.2f}%"></i>' for i in range(span + 1))
    pos = (d - d0).days / span * 100
    return (f'<div class="axis"><i class="l"></i>{ticks}<i class="dot" style="left:{pos:.2f}%"></i>'
            f'<span class="now" style="left:{min(max(pos, 6), 94):.2f}%">t = now</span>'
            f'<span class="lab" style="left:2%">12.12</span><span class="lab" style="left:97%">12.31</span></div>')


TOP_KINDS = {"msg", "tip", "company"}


def layout(slide):
    """poster：上に大きなモチーフ、文字は下にまとめる／strip：上に細いモチーフ、文字はその下"""
    k = slide["kind"]
    if k == "msg":
        return "poster" if slide["title"].count("\n") <= 1 else "strip"
    if k in ("tip", "company") or (k == "big" and slide["size"] >= 120) or (k == "cta" and slide["v"] in (0, 1)):
        return "poster"
    return "strip"


def region(slide):
    return (0.06, 0.155, 0.94, 0.44) if layout(slide) == "poster" else (0.06, 0.155, 0.94, 0.30)


# モチーフの下に添える「図の名前」
FIG = {
    "rose": "r = cos(kθ)", "lissajous": "x = sin(at + δ),  y = sin(bt)", "golden": "φ = (1 + √5) / 2", "burst": "r = r₀ + Exp(λ)",
    "truchet": "Truchet tiling", "moire": "moiré  ─  two centers", "eye": "θ ∈ [0, 2π)", "voronoi": "Voronoi diagram",
    "polyhedron": "|v| = 1  on  S²", "ridges": "y = f(x) + ε", "concentric": "rₙ = R − nΔr", "tree": "Lₙ₊₁ ≈ 0.7 Lₙ",
    "primes": "p : prime", "bauhaus": "■  ●  ▲", "halftone": "r ∝ 1 − d / D", "cardioid": "i  →  k·i  mod n",
    "waves": "y = sin(ax) · sin(bx)", "spiro": "hypotrochoid", "barcode": "KSBC  2027  1231", "dragon": "dragon curve,  n = 12",
    "sun": "72 rays", "hilbert": "Hilbert curve,  order 6", "squares": "θₙ = nα,  sₙ = 0.93ⁿ", "circles": "circle packing",
    "contour": "f(x, y) = c", "city": "vanishing point",
}


def _plan():
    """120枚すべてに、違う（モチーフ, 配色）を割り当てる"""
    import random
    rnd = random.Random(2027)
    combos, last = [], None
    for occ in range(7):
        order = patterns.STYLES[:]
        rnd.shuffle(order)
        if order[0] == last:
            order.append(order.pop(0))
        combos += [(s, patterns.PAL_FOR[s][occ]) for s in order]
        last = order[-1]
    slots = [(i, si) for i in range(len(POSTS)) for si in range(3)]
    special_at = [s for s in slots if s[1] == 0 and POSTS[s[0]]["slides"][0]["kind"] == "count"][::3][:len(patterns.SPECIAL)]
    plan, it = {}, iter(combos)
    for s in slots:  # 写真を指定したスライド
        if POSTS[s[0]]["slides"][s[1]].get("bgphoto"):
            plan[s] = (POSTS[s[0]]["slides"][s[1]]["bgphoto"], None)
    for k, s in enumerate(special_at):
        plan[s] = (patterns.SPECIAL[k], None)
    for s in slots:
        if s not in plan:
            plan[s] = next(it)
    return plan


PLAN = _plan()


def styles(i, p):
    return [PLAN[(i, si)] for si in range(3)]


def page(i, p, si, slide, style, bg_uri):
    st, pal = style
    mode, bgc = patterns.mode_of(st, pal)
    acc = patterns.PALETTES[pal][2] if pal else "#1F5CD9"
    if acc.upper() in ("#FFFFFF", "#F2E3B0") and mode == "light":
        acc = "#111111"
    special = pal is None
    lay = "special" if special else layout(slide)
    if st in ("flag", "stage", "duo") or st.startswith("ph_"):
        lay = "poster"
    dark = mode != "light"
    d = date.fromisoformat(p["date"])
    k = slide["kind"]
    meta = f'KSBC2027　{si + 1} / 3<br>{d.month}.{d.day:02d} {WD[d.weekday()]}　{p["time"]}'
    fig = ""
    if not special:
        y = region(slide)[3] * 1350 + 22
        fig = (f'<div class="fig" style="top:{y:.0f}px">FIG. {i * 3 + si + 1:03d}　─　{FIG[st]}</div>')
    extra = axis(p) if k == "count" else ""
    margin = {"poster": "auto", "strip": "274px", "special": "84px"}[lay]
    return f"""<!doctype html><html lang="ja"><head><meta charset="utf-8"><style>{css(mode, bgc, acc)}
.fig{{position:absolute;left:65px;font-family:'Latin Modern Mono Light','DejaVu Sans Mono',monospace;font-size:20px;letter-spacing:.04em;color:{"#D0D0D0" if dark else "#333333"}}}
.wrap .content{{margin-top:{margin}}}
.wrap.poster .foot{{margin-top:30px}}
.code{{font-size:21px;line-height:1.55}}
.lead{{font-weight:400}}
</style></head><body>
<div class="f"><img class="bg" src="{bg_uri}">{fig}
<div class="wrap {lay}">
<div class="top"><img class="logo" src="{LOGO_W if dark else LOGO_B}" alt="関西ビジネスコンテスト"><div class="code">{meta}</div></div>
<div class="content">{inner(slide)}</div>
{extra}
<div class="foot"{' style="margin-top:0"' if extra else ''}><span>締切 <b>2026.12.31</b>　／　本戦 <b>2027.03.13</b></span><span><b>ENTRY →</b> プロフィールのリンク</span></div>
</div></div></body></html>"""


def gallery():
    cards = "".join(
        f'<figure><div class="row3">' + "".join(f'<img src="img/{p["id"]}-{n}.jpg" loading="lazy">' for n in (1, 2, 3))
        + f'</div><figcaption><b>{p["date"]} {p["time"]}</b><pre>{html.escape(p["caption"])}</pre></figcaption></figure>' for p in POSTS)
    return f"""<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>KSBC2027 投稿予定</title><style>body{{margin:0;font-family:sans-serif;background:#111;color:#eee}}
h1{{padding:24px;margin:0;font-weight:400}}main{{display:grid;grid-template-columns:repeat(auto-fill,minmax(560px,1fr));gap:20px;padding:0 24px 40px}}
figure{{margin:0;background:#1c1c1c;border:1px solid #333}}.row3{{display:grid;grid-template-columns:repeat(3,1fr);gap:2px}}img{{width:100%;display:block}}
figcaption{{padding:12px;font-size:13px}}pre{{white-space:pre-wrap;font-family:inherit;margin:8px 0 0;color:#bbb}}</style></head>
<body><h1>KSBC2027 投稿予定（{len(POSTS)}件・各3枚）</h1><main>{cards}</main></body></html>"""


def make_bg(i, si, slide, style, out):
    st, pal = style
    seed = 2027 + i * 3 + si
    patterns.make(out, st, pal, seed, region(slide))


def hud(dark):
    col = "rgba(255,255,255,.55)" if dark else "rgba(0,0,0,.55)"
    t = "".join(f'<i style="position:absolute;left:{x}px;top:26px;width:1px;height:{14 if x % 120 == 40 else 7}px;background:{col}"></i>'
                for x in range(40, 1041, 24))
    t += f'<i style="position:absolute;left:40px;top:26px;width:1000px;height:1px;background:{col}"></i>'
    for side in ("left:14px", "right:14px"):
        t += "".join(f'<i style="position:absolute;{side};top:{y}px;width:{12 if y % 270 == 0 else 6}px;height:1px;background:{col}"></i>'
                     for y in range(135, 1300, 54))
    return t


def _bg_job(args):
    i, si = args
    p = POSTS[i]
    st = styles(i, p)[si]
    out = BG / f'{p["id"]}-{si + 1}.png'
    make_bg(i, si, p["slides"][si], st, str(out))
    return str(out)


def main(only=None):
    from multiprocessing import Pool
    OUT.mkdir(parents=True, exist_ok=True)
    BG.mkdir(parents=True, exist_ok=True)
    jobs = [(i, si) for i in range(len(POSTS)) for si in range(3) if only is None or i in only]
    with Pool(2) as pool:
        pool.map(_bg_job, jobs)
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": 1080, "height": 1350})
        for i, si in jobs:
            p = POSTS[i]
            st = styles(i, p)[si]
            bgp = BG / f'{p["id"]}-{si + 1}.png'
            pg.set_content(page(i, p, si, p["slides"][si], st, b64(bgp)), wait_until="load")
            pg.evaluate("document.fonts.ready")
            pg.screenshot(path=str(OUT / f'{p["id"]}-{si + 1}.jpg'), type="jpeg", quality=92)
        b.close()
    if only is None:
        (ROOT / "docs/index.html").write_text(gallery(), encoding="utf-8")
        (ROOT / "docs/.nojekyll").write_text("")
    print("rendered", len(jobs))


if __name__ == "__main__":
    import sys
    main([int(x) for x in sys.argv[1:]] or None)
