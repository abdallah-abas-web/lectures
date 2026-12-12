#!/usr/bin/env python3
"""Cut the cast and prop sheets into separate transparent assets.

    python3 tools/cut_assets.py cast-sheet.png video/assets/cast  4
    python3 tools/cut_assets.py props-sheet.png video/assets/props 6

The sheets are drawn on one flat cream ground, so the ground is keyed out by
colour distance and each figure is found by looking for empty columns.
"""
import os, sys
from PIL import Image

def cut(path, out_prefix, names, tol=26):
    im = Image.open(path).convert("RGB")
    w, h = im.size
    px = im.load()
    # the ground colour is whatever fills the four corners
    bg = px[2, 2]
    mask = Image.new("L", (w, h), 0)
    m = mask.load()
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            if abs(r - bg[0]) + abs(g - bg[1]) + abs(b - bg[2]) > tol:
                m[x, y] = 255
    # column occupancy -> figure boundaries
    cols = [0] * w
    mp = mask.load()
    for x in range(w):
        c = 0
        for y in range(0, h, 2):
            if mp[x, y]:
                c += 1
        cols[x] = c
    groups, run = [], None
    for x in range(w):
        if cols[x] > 2:
            if run is None:
                run = x
        else:
            if run is not None:
                if x - run > 40:
                    groups.append((run, x))
                run = None
    if run is not None:
        groups.append((run, w))
    # a wide group is usually two objects that almost touch: split it at its thinnest column
    if len(groups) < len(names):
        wide = max(groups, key=lambda g: g[1] - g[0])
        x0, x1 = wide
        mid = min(range(x0 + 30, x1 - 30), key=lambda x: cols[x])
        groups = sorted([g for g in groups if g != wide] + [(x0, mid), (mid, x1)])
    if len(groups) != len(names):
        print("found %d figures, expected %d" % (len(groups), len(names)))
    os.makedirs(os.path.dirname(out_prefix), exist_ok=True)
    for (name, (x0, x1)) in zip(names, groups):
        sub = mask.crop((x0, 0, x1, h))
        bbox = sub.getbbox()
        if not bbox:
            continue
        y0, y1 = bbox[1], bbox[3]
        rgba = im.crop((x0, y0, x1, y1)).convert("RGBA")
        alpha = sub.crop((0, y0, x1 - x0, y1))
        # feather one pixel so the cut edge does not halo on a light ground
        alpha = alpha.filter(__import__("PIL.ImageFilter", fromlist=["ImageFilter"]).GaussianBlur(0.6))
        rgba.putalpha(alpha)
        out = "%s-%s.png" % (out_prefix, name)
        rgba.save(out)
        print(out, rgba.size)

if __name__ == "__main__":
    sheet, prefix, names = sys.argv[1], sys.argv[2], sys.argv[3].split(",")
    cut(sheet, prefix, names)
