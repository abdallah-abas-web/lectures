#!/usr/bin/env python3
"""Render a lesson clip: one slide per segment, timed to that segment's narration.

    python3 tools/make_clip.py script.json out.mp4

script.json:
  {"title": "...", "segments": [{"wav": "seg1.wav", "kicker": "...", "lines": ["...", "..."]}]}

Each segment's slide lasts its wav duration plus a short tail, so the picture
follows the voice instead of a fixed clock.
"""
import json, os, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFont

W, H = 1920, 1080
INK = (247, 243, 236)
MUTED = (176, 166, 152)
GOLD = (189, 157, 96)
GOLD_SOFT = (225, 176, 118)
BG = (26, 23, 21)
CARD = (36, 31, 27)
FONT = os.path.join(os.path.dirname(__file__), "fonts", "Cairo.ttf")


def ar(text):
    # PIL shapes Arabic itself through raqm; reshaping here would double it.
    return text


def font(size, weight="Regular"):
    # Cairo ships as a single variable file; PIL picks the default instance.
    return ImageFont.truetype(FONT, size)


def wrap(draw, text, fnt, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if draw.textlength(ar(trial), font=fnt, direction="rtl", language="ar") <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def slide(seg, out_png, footer, upto=None, show_example=False):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    # frame line
    d.rounded_rectangle([40, 40, W - 40, H - 40], radius=26, outline=(58, 50, 42), width=2)
    # academy name
    f_small = font(30)
    d.text((W - 90, 84), "أكاديمية رؤية القانون", font=f_small, fill=GOLD, anchor="ra", direction="rtl", language="ar")
    d.line([(W - 90 - 220, 140), (W - 90, 140)], fill=(96, 80, 55), width=2)
    # kicker
    y = 250
    if seg.get("kicker"):
        f_k = font(38)
        d.text((W - 90, y), seg["kicker"], font=f_k, fill=GOLD_SOFT, anchor="ra", direction="rtl", language="ar")
        y += 90
    # lines, built in one at a time
    f_big = font(74)
    lines = seg.get("lines") or []
    if upto is not None:
        lines = lines[:upto]
    for raw in lines:
        for line in wrap(d, raw, f_big, W - 260):
            d.text((W - 90, y), line, font=f_big, fill=INK, anchor="ra", direction="rtl", language="ar")
            y += 104
    # the concrete example, as its own strip
    if show_example and seg.get("example"):
        ex = seg["example"]
        f_lab = font(28)
        f_ex = font(42)
        box_top = H - 250
        d.rounded_rectangle([W - 1500, box_top, W - 90, box_top + 120], radius=18,
                            fill=CARD, outline=(74, 62, 48), width=2)
        d.text((W - 120, box_top + 18), ex.get("label", "مثال"), font=f_lab, fill=GOLD_SOFT,
               anchor="ra", direction="rtl", language="ar")
        d.text((W - 120, box_top + 58), "   •   ".join(ex.get("items") or []), font=f_ex,
               fill=INK, anchor="ra", direction="rtl", language="ar")
    # footer
    f_foot = font(26)
    d.text((90, H - 96), footer, font=f_foot, fill=MUTED, anchor="la", direction="rtl", language="ar")
    img.save(out_png)


def dur(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "default=nw=1:nk=1", path], capture_output=True, text=True)
    return float(out.stdout.strip() or 0)


def main():
    script = json.load(open(sys.argv[1], encoding="utf-8"))
    out = sys.argv[2]
    tmp = tempfile.mkdtemp(prefix="clip-")
    parts = []
    for i, seg in enumerate(script["segments"], 1):
        wav = seg["wav"]
        ex_wav = seg.get("example_wav")
        if ex_wav:
            # narration, a short breath, then the spoken example: the example state
            # holds the screen for exactly as long as that line takes
            joined = os.path.join(tmp, "a%02d.wav" % i)
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-i", ex_wav,
                            "-filter_complex",
                            "[0:a]aresample=48000[a];[1:a]aresample=48000[b];"
                            "[a]apad=pad_dur=0.35[a2];[a2][b]concat=n=2:v=0:a=1[out]",
                            "-map", "[out]", joined], check=True)
            wav = joined
        audio = dur(wav)
        ex_len = dur(ex_wav) if ex_wav else 0.0
        talk = max(0.4, audio - ex_len)
        lines = seg.get("lines") or []
        states = max(1, len(lines))
        # each bullet gets its own slice of the narration, so the page fills as he speaks
        slice_len = talk / states
        frames = []
        for k in range(1, states + 1):
            png = os.path.join(tmp, "s%02d_%02d.png" % (i, k))
            slide(seg, png, script.get("footer", script.get("title", "")),
                  upto=k, show_example=(k == states and not ex_wav))
            frames.append(png)
        if ex_wav:
            png = os.path.join(tmp, "s%02d_ex.png" % i)
            slide(seg, png, script.get("footer", script.get("title", "")),
                  upto=states, show_example=True)
            frames.append(png)
        sil = os.path.join(tmp, "v%02d.mp4" % i)
        state_parts = []
        for k, png in enumerate(frames):
            if ex_wav and k == len(frames) - 1:
                ln = ex_len
            else:
                ln = slice_len
            st = os.path.join(tmp, "st%02d_%02d.mp4" % (i, k))
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", png,
                            "-t", "%.3f" % max(0.08, ln),
                            "-c:v", "libx264", "-preset", "veryfast", "-tune", "stillimage",
                            "-pix_fmt", "yuv420p", "-r", "25", st], check=True)
            state_parts.append(st)
        slist = os.path.join(tmp, "sl%02d.txt" % i)
        with open(slist, "w") as fh:
            for st in state_parts:
                fh.write("file '%s'\n" % st)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                        "-i", slist, "-c", "copy", sil], check=True)
        part = os.path.join(tmp, "p%02d.mp4" % i)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", sil, "-i", wav,
                        "-af", "apad=pad_dur=0.45,aresample=48000",
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", part],
                       check=True)
        parts.append(part)
    listing = os.path.join(tmp, "list.txt")
    with open(listing, "w") as fh:
        for p in parts:
            fh.write("file '%s'\n" % p)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                    "-i", listing, "-c", "copy", out], check=True)
    print("wrote", out, "%.1fs" % dur(out))


if __name__ == "__main__":
    main()
