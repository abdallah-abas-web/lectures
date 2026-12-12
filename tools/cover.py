#!/usr/bin/env python3
"""Render a subject cover image.

  python3 tools/cover.py --title "النقود والبنوك" --year "الفرقة الثالثة" --out assets/covers/money-and-banking.png

Cairo (variable) is read from tools/fonts/Cairo.ttf. Arabic is shaped by
Pillow's libraqm layout engine, so Pillow must be built with Raqm.
"""
import argparse
import os

from PIL import Image, ImageDraw, ImageFont

W, H = 720, 960
# أكاديمية رؤية القانون: navy and purple from the mark, cream paper, gold rule
GREEN_TOP = (14, 11, 63)
GREEN_BOT = (4, 6, 48)
CREAM = (244, 246, 255)
SAND = (196, 200, 235)
GOLD = (108, 48, 209)
FRAME_IN = (44, 30, 110)

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, "fonts", "Cairo.ttf")


def font(size, weight):
    f = ImageFont.truetype(FONT, size, layout_engine=ImageFont.Layout.RAQM)
    try:
        axes = f.get_variation_axes()
        values = [weight if ax["name"] == b"Weight" else ax["default"] for ax in axes]
        f.set_variation_by_axes(values)
    except Exception:
        pass
    return f


def draw_rtl(d, xy, text, fnt, fill, anchor="mm"):
    d.text(xy, text, font=fnt, fill=fill, anchor=anchor, direction="rtl", language="ar")


def width_of(d, text, fnt):
    return d.textlength(text, font=fnt, direction="rtl", language="ar")


def wrap(draw, text, fnt, max_w):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if width_of(draw, trial, fnt) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--title", required=True)
    ap.add_argument("--year", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--kicker", default="")
    a = ap.parse_args()

    img = Image.new("RGB", (W, H), GREEN_TOP)
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / (H - 1)
        d.line([(0, y), (W, y)],
               fill=tuple(int(GREEN_TOP[i] + (GREEN_BOT[i] - GREEN_TOP[i]) * t) for i in range(3)))

    d.rectangle([26, 26, W - 26, H - 26], outline=SAND, width=2)
    d.rectangle([40, 40, W - 40, H - 40], outline=FRAME_IN, width=1)

    f_year = font(30, 400)
    draw_rtl(d, (W / 2, 120), a.year, f_year, SAND)

    f_title = font(88, 700)
    lines = wrap(d, a.title, f_title, W - 150)
    if len(lines) > 3:
        f_title = font(72, 700)
        lines = wrap(d, a.title, f_title, W - 150)
    line_h = int(f_title.size * 1.42)
    block_h = line_h * len(lines)
    top = H / 2 - block_h / 2
    for i, ln in enumerate(lines):
        draw_rtl(d, (W / 2, top + line_h * i + line_h / 2), ln, f_title, CREAM)

    rule_y = top + block_h + 46
    d.line([(W / 2 - 70, rule_y), (W / 2 + 70, rule_y)], fill=GOLD, width=3)
    d.rectangle([W / 2 - 5, rule_y + 26, W / 2 + 5, rule_y + 36], fill=GOLD)

    if a.kicker:
        f_k = font(26, 400)
        draw_rtl(d, (W / 2, H - 130), a.kicker, f_k, SAND)

    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    img.save(a.out, optimize=True)
    print("wrote", a.out, img.size)


if __name__ == "__main__":
    main()
