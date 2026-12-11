"""全投稿を1ページ1投稿（3枚＋日時＋キャプション）で並べた一覧PDFを作る。python3 make_pdf.py 出力先.pdf"""
import json
import sys
from datetime import date
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).parent
P = json.loads((ROOT / "content/posts.json").read_text(encoding="utf-8"))
WD = "月火水木金土日"
B = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
R = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"


def main(out):
    fT, fS, fC, fN = ImageFont.truetype(B, 40), ImageFont.truetype(R, 22), ImageFont.truetype(R, 21), ImageFont.truetype(B, 22)
    pages = []
    c = Image.new("RGB", (1754, 1240), "white"); d = ImageDraw.Draw(c)
    d.text((90, 90), "KSBC2027 Instagram 投稿一覧", font=ImageFont.truetype(B, 64), fill="black")
    d.text((90, 190), f"2026年12月12日〜12月31日　毎日12:00・20:00　全{len(P)}投稿（各3枚・計{len(P) * 3}枚）", font=ImageFont.truetype(R, 30), fill="#333")
    tw, th = 152, 190
    for k, p in enumerate(P):
        x = 90 + (k % 10) * (tw + 6); y = 280 + (k // 10) * (th + 34)
        c.paste(Image.open(ROOT / f"docs/img/{p['id']}-1.jpg").resize((tw, th)), (x, y))
        dd = date.fromisoformat(p["date"])
        d.text((x, y + th + 4), f"{dd.month}/{dd.day} {p['time']}", font=ImageFont.truetype(R, 18), fill="#444")
    pages.append(c)
    for n, p in enumerate(P, 1):
        pg = Image.new("RGB", (1754, 1240), "white"); d = ImageDraw.Draw(pg)
        dd = date.fromisoformat(p["date"])
        d.text((70, 50), f"{dd.month}月{dd.day}日（{WD[dd.weekday()]}） {p['time']}", font=fT, fill="black")
        d.text((1684, 62), f"{n} / {len(P)}　{p['id']}", font=fS, fill="#666", anchor="ra")
        iw, ih = 520, 650
        for k in range(3):
            x = 70 + k * (iw + 27)
            pg.paste(Image.open(ROOT / f"docs/img/{p['id']}-{k + 1}.jpg").resize((iw, ih), Image.LANCZOS), (x, 120))
            d.rectangle((x, 120, x + iw - 1, 120 + ih - 1), outline="#ccc")
            d.text((x, 120 + ih + 8), f"{k + 1}枚目", font=fN, fill="#333")
        y = 830
        d.text((70, y), "キャプション", font=fN, fill="black"); y += 36
        for line in p["caption"].split("\n"):
            while line:
                cut = len(line)
                while d.textlength(line[:cut], font=fC) > 1610:
                    cut -= 1
                d.text((70, y), line[:cut], font=fC, fill="#222"); y += 29; line = line[cut:]
        pages.append(pg)
    pages[0].save(out, save_all=True, append_images=pages[1:], resolution=150)
    print(len(pages), "pages ->", out)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "KSBC2027 投稿一覧.pdf")
