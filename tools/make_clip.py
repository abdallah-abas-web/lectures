#!/usr/bin/env python3
"""Render a lesson clip: a light paper canvas, the cast, and movement that follows the voice.

    python3 tools/make_clip.py script.json out.mp4              # whole clip
    python3 tools/make_clip.py script.json out.mp4 --seg 3      # one segment only

script.json:
  {"title": "...", "footer": "...", "segments": [
     {"wav": "seg1.wav", "example_wav": "ex1.wav", "kicker": "...",
      "lines": ["..."], "hl": ["كلمة"],
      "example": {"label": "المثال", "items": ["...", "..."]},
      "scene": [{"a": "cast-man-young", "h": 344}]}]}

Every movement is tied to the narration: a line lands when its slice of the
voice starts, the example card lands with the spoken example, the cast enters on
the first line, holds with a small idle, and leaves with the segment.
"""
import json, math, os, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFont

W, H = 1920, 1080
FPS = 30

INK = (57, 53, 54)
MUTED = (120, 112, 108)
GOLD = (189, 157, 96)
GOLD_SOFT = (225, 176, 118)
PAPER = (250, 247, 240)
CARD = (245, 237, 220)
PILL = (250, 243, 229)
LINE = (228, 222, 210)

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, "fonts", "Cairo.ttf")
ASSETS = os.path.join(HERE, "..", "video", "assets")
ALPHAS = [0, 0.12, 0.25, 0.38, 0.5, 0.65, 0.8, 1.0]


def font(size):
    return ImageFont.truetype(FONT, size)


def wrap(draw, text, fnt, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if draw.textlength(trial, font=fnt, direction="rtl", language="ar") <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def ease(t):
    """ease-out cubic: fast start, soft landing"""
    t = min(1.0, max(0.0, t))
    return 1 - (1 - t) ** 3


def step(alpha):
    return ALPHAS[min(len(ALPHAS) - 1, max(0, int(round(alpha * (len(ALPHAS) - 1)))))]


def faded(layer, a):
    """one alpha step of a layer, cached by the caller"""
    if a >= 1.0:
        return layer
    r, g, b, al = layer.split()
    al = al.point(lambda v: int(v * a))
    return Image.merge("RGBA", (r, g, b, al))


class Layer:
    """a pasted image with a few cached alpha steps"""

    def __init__(self, img, steps=(1.0,)):
        self.img = img
        self.cache = {}
        for a in steps:
            self.cache[step(a)] = faded(img, step(a))

    def at(self, alpha):
        return self.cache.get(step(alpha)) or faded(self.img, step(alpha))


def text_layer(text, fnt, fill, max_w=None):
    d = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    rows = wrap(d, text, fnt, max_w) if max_w else [text]
    wid = int(max(d.textlength(r, font=fnt, direction="rtl", language="ar") for r in rows)) + 8
    lh = int(fnt.size * 1.55)
    img = Image.new("RGBA", (wid + 12, lh * len(rows) + 12), (0, 0, 0, 0))
    dd = ImageDraw.Draw(img)
    for i, r in enumerate(rows):
        dd.text((img.width - 6, 4 + i * lh), r, font=fnt, fill=fill,
                anchor="ra", direction="rtl", language="ar")
    return img


def asset_layer(name, h):
    p = Image.open(os.path.join(ASSETS, name + ".png")).convert("RGBA")
    w = round(p.width * h / p.height)
    return p.resize((w, int(h)), Image.LANCZOS)


def tilts(img, degs=(-4, -2, 2, 4)):
    return {d: img.rotate(d, resample=Image.BICUBIC, expand=True) for d in degs}


def paper_canvas(footer, pattern):
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([36, 36, W - 36, H - 36], radius=24, outline=LINE, width=2)
    d.text((W - 100, 76), "أكاديمية رؤية القانون", font=font(30), fill=GOLD,
           anchor="ra", direction="rtl", language="ar")
    d.line([(W - 100 - 210, 134), (W - 100, 134)], fill=GOLD_SOFT, width=3)
    if footer:
        d.text((90, H - 96), footer, font=font(26), fill=MUTED, anchor="la",
               direction="rtl", language="ar")
    return img


def make_pattern():
    """a fine gold lattice, low opacity, on its own tile that drifts"""
    tw, th = 160, 160
    t = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    d = ImageDraw.Draw(t)
    for i in range(-th, tw + th, 40):
        d.line([(i, 0), (i + th, th)], fill=GOLD + (16,), width=1)
        d.line([(i, th), (i + th, 0)], fill=GOLD + (16,), width=1)
    big = Image.new("RGBA", (W + 320, H + 320), (0, 0, 0, 0))
    for x in range(0, big.width, tw):
        for y in range(0, big.height, th):
            big.paste(t, (x, y), t)
    return big


def example_geometry(d, items, label, col0, col1, top, tsz=46):
    pad, gap, pillh = 44, 20, 92
    widths = [round(d.textlength(t, font=font(tsz), direction="rtl", language="ar")) + 48 for t in items]
    row = sum(widths) + gap * (len(items) - 1)
    cardw = row + pad * 2
    if cardw > col1 - col0:
        raise SystemExit("example set does not fit the column at %dpx: %s" % (tsz, items))
    cx = (col0 + col1) // 2
    x0 = cx - cardw // 2
    label_h, gap1, gap2 = 40, 18, 24
    cardh = pad + label_h + gap1 + gap2 + pillh + pad
    return dict(x0=x0, w=cardw, h=cardh, pad=pad, gap=gap, pillh=pillh, widths=widths,
                cx=cx, top=top, ry=top + pad + label_h + gap1, ptop=top + pad + label_h + gap1 + gap2,
                label=label, items=items, tsz=tsz)


def draw_card(geo):
    img = Image.new("RGBA", (geo["w"] + 8, geo["h"] + 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([4, 4, 4 + geo["w"], 4 + geo["h"]], radius=20, fill=CARD, outline=GOLD_SOFT, width=2)
    d.text((4 + geo["w"] // 2, 4 + geo["pad"]), geo["label"], font=font(30), fill=GOLD,
           anchor="ma", direction="rtl", language="ar")
    d.line([(4 + geo["pad"], 4 + geo["ry"] - geo["top"]), (4 + geo["w"] - geo["pad"], 4 + geo["ry"] - geo["top"])],
           fill=GOLD_SOFT, width=2)
    return img


def draw_pill(text, w, h, tsz=46):
    img = Image.new("RGBA", (w + 6, h + 6), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([3, 3, 3 + w, 3 + h], radius=h // 2, fill=PILL, outline=GOLD_SOFT, width=2)
    d.text((3 + w // 2, 3 + h // 2), text, font=font(tsz), fill=INK, anchor="mm",
           direction="rtl", language="ar")
    return img


def draw_chain(d, items, col0, col1, top, t, t0, box_h=104):
    """boxes that pop in sequence, arrows that draw themselves between them"""
    gap = 44
    n = len(items)
    room = col1 - col0
    tsz = 40
    for cand in (40, 36, 32, 28):
        fnt = font(cand)
        widths = [round(d.textlength(i, font=fnt, direction="rtl", language="ar")) + 48 for i in items]
        if sum(widths) + gap * (n - 1) <= room:
            tsz = cand
            break
    fnt = font(tsz)
    widths = [round(d.textlength(i, font=fnt, direction="rtl", language="ar")) + 48 for i in items]
    total = sum(widths) + gap * (n - 1)
    x = (col0 + col1) // 2 + total // 2
    for k, (it, w) in enumerate(zip(items, widths)):
        appear = t0 + k * 0.45
        a = ease((t - appear) / 0.4)
        if a > 0:
            lift = int(16 * (1 - a))
            box = [x - w, top + lift, x, top + box_h + lift]
            d.rounded_rectangle(box, radius=18, fill=CARD, outline=GOLD_SOFT, width=2)
            d.text(((box[0] + box[2]) // 2, (box[1] + box[3]) // 2), it, font=fnt, fill=INK,
                   anchor="mm", direction="rtl", language="ar")
            if k:
                # the arrow sits in the gap to this box's right, and draws toward the flow
                aw = ease((t - appear + 0.25) / 0.35)
                if aw > 0:
                    xr = x + gap - 8
                    xl = x + 8
                    xe = xr + (xl - xr) * aw
                    mid = top + box_h // 2 + lift
                    d.line([(xr, mid), (xe, mid)], fill=GOLD, width=4)
                    if aw > 0.85:
                        d.polygon([(xe, mid), (xe + 13, mid - 8), (xe + 13, mid + 8)], fill=GOLD)
        x -= w + gap


def draw_stack(img, name, n, col0, col1, ground, t, t0, h=150, step=0.22):
    """coins that stack: one more each beat, each rising into place.

    Deliberately not a number: an Arabic-Indic zero reads as a stray dot at phone size.
    """
    base = asset_layer(name, h)
    gap = 14
    widths = [base.width for _ in range(n)]
    total = sum(widths) + gap * (n - 1)
    x = (col0 + col1) // 2 - total // 2
    for k in range(n):
        a = ease((t - t0 - k * step) / 0.3)
        if a > 0:
            rise = int(26 * (1 - a))
            lyr = base if a >= 1 else faded(base, a)
            img.paste(lyr, (int(x), int(ground - h - rise)), lyr)
        x += base.width + gap


class Segment:
    def __init__(self, seg, footer, talk, ex_len):
        self.seg = seg
        self.footer = footer
        self.talk = talk
        self.ex_len = ex_len
        self.total = talk + ex_len
        self.lines = seg.get("lines") or []
        self.hl = seg.get("hl") or []
        self.pattern = make_pattern()
        self.base = paper_canvas(footer, self.pattern)
        d = ImageDraw.Draw(self.base)
        self.scene = seg.get("scene") or []
        self.right = W - 100
        self.col0, self.col1 = (700, self.right) if self.scene else (90, self.right)
        self.line_layers = []
        self.line_times = []
        n = max(1, len(self.lines))
        for i, raw in enumerate(self.lines):
            self.line_layers.append(Layer(text_layer(raw, font(46 if self.scene else 54), INK,
                                                    self.col1 - self.col0)))
            self.line_times.append(self.talk * i / n)
        self.y0 = 300 if not seg.get("kicker") else 300
        self.geo = None
        if seg.get("example"):
            ex = seg["example"]
            self.geo = example_geometry(d, ex.get("items") or [], ex.get("label", "المثال"),
                                        self.col0, self.col1, 556)
            self.card = Layer(draw_card(self.geo), steps=[0.25, 0.5, 0.75, 1.0])
            self.pills = []
            px = self.geo["x0"] + self.geo["w"] - self.geo["pad"]
            for t, w in zip(self.geo["items"], self.geo["widths"]):
                self.pills.append((Layer(draw_pill(t, w, self.geo["pillh"]), steps=[0.25, 0.5, 0.75, 1.0]),
                                   px - w, self.geo["ptop"]))
                px -= w + self.geo["gap"]
        self.card_bottom = (self.geo["top"] + self.geo["h"]) if self.geo else 806
        self.nmap = lambda t: t
        self.gaps = []
        self.line_out = list(self.line_times)
        # the cast
        self.cast = []
        items = []
        for it in self.scene:
            img = asset_layer(it["a"], it.get("h", 320))
            items.append((it, img))
        widths = [im.width for _, im in items]
        gap = 18
        total = sum(widths) + gap * (max(0, len(items) - 1))
        room = (self.col0 - 40) - 120
        if total > room and items:
            k = (room - gap * (len(items) - 1)) / float(sum(widths))
            items = [(it, im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.LANCZOS))
                     for it, im in items]
            widths = [im.width for _, im in items]
        x = 120
        for (it, im), w in zip(items, widths):
            prop = it["a"].startswith("prop-")
            lyr = Layer(im, steps=[0.25, 0.5, 0.75, 1.0])
            self.cast.append(dict(layer=lyr, x=x, y=self.card_bottom - im.height, prop=prop,
                                  tilts=tilts(im) if prop else None))
            x += w + gap
        self.cast_end = x - gap

    def prepare(self):
        self.line_out = [self.nmap(t) for t in self.line_times]
        return self

    def frame(self, t):
        img = self.base.copy()
        # drifting lattice, a few pixels only
        dx = int(6 * math.sin(2 * math.pi * t / 14.0))
        dy = int(4 * math.sin(2 * math.pi * t / 19.0))
        img.paste(self.pattern.crop((160 + dx, 160 + dy, 160 + dx + W, 160 + dy + H)), (0, 0),
                  self.pattern.crop((160 + dx, 160 + dy, 160 + dx + W, 160 + dy + H)))
        d = ImageDraw.Draw(img)

        # cast: enter on the first line, hold with a small idle, leave with the segment
        appear = 0.25
        leave = max(appear + 0.4, self.total - 0.7)
        for i, c in enumerate(self.cast):
            a_in = ease((t - appear - i * 0.12) / 0.6)
            a_out = 1.0 if t < leave else ease((self.total - t) / 0.5)
            a = min(a_in, a_out)
            if a <= 0:
                continue
            bob = int(5 * math.sin(2 * math.pi * (t / 3.4) + i))
            slide = int(-56 * (1 - a_in))
            lyr = c["layer"]
            img_at = lyr.at(a)
            if c["prop"]:
                # a prop tilts while it holds, on its own slow beat
                deg = 4 * math.sin(2 * math.pi * (t / 5.2) + i)
                pick = min(c["tilts"], key=lambda k: abs(k - deg))
                tim = faded(c["tilts"][pick], step(a)) if step(a) < 1.0 else c["tilts"][pick]
                img.paste(tim, (c["x"] + slide - (tim.width - lyr.img.width) // 2,
                                c["y"] + bob - (tim.height - lyr.img.height) // 2), tim)
            else:
                img.paste(img_at, (c["x"] + slide, c["y"] + bob), img_at)
        if self.cast:
            d.line([(112, self.card_bottom + 4), (self.col0 - 60, self.card_bottom + 4)], fill=LINE, width=3)

        in_gap = any(g0 <= t <= g1 for g0, g1, _ in self.gaps)
        # lines land with the narration, from the right
        y = self.y0
        if self.seg.get("kicker"):
            d.text((self.right, 196), self.seg["kicker"], font=font(42), fill=GOLD,
                   anchor="ra", direction="rtl", language="ar")
        for i, lyr in enumerate(self.line_layers):
            a = ease((t - self.line_out[i]) / 0.45)
            # keyword sweep, under the words, in time with the word being said
            if a >= 0.99 and self.hl:
                for word in self.hl:
                    if word in self.lines[i]:
                        sw = ease((t - self.line_out[i] - 0.25) / 0.55)
                        if sw > 0:
                            box = self.word_box(self.lines[i], word, y)
                            if box:
                                x1, y1, x2, y2 = box
                                xa = x1 + (x2 - x1) * (1 - sw)
                                d.rounded_rectangle([xa, y1 + 8, x2, y2 - 8], radius=10,
                                                    fill=(246, 234, 210))
            if a > 0 and not in_gap:
                off = int(46 * (1 - a))
                im = lyr.at(a)
                img.paste(im, (self.right - im.width + 6 + off, y - 4), im)
            y += lyr.img.height - 12

        # devices: a chain of boxes, a counter
        if self.seg.get("chain"):
            ch = self.seg["chain"]
            draw_chain(d, ch.get("items") or [], self.col0, self.col1,
                       ch.get("top", 560), t, ch.get("at", 0.5))
        if self.seg.get("stack"):
            st = self.seg["stack"]
            draw_stack(img, st.get("a", "prop-coin"), int(st.get("n", 5)),
                       self.col0, self.col1, self.card_bottom, t, st.get("at", 0.5),
                       h=st.get("h", 150))

        # the example card and its chips, landing with the spoken example
        if self.geo:
            t0 = self.talk + 0.15
            a = ease((t - t0) / 0.5)
            if a > 0:
                off = int(26 * (1 - a))
                im = self.card.at(a)
                img.paste(im, (self.geo["x0"] - 4, self.geo["top"] - 4 + off), im)
            for k, (lyr, px, py) in enumerate(self.pills):
                ap = ease((t - t0 - 0.18 - k * 0.1) / 0.35)
                if ap > 0:
                    im = lyr.at(ap)
                    img.paste(im, (px - 3, py - 3 + int(12 * (1 - ap))), im)

        # his turn: the clip holds for the gap and the cue pulses quietly
        for g0, g1, term in self.gaps:
            if g0 <= t <= g1:
                cx = (self.col0 + self.col1) // 2
                cy = 480
                d.rounded_rectangle([cx - 330, cy - 62, cx + 330, cy + 62], radius=62,
                                    fill=CARD, outline=GOLD_SOFT, width=2)
                d.text((cx, cy - 12), "قولها بصوت عالي", font=font(40), fill=INK,
                       anchor="mm", direction="rtl", language="ar")
                if term:
                    d.text((cx, cy + 40), term, font=font(28), fill=GOLD,
                           anchor="mm", direction="rtl", language="ar")
                pulse = 0.5 + 0.5 * math.sin(2 * math.pi * (t - g0) / 1.4)
                r = int(7 + 6 * pulse)
                d.ellipse([cx - 190 - r, cy - r, cx - 190 + r, cy + r], fill=GOLD)

        # a thin gold progress line along the bottom edge
        pw = int((W - 72) * min(1.0, t / max(0.1, self.total)))
        d.rounded_rectangle([36, H - 44, 36 + max(8, pw), H - 40], radius=2, fill=GOLD)
        return img

    def word_box(self, line, word, y):
        fnt = font(46 if self.scene else 54)
        d = ImageDraw.Draw(self.base)
        total = d.textlength(line, font=fnt, direction="rtl", language="ar")
        idx = line.find(word)
        if idx < 0:
            return None
        before = line[:idx]
        x_right = self.right - d.textlength(before, font=fnt, direction="rtl", language="ar")
        w = d.textlength(word, font=fnt, direction="rtl", language="ar")
        return (int(x_right - w), int(y), int(x_right), int(y + fnt.size * 1.5))


def dur(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "default=nw=1:nk=1", path], capture_output=True, text=True)
    return float(out.stdout.strip() or 0)


def build_audio(seg, i, tmp):
    wav = seg["wav"]
    ex_wav = seg.get("example_wav")
    if ex_wav:
        joined = os.path.join(tmp, "a%02d.wav" % i)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-i", ex_wav,
                        "-filter_complex",
                        "[0:a]aresample=48000[a];[1:a]aresample=48000[b];"
                        "[a]apad=pad_dur=0.35[a2];[a2][b]concat=n=2:v=0:a=1[out]",
                        "-map", "[out]", joined], check=True)
        return joined
    return wav



def dur(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "default=nw=1:nk=1", path], capture_output=True, text=True)
    return float(out.stdout.strip() or 0)


def build_audio(seg, i, tmp):
    wav = seg["wav"]
    ex_wav = seg.get("example_wav")
    if ex_wav:
        joined = os.path.join(tmp, "a%02d.wav" % i)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-i", ex_wav,
                        "-filter_complex",
                        "[0:a]aresample=48000[a];[1:a]aresample=48000[b];"
                        "[a]apad=pad_dur=0.35[a2];[a2][b]concat=n=2:v=0:a=1[out]",
                        "-map", "[out]", joined], check=True)
        return joined
    return wav



PROMPT = {
    "ده مهم": "/downloads/speech-20261212-050516-af44678b.wav",
    "احفظ دي": "/downloads/speech-20261212-050518-c97be017.wav",
    "قول ورايا": "/downloads/speech-20261212-050519-fa8bea8e.wav",
}
PAD = 0.28  # silence on both sides of every prompt clip


def splice(seg, i, tmp):
    """narration with the marked beats spliced in, and a map from narration time to clip time"""
    beats = seg.get("beats") or []
    total = dur(seg["wav"])
    if not beats:
        return seg["wav"], (lambda t: t), []
    plan = []
    prev = 0.0
    for b in beats:
        at = max(0.0, min(total, b["at"] * total))
        if at > prev:
            plan.append(("narr", prev, at, None))
        clip = b.get("clip") or PROMPT.get(b["say"])
        if clip:
            plan.append(("sil", 0, PAD, None))
            plan.append(("prompt", 0, dur(clip), clip))
            plan.append(("sil", 0, PAD, None))
        gaps = []
        if b.get("gap"):
            g0 = sum(p[2] - p[1] for p in plan)
            plan.append(("gap", 0, float(b["gap"]), None))
            gaps.append((g0, g0 + float(b["gap"]), b.get("term", "")))
        prev = at
    if prev < total:
        plan.append(("narr", prev, total, None))

    # ffmpeg: one graph, prompts as extra inputs, everything concatenated in order
    # every source clip to the same loudness first, so narration and prompts sit level
    def normalise(src):
        out = os.path.join(tmp, "n_" + os.path.basename(src))
        if not os.path.exists(out):
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src,
                            "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "48000",
                            "-ac", "1", out], check=True)
        return out

    seg["wav"] = normalise(seg["wav"])
    for b in beats:
        if b.get("clip") or PROMPT.get(b["say"]):
            pass
    inputs = ["-i", seg["wav"]]
    idx = {}
    for k, (kind, a, b, clip) in enumerate(plan):
        if kind == "prompt" and clip not in idx:
            idx[clip] = len(inputs) // 2
            inputs += ["-i", normalise(clip)]
    parts = []
    for k, (kind, a, b, clip) in enumerate(plan):
        lbl = "p%d" % k
        if kind == "narr":
            parts.append("[0:a]atrim=start=%.3f:end=%.3f,asetpts=N/SR/TB,aresample=48000[%s]" % (a, b, lbl))
        elif kind == "prompt":
            parts.append("[%d:a]aresample=48000[%s]" % (idx[clip], lbl))
        else:
            parts.append("anullsrc=r=48000:cl=mono,atrim=0:%.3f[%s]" % (b, lbl))
    if len(plan) == 1:
        graph = ";".join(parts).replace("[p0]", "[out]")
    else:
        chain = []
        prev = "p0"
        for k in range(1, len(plan)):
            outl = "x%d" % k if k < len(plan) - 1 else "out"
            chain.append("[%s][p%d]acrossfade=d=0.05:c1=tri:c2=tri[%s]" % (prev, k, outl))
            prev = outl
        graph = ";".join(parts) + ";" + ";".join(chain)
    out = os.path.join(tmp, "sp%02d.wav" % i)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error"] + inputs +
                   ["-filter_complex", graph, "-map", "[out]", out], check=True)

    # narration time -> clip time
    marks = []
    t_out = 0.0
    for kind, a, b, clip in plan:
        marks.append((t_out, kind, a, b))
        t_out += (b - a)
    narr_marks = [(m[0], m[2]) for m in marks if m[1] == "narr"]

    def nmap(t):
        for start_out, start_narr in narr_marks:
            pass
        best = 0.0
        for start_out, start_narr in narr_marks:
            if t >= start_narr:
                best = start_out + (t - start_narr)
        return best

    return out, nmap, gaps


def render_segment(seg, footer, i, out_mp4, tmp):
    wav, nmap, gaps = build_audio(seg, i, tmp), (lambda t: t), []
    ex_len = dur(seg["example_wav"]) if seg.get("example_wav") else 0.0
    total_audio = dur(wav)
    talk = max(0.5, total_audio - ex_len)
    s = Segment(seg, footer, talk, ex_len)
    s.nmap = nmap
    n = max(1, int(round(s.total * FPS)))
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-", "-i", wav,
           "-af", "apad=pad_dur=0.45,aresample=48000",
           "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-profile:v", "high",
           "-g", "50", "-keyint_min", "50", "-sc_threshold", "0", "-pix_fmt", "yuv420p",
           "-movflags", "+faststart",
           "-c:a", "aac", "-b:a", "160k", "-shortest", out_mp4]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for k in range(n):
        p.stdin.write(s.frame(k / float(FPS)).tobytes())
    p.stdin.close()
    p.wait()
    return out_mp4


def main():
    script = json.load(open(sys.argv[1], encoding="utf-8"))
    out = sys.argv[2]
    only = None
    if "--seg" in sys.argv:
        only = int(sys.argv[sys.argv.index("--seg") + 1])
    tmp = tempfile.mkdtemp(prefix="clip-")
    footer = script.get("footer", script.get("title", ""))
    segs = script["segments"]
    parts = []
    for i, seg in enumerate(segs, 1):
        if only is not None and i != only:
            continue
        part = os.path.join(tmp, "p%02d.mp4" % i)
        render_segment(seg, footer, i, part, tmp)
        parts.append(part)
        print("segment %d -> %s (%.1fs)" % (i, part, dur(part)), flush=True)
    if len(parts) == 1:
        subprocess.run(["cp", parts[0], out], check=True)
        print("wrote", out, "%.1fs" % dur(out))
        return
    listing = os.path.join(tmp, "list.txt")
    with open(listing, "w") as fh:
        for p in parts:
            fh.write("file '%s'\n" % p)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                    "-i", listing, "-c", "copy", out], check=True)
    print("wrote", out, "%.1fs" % dur(out))


if __name__ == "__main__":
    main()
