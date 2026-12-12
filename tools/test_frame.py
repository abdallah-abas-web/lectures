#!/usr/bin/env python3
"""One test frame: the light paper canvas with the cast and props placed."""
import os
from PIL import Image, ImageDraw, ImageFont

W, H = 1920, 1080
PAPER = (250, 247, 240)
INK = (57, 53, 54)
GOLD = (189, 157, 96)
GOLD_SOFT = (225, 176, 118)
TINT = (245, 237, 220)
LINE = (228, 222, 210)
FONT = os.path.join(os.path.dirname(__file__), "fonts", "Cairo.ttf")
A = os.path.join(os.path.dirname(__file__), "..", "video", "assets")


def f(size):
    return ImageFont.truetype(FONT, size)


def paste(img, name, x, y, h):
    p = Image.open(os.path.join(A, name + ".png")).convert("RGBA")
    w = round(p.width * h / p.height)
    p = p.resize((w, h), Image.LANCZOS)
    img.paste(p, (x, y), p)
    return w


def frame(out, phone=None):
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([36, 36, W - 36, H - 36], radius=24, outline=LINE, width=2)

    d.text((W - 88, 76), "أكاديمية رؤية القانون", font=f(30), fill=GOLD,
           anchor="ra", direction="rtl", language="ar")
    d.line([(W - 88 - 210, 134), (W - 88, 134)], fill=GOLD_SOFT, width=3)

    right = W - 100
    d.text((right, 196), "المقايضة", font=f(42), fill=GOLD,
           anchor="ra", direction="rtl", language="ar")
    lines = ["يلزم من يملك عشرين إردبا من الحبوب أن يرغب في الجمل،",
             "وقد لا يجد ما يريده عند صاحب الجمل في الوقت نفسه."]
    y, fnt = 300, f(46)
    for ln in lines:
        d.text((right, y), ln, font=fnt, fill=INK, anchor="ra", direction="rtl", language="ar")
        y += 82

    # example strip: chips on one row, centred on the strip axis, equal padding
    col0, col1 = 700, W - 88
    cx = (col0 + col1) // 2
    pad, gap, pillh, tsz = 44, 20, 92, 46
    items = ["الجمل", "عشرين إردبا من الحبوب", "سلعة ثالثة"]
    widths = [round(d.textlength(t, font=f(tsz), direction="rtl", language="ar")) + 48 for t in items]
    row = sum(widths) + gap * (len(items) - 1)
    cardw = row + pad * 2
    assert cardw <= col1 - col0, "example set does not fit the column: %d" % cardw
    x0 = cx - cardw // 2
    top = 556
    label_h, gap1, gap2 = 40, 18, 24
    cardh = pad + label_h + gap1 + gap2 + pillh + pad
    d.rounded_rectangle([x0, top, x0 + cardw, top + cardh], radius=20, fill=TINT, outline=GOLD_SOFT, width=2)
    d.text((cx, top + pad), "المثال", font=f(30), fill=GOLD, anchor="ma", direction="rtl", language="ar")
    ry = top + pad + label_h + gap1
    d.line([(x0 + pad, ry), (x0 + cardw - pad, ry)], fill=GOLD_SOFT, width=2)
    px = x0 + cardw - pad
    for it, pw in zip(items, widths):
        ptop = ry + gap2
        d.rounded_rectangle([px - pw, ptop, px, ptop + pillh], radius=pillh // 2,
                            fill=(250, 243, 229), outline=GOLD_SOFT, width=2)
        d.text(((px - pw) + pw // 2, ptop + pillh // 2), it, font=f(tsz), fill=INK,
               anchor="mm", direction="rtl", language="ar")
        px -= pw + gap
    print("card", cardw, "row", row, "col", col1 - col0)

    # scene column: own space, clear gap before the strip, feet on the strip's baseline
    ground = top + cardh
    paste(img, "prop-sacks", 112, ground - 122, 122)
    paste(img, "cast-man-young", 190, ground - 344, 344)
    paste(img, "prop-camel", 322, ground - 218, 218)
    paste(img, "cast-man-old", 558, ground - 322, 322)
    d.line([(104, ground + 4), (668, ground + 4)], fill=(232, 226, 214), width=3)

    img.save(out)
    print(out)
    if phone:
        img.resize((420, 236), Image.LANCZOS).save(phone)
        print(phone)


if __name__ == "__main__":
    frame("/downloads/test-frame-light.png", "/downloads/test-frame-phone.png")
