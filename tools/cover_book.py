#!/usr/bin/env python3
"""Render a subject book cover in the رؤية القانون identity.

  python3 tools/cover_book.py --title "النقود والبنوك" --year "الفرقة الثالثة" \
      --academy "أكاديمية رؤية القانون" --logo /tmp/logo-emblem.png --out assets/covers/money-and-banking.png
"""
import argparse, os
from PIL import Image, ImageDraw, ImageFont

W, H = 720, 960
CHAR_TOP = (52, 48, 49)
CHAR_BOT = (33, 30, 31)
GOLD = (189, 157, 96)
GOLD_SOFT = (225, 176, 118)
CREAM = (250, 247, 241)
HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, "fonts", "Cairo.ttf")


def font(size, weight):
    f = ImageFont.truetype(FONT, size, layout_engine=ImageFont.Layout.RAQM)
    try:
        axes = f.get_variation_axes()
        f.set_variation_by_axes([weight if ax["name"] == b"Weight" else ax["default"] for ax in axes])
    except Exception:
        pass
    return f


def rtl(d, xy, text, fnt, fill, anchor="mm"):
    d.text(xy, text, font=fnt, fill=fill, anchor=anchor, direction="rtl", language="ar")


def width_of(d, text, fnt):
    return d.textlength(text, font=fnt, direction="rtl", language="ar")


def wrap(d, text, fnt, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if width_of(d, trial, fnt) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur); cur = w
    if cur:
        lines.append(cur)
    return lines


def emblem(path, size):
    """Key the flat white background out of the rendered logo and snap the art
    to the two brand golds and the charcoal, so no pale halo shows on the cover."""
    im = Image.open(path).convert("RGBA")
    px = im.load()
    w, h = im.size
    palette = [(255, 255, 255), (189, 157, 96), (225, 176, 118), (57, 53, 54)]
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if r > 238 and g > 238 and b > 238:
                px[x, y] = (255, 255, 255, 0)
                continue
            best = min(palette[1:], key=lambda c: (c[0] - r) ** 2 + (c[1] - g) ** 2 + (c[2] - b) ** 2)
            px[x, y] = (best[0], best[1], best[2], 255)
    box = im.getbbox()
    im = im.crop(box)
    im.thumbnail((size * 2, size * 2), Image.LANCZOS)
    im = im.resize((im.width // 2, im.height // 2), Image.LANCZOS)
    return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--title", required=True)
    ap.add_argument("--year", required=True)
    ap.add_argument("--academy", default="أكاديمية رؤية القانون")
    ap.add_argument("--logo")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    img = Image.new("RGB", (W, H), CHAR_TOP)
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / (H - 1)
        d.line([(0, y), (W, y)], fill=tuple(int(CHAR_TOP[i] + (CHAR_BOT[i] - CHAR_TOP[i]) * t) for i in range(3)))

    # gold double frame
    d.rectangle([22, 22, W - 22, H - 22], outline=GOLD, width=2)
    d.rectangle([34, 34, W - 34, H - 34], outline=(92, 78, 52), width=1)

    f_acad = font(28, 600)
    rtl(d, (W / 2, 96), a.academy, f_acad, GOLD_SOFT)
    d.line([(W / 2 - 58, 128), (W / 2 + 58, 128)], fill=GOLD, width=2)

    f_title = font(100, 800)
    lines = wrap(d, a.title, f_title, W - 150)
    if len(lines) > 2:
        f_title = font(80, 800)
        lines = wrap(d, a.title, f_title, W - 160)
    line_h = int(f_title.size * 1.34)
    block = line_h * len(lines)
    top = 300 - block / 2
    for i, ln in enumerate(lines):
        rtl(d, (W / 2, top + line_h * i + line_h / 2), ln, f_title, CREAM)

    y = top + block + 26
    d.line([(W / 2 - 70, y), (W / 2 + 70, y)], fill=GOLD, width=3)
    d.rectangle([W / 2 - 4, y + 24, W / 2 + 4, y + 32], fill=GOLD)

    # emblem small, bottom right; the year balances it on the other side
    if a.logo and os.path.exists(a.logo):
        em = emblem(a.logo, 132)
        img.paste(em, (W - 56 - em.width, H - 96 - em.height), em)
    f_year = font(30, 600)
    rtl(d, (72, H - 108), a.year, f_year, GOLD_SOFT, anchor="lm")

    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    img.save(a.out, optimize=True)
    print("wrote", a.out, img.size)


if __name__ == "__main__":
    main()
