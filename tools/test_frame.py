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

    # example strip: label on its own line above the rule, items below at 44px
    strip = [760, 600, W - 88, 806]
    d.rounded_rectangle(strip, radius=18, fill=TINT, outline=GOLD_SOFT, width=2)
    d.text((strip[2] - 32, strip[1] + 24), "المثال", font=f(30), fill=GOLD,
           anchor="ra", direction="rtl", language="ar")
    rule_y = strip[1] + 78
    d.line([(strip[2] - 26, rule_y), (strip[0] + 26, rule_y)], fill=GOLD_SOFT, width=2)
    x = strip[2] - 32
    items = ["الجمل", "عشرين إردبا من الحبوب", "سلعة ثالثة"]
    for i, it in enumerate(items):
        d.text((x, rule_y + 24), it, font=f(44), fill=INK, anchor="ra", direction="rtl", language="ar")
        x -= d.textlength(it, font=f(44), direction="rtl", language="ar") + 30
        if i < len(items) - 1:
            d.ellipse([x - 12, rule_y + 52, x - 4, rule_y + 60], fill=GOLD_SOFT)
            x -= 26

    # scene column: own space, clear gap before the strip, feet on the strip's baseline
    ground = strip[3]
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
