#!/usr/bin/env python3
"""Build the study site from the per-course data files.

Content lives in data/courses.json and data/<slug>/{course.json,units/*.json}.
Adding a lecture means adding a folder plus one entry, then running this script.

  python3 build.py                     # build the site into the repo root
  python3 build.py --preview u01 --out preview
"""
import argparse
import html
import json
import os, re
import shutil

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, "data")
OUT = ROOT
AR = "٠١٢٣٤٥٦٧٨٩"
PER_Q = 10
BONUS = 20
SITE = "أكاديمية رؤية القانون"
CHANNEL = "https://whatsapp.com/channel/0029VbBq4RVHrDZmJaTYKY0z"


def ar(n):
    return "".join(AR[int(c)] if c.isdigit() else c for c in str(n))


def esc(t):
    return html.escape(str(t), quote=True)


ONES_M = ["", "واحد", "اثنان", "ثلاثة", "أربعة", "خمسة", "ستة", "سبعة", "ثمانية", "تسعة"]
ONES_F = ["", "واحدة", "اثنتان", "ثلاث", "أربع", "خمس", "ست", "سبع", "ثمان", "تسع"]
TEEN_M = ["عشرة", "أحد عشر", "اثنا عشر", "ثلاثة عشر", "أربعة عشر", "خمسة عشر",
          "ستة عشر", "سبعة عشر", "ثمانية عشر", "تسعة عشر"]
TEEN_F = ["عشر", "إحدى عشرة", "اثنتا عشرة", "ثلاث عشرة", "أربع عشرة", "خمس عشرة",
          "ست عشرة", "سبع عشرة", "ثماني عشرة", "تسع عشرة"]
TENS = {2: ("عشرون", "عشرين"), 3: ("ثلاثون", "ثلاثين"), 4: ("أربعون", "أربعين"),
        5: ("خمسون", "خمسين"), 6: ("ستون", "ستين"), 7: ("سبعون", "سبعين"),
        8: ("ثمانون", "ثمانين"), 9: ("تسعون", "تسعين")}
HUND = {1: "مئة", 2: "مئتان", 3: "ثلاثمئة", 4: "أربعمئة", 5: "خمسمئة",
        6: "ستمئة", 7: "سبعمئة", 8: "ثمانمئة", 9: "تسعمئة"}
ORD_M = ["", "الأول", "الثاني", "الثالث", "الرابع", "الخامس", "السادس", "السابع",
         "الثامن", "التاسع", "العاشر", "الحادي عشر", "الثاني عشر"]
ORD_F = ["", "الأولى", "الثانية", "الثالثة", "الرابعة", "الخامسة", "السادسة",
         "السابعة", "الثامنة", "التاسعة", "العاشرة", "الحادية عشرة", "الثانية عشرة"]


def w(n, feminine=False, genitive=False):
    """A count written in words, so no digit is ever read as a dot."""
    n = int(n)
    if n < 0:
        return ar(n)
    if n == 0:
        return "صفر"
    if n > 9999:
        return ar(n)
    if n < 10000 and n >= 1000:
        q, r = divmod(n, 1000)
        if q == 1:
            head = "ألف"
        elif q == 2:
            head = "ألفان"
        elif q <= 10:
            head = (ONES_F if feminine else ONES_M)[q] + " آلاف"
        else:
            head = w(q) + " ألف"
        return head if not r else head + " و" + w(r, feminine, genitive)
    if n >= 100:
        q, r = divmod(n, 100)
        head = HUND[q]
        if q == 2 and genitive:
            head = "مئتين"
        return head if not r else head + " و" + w(r, feminine, genitive)
    if n >= 20:
        q, r = divmod(n, 10)
        head = TENS[q][1 if genitive else 0]
        return head if not r else w(r, feminine, genitive) + " و" + head
    if n >= 11:
        return (TEEN_F if feminine else TEEN_M)[n - 10]
    if n == 10:
        return "عشر" if feminine else "عشرة"
    if n == 2 and genitive:
        return "اثنتين" if feminine else "اثنين"
    return (ONES_F if feminine else ONES_M)[n]


def ordw(n, feminine=False):
    """An ordinal written in words: الأول، الثانية، الحادية عشرة."""
    n = int(n)
    if 1 <= n < len(ORD_M):
        return (ORD_F if feminine else ORD_M)[n]
    return w(n, feminine)


NUM_M = {3: "ثلاثة", 4: "أربعة", 5: "خمسة", 6: "ستة", 7: "سبعة", 8: "ثمانية",
         9: "تسعة", 10: "عشرة", 20: "عشرون"}
NUM_F = {3: "ثلاث", 4: "أربع", 5: "خمس", 6: "ست", 7: "سبع", 8: "ثمان", 9: "تسع",
         10: "عشر", 20: "عشرون"}


def num(n, feminine=False):
    """Counts read as words: a trailing Arabic-Indic zero is easy to misread."""
    return w(n, feminine)


def plural_points(n):
    if n == 1:
        return "نقطة واحدة"
    if n == 2:
        return "نقطتان"
    if 3 <= n <= 10:
        return num(n, True) + " نقاط"
    return num(n) + " نقطة"


def plural_q(n):
    if n == 1:
        return "سؤال واحد"
    if n == 2:
        return "سؤالان"
    if 3 <= n <= 10:
        return num(n) + " أسئلة"
    return num(n) + " سؤالا"


HEAD = """<!doctype html>
<html lang="ar" dir="rtl" data-course="{course}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta name="theme-color" content="#393536">
<link rel="icon" href="{p}assets/brand/logo.svg" type="image/svg+xml">
<link rel="stylesheet" href="{p}assets/fonts.css?v={v_fonts}">
<link rel="stylesheet" href="{p}assets/style.css?v={v_css}">
<script>
try {{ var t = localStorage.getItem('theme'); if (t) document.documentElement.setAttribute('data-theme', t); }} catch (e) {{}}
</script>
</head>
<body>
<div class="wrap">
"""

TOP = """<header class="top">
<a class="brand" href="{brand_home}"><img class="brand-mark" src="{p}assets/brand/logo.svg" alt=""><span class="brand-name">{site}</span></a>
<div class="menu-wrap">
<button class="menu-btn" id="menu-btn" type="button" aria-expanded="false" aria-controls="menu"><span class="menu-bars" aria-hidden="true"></span>القائمة</button>
<div class="menu" id="menu" hidden aria-labelledby="menu-title">
<p class="menu-title" id="menu-title">الإعدادات</p>
<a class="menu-item menu-invite" href="{channel}" target="_blank" rel="noopener">
<span class="mi-icon" aria-hidden="true"><svg viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 5.5h16v11H9l-5 4z"/></svg></span>
<span class="mi-t">انضم إلى قناة الواتساب</span>
<span class="mi-go" aria-hidden="true"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M15 5l-7 7 7 7"/></svg></span>
</a>
<button class="menu-item" id="theme" type="button" aria-pressed="false">
<span class="mi-icon" aria-hidden="true"><svg viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M20 14.5A8 8 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5z"/></svg></span>
<span class="mi-t">الوضع الداكن</span>
<span class="switch" aria-hidden="true"><i></i></span>
</button>
<button class="menu-item" id="sound" type="button" aria-pressed="true">
<span class="mi-icon" aria-hidden="true"><svg viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 9v6h4l5 4V5L8 9z"/><path d="M16.5 8.5a5 5 0 0 1 0 7"/></svg></span>
<span class="mi-t">أصوات اللمس</span>
<span class="switch" aria-hidden="true"><i></i></span>
</button>
<button class="menu-item" id="back" type="button" data-up="{home}">
<span class="mi-icon" aria-hidden="true"><svg viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M9 5l7 7-7 7"/></svg></span>
<span class="mi-t">رجوع للخلف</span>
</button>
<div class="menu-sep" aria-hidden="true"></div>
<button class="menu-item reset" id="reset" type="button">
<span class="mi-icon" aria-hidden="true"><svg viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 10a8 8 0 1 1 2 7"/><path d="M4 5v5h5"/></svg></span>
<span class="mi-t">إعادة ضبط التقدم</span>
</button>
</div>
</div>
</header>
"""

FOOT = """</div>
<script src="{p}assets/app.js?v={v_js}"></script>
</body>
</html>
"""



def asset_versions():
    import hashlib
    out = {}
    for key, rel in (("v_css", "assets/style.css"), ("v_js", "assets/app.js"), ("v_fonts", "assets/fonts.css")):
        with open(os.path.join(ROOT, rel), "rb") as fh:
            out[key] = hashlib.md5(fh.read()).hexdigest()[:8]
    return out


def page(path, title, desc, body, prefix, home, home_label, note=None):
    full_title = title if title == SITE else "%s | %s" % (title, SITE)
    course = os.path.relpath(os.path.dirname(path), ROOT).replace(os.sep, "/")
    if course in (".", ""):
        course = "root"
    out = HEAD.format(title=esc(full_title), desc=esc(desc), p=prefix, course=esc(course),
                      **asset_versions())
    if note:
        out += "<!-- %s -->\n" % note
    if home:
        out += TOP.format(home=home, home_label=home_label, p=prefix,
                          brand_home=prefix + "index.html", site=esc(SITE),
                          channel=CHANNEL)
    out += body
    out += FOOT.format(p=prefix, **asset_versions())
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(out)


def video_block(unit, prefix, vprefix=None):
    vprefix = prefix if vprefix is None else vprefix
    v = unit.get("video") or {}
    src = v.get("file") or ("video/p%s.mp4" % v.get("part", 1))
    start = float(v.get("start") or 0)
    end = float(v.get("end") or 0)
    poster = vprefix + "video/posters/%s.jpg" % unit["id"]
    if v.get("missing") or not os.path.exists(os.path.join(ROOT, src)):
        return ('<section class="player"><div class="frame16 soon-frame">'
                '<p>الفيديو قيد الإعداد</p>'
                '<p class="soon-note">الشرح المسموع لهذا الدرس لم يسجل بعد، والمراجعة المكتوبة جاهزة تحت.</p>'
                '</div></section>')
    poster_attr = ""
    if v.get("poster"):
        poster_src = vprefix + v["poster"]
        if os.path.exists(os.path.join(ROOT, v["poster"])):
            poster_src += "?v=%d" % int(os.path.getmtime(os.path.join(ROOT, v["poster"])))
        poster_attr = ' poster="%s"' % poster_src
    elif os.path.exists(os.path.join(ROOT, "video", "posters", unit["id"] + ".jpg")) and not v.get("org_poster_skip"):
        poster_attr = ' poster="%s"' % poster
    ver = "?v=%d" % int(os.path.getmtime(os.path.join(ROOT, src)))
    return (
        '<section class="player">'
        '<div class="frame16">'
        '<video id="video" controls playsinline preload="metadata" src="%s%s" data-start="%.2f" data-end="%.2f"%s></video>'
        "</div>"
        '<div class="playerbar">'
        '<button class="btn ghost" id="replay" type="button">أعد المشاهدة</button>'
        '<span class="watched" id="watched">لم تشاهد بعد</span>'
        "</div></section>"
        % (vprefix, src + ver, start, end, poster_attr)
    )


def with_terms(text, terms, counts=None):
    out = esc(text)
    counts = counts if counts is not None else {}
    used = set()
    pos = 0
    while True:
        best = None
        for i, t in enumerate(terms):
            if i in used or counts.get(i, 0) >= 2:
                continue
            term = esc(t.get("match") or t["t"])
            idx = out.find(term, pos)
            if idx != -1 and (best is None or idx < best[0]):
                best = (idx, i, term)
        if not best:
            break
        idx, i, term = best
        rep = ('<button class="term" type="button" aria-expanded="false">%s'
               '<span class="meaning" hidden>%s</span></button>' % (term, esc(terms[i]["m"])))
        out = out[:idx] + rep + out[idx + len(term):]
        used.add(i)
        counts[i] = counts.get(i, 0) + 1
        pos = idx + len(rep)
    return out


MARK = re.compile(r"\[\[([rb]):(.+?)\]\]", re.S)


def rich_blocks(text, terms, counts):
    """Step prose as full-width bands: a flagged passage becomes its own block so
    the tint runs the whole width of every line it wraps onto."""
    parts, pos = [], 0
    for m in MARK.finditer(text):
        if m.start() > pos:
            seg = text[pos:m.start()].strip()
            if seg:
                parts.append('<p>%s</p>' % with_terms(seg, terms, counts))
        cls = "imp-band imp-r" if m.group(1) == "r" else "imp-band imp-b"
        parts.append('<p class="%s">%s</p>' % (cls, esc(m.group(2).strip())))
        pos = m.end()
    tail = text[pos:].strip()
    if tail:
        parts.append('<p>%s</p>' % with_terms(tail, terms, counts))
    return '<div class="step-body">%s</div>' % "".join(parts)


def rich(text, terms, counts):
    """Render step prose: [[r:...]] marks a red (rule) passage, [[b:...]] a blue
    (definition) one, everything else runs through the term buttons."""
    # join neighbouring flags of the same colour into one continuous passage
    prev = None
    while prev != text:
        prev = text
        text = re.sub(r"\[\[([rb]):(.+?)\]\]\s*\[\[\1:(.+?)\]\]", r"[[\1:\2 \3]]", text)
    out, pos = [], 0
    for m in MARK.finditer(text):
        if m.start() > pos:
            out.append(with_terms(text[pos:m.start()], terms, counts))
        cls = "imp imp-r" if m.group(1) == "r" else "imp imp-b"
        out.append('<mark class="%s">%s</mark>' % (cls, esc(m.group(2))))
        pos = m.end()
    out.append(with_terms(text[pos:], terms, counts))
    return "".join(out)


def step_html(step, i, terms, counts):
    kind = step.get("k", "text")
    if kind == "keep":
        return ""
    if kind == "ask":
        return ""
    if kind == "cmp":
        return ""
    h = '<h2 class="step-h">%s</h2>' % esc(step["h"]) if step.get("h") else ""
    body = (rich_blocks(step["p"], terms, counts) if "[[" in step["p"]
            else '<p class="step-body">%s</p>' % with_terms(step["p"], terms, counts))
    return ('<div class="step" data-i="%d">%s%s</div>' % (i, h, body))


def review_block(unit):
    """Compact revision text: a summary, the points that get asked, the terms, the lists."""
    r = unit.get("review") or {}
    if not r:
        return ""
    b = ['<section class="review" id="review">']
    b.append('<div class="rev-head"><p class="rev-k">المراجعة</p></div>')
    if r.get("sum"):
        b.append('<p class="rev-sum">%s</p>' % esc(r["sum"]))
    terms = r.get("terms") or []
    if terms:
        b.append('<div class="rev-sec"><h3>المصطلحات</h3><div class="rev-terms">')
        for t in terms:
            b.append('<button class="term" type="button" aria-expanded="false">%s'
                     '<span class="meaning" hidden>%s</span></button>'
                     % (esc(t["t"]), esc(t["m"])))
        b.append("</div></div>")
    for sec in r.get("sections") or []:
        b.append('<div class="rev-sec"><h3>%s</h3><ul class="rev-list">' % esc(sec["title"]))
        for it in sec.get("items") or []:
            f = it.get("f")
            cls = ' class="f-%s"' % f if f else ""
            b.append('<li%s>%s</li>' % (cls, esc(it["t"])))
        b.append("</ul></div>")
    b.append("</section>")
    return "".join(b)



def lesson_block(unit):
    steps = unit.get("steps") or []
    terms = unit.get("terms") or []
    if not steps:
        return ""
    counts = {}
    b = ['<div class="sep"><span>الدرس</span></div>']
    b.append('<div class="steps" id="steps" data-total="%d">' % len(steps))
    for i, step in enumerate(steps, 1):
        b.append(step_html(step, i, terms, counts))
    b.append("</div>")
    b.append('<div class="stepbar" id="stepbar">'
             '<div class="step-info"><span class="step-count" id="step-count">الخطوة الأولى من %s</span>'
             '<span class="step-meter"><i id="step-bar"></i></span></div>'
             '<div class="step-actions">'
             '<button class="save-btn" id="save-btn" type="button" aria-live="polite">حفظ</button>'
             '<div class="step-nav">'
             '<button class="btn btn-quiet" id="step-prev" type="button" disabled>السابق</button>'
             '<button class="btn btn-go" id="step-next" type="button">التالي</button>'
             '</div></div></div>' % w(len(steps), genitive=True))
    return "".join(b)


def quiz_block(unit):
    qs = sorted(unit.get("questions") or [], key=lambda q: q.get("level", 1))
    if not qs:
        return ""
    n_mc = sum(1 for q in qs if (q.get("type") or "mc") != "tf")
    n_tf = len(qs) - n_mc
    if n_mc and n_tf:
        gate_note = ("%s: %s في الاختيار من متعدد، و%s صواب وخطأ، من الأسهل إلى الأصعب."
                     % (plural_q(len(qs)), num(n_mc), num(n_tf)))
    else:
        gate_note = "%s، من الأسهل إلى الأصعب." % plural_q(len(qs))
    b = ['<section class="gate" id="gate" hidden>'
         '<p class="gate-title">الاختبار</p>'
         '<p class="gate-note">%s</p>' % gate_note,
         '<button class="btn" id="enter-quiz" type="button">ادخل الاختبار</button></section>']
    b.append('<section class="quiz" id="quiz" hidden data-unit="%s" data-total="%d">' % (unit["id"], len(qs)))
    b.append('<div class="quizhead"><h2>الاختبار</h2>')
    b.append('<p class="score" id="score" aria-live="polite">لم تجب بعد</p></div>')
    b.append('<div class="meter"><i id="qbar"></i></div>')
    b.append('<p class="hint">%s لكل إجابة صحيحة، و%s عند إكمال أسئلة الدرس. مجموعك في الدرس: <span id="unit-points">لا نقاط بعد</span>.</p>'
             % (plural_points(PER_Q), plural_points(BONUS)))
    b.append('<p class="q-pos" id="q-pos">السؤال الأول من %s</p>' % w(len(qs), genitive=True))
    for qi, q in enumerate(qs, 1):
        kind = q.get("type") or "mc"
        opts = q["options"] if kind != "tf" else ["صحيح", "خطأ"]
        b.append('<article class="q" data-correct="%d" data-type="%s">' % (q["correct"], kind))
        b.append("<p>%s %s</p>" % (ordw(qi) + ".", esc(q["q"])))
        b.append('<div class="opts">')
        for oi, o in enumerate(opts):
            b.append('<button class="opt" type="button" data-i="%d">%s</button>' % (oi, esc(o)))
        b.append("</div>")
        b.append('<p class="why" hidden>%s</p>' % esc(q["why"]))
        b.append("</article>")
    b.append('<div class="quiznav"><button class="btn" id="q-next" type="button" disabled>التالي</button></div>')
    b.append(
        '<div class="result" id="result" hidden><p id="result-text"></p>'
        '<button class="btn ghost" id="again" type="button">أعد الاختبار</button></div>'
    )
    b.append("</section>")
    return "".join(b)


def strip_marks(t):
    return re.sub(r"\[\[[rb]:(.+?)\]\]", r"\1", t or "")


def written_vocab(unit):
    import re as _re
    seen, out = set(), []

    def add(phrase):
        phrase = re.sub(r"\[\[[rb]:", "", phrase).replace("]]", "")
        phrase = " ".join(phrase.split()).strip(" .,؛:؟!")
        if not phrase or len(phrase) > 48:
            return
        if phrase[0] in "وفبكل" and len(phrase.split()) > 1:
            return
        key = phrase.replace("ال", "", 1) if phrase.startswith("ال") else phrase
        if key in seen:
            return
        seen.add(key)
        out.append(phrase)

    for t in unit.get("terms") or []:
        add(t["t"])
    for k in unit.get("keep") or []:
        for part in _re.split(r"[،؛:]", k):
            part = part.strip()
            if 2 <= len(part.split()) <= 5:
                add(part)
    w = unit.get("written") or {}
    for src in (strip_marks(w.get("passage", "")), strip_marks(w.get("q", ""))):
        for part in _re.split(r"[.؟!،؛:]", src):
            part = part.strip()
            if 2 <= len(part.split()) <= 4:
                add(part)
    for st in unit.get("steps") or []:
        body = strip_marks(st.get("p") or st.get("q") or "")
        for part in _re.split(r"[.؟!،؛:]", body):
            part = part.strip()
            if 2 <= len(part.split()) <= 3:
                add(part)
    return out[:70]


def _sentences(text):
    """the model answer, split into short sentences"""
    import re as _r
    parts = [p.strip() for p in _r.split(r"(?<=[.!؟])\s+", text.strip()) if p.strip()]
    return parts or [text.strip()]


def written_block(unit):
    w = unit.get("written") or {}
    if not w.get("q"):
        return ""
    model = w.get("model") or w.get("passage") or ""
    sents = json.dumps(_sentences(model), ensure_ascii=False)
    return (
        '<div id="written-wrap"%s>'
        '<div class="sep"><span>تمرين الحفظ</span></div>'
        '<section class="drill" id="drill" data-unit="%s">'
        '<p class="w-q">%s</p>'
        '<ol class="drill-list" id="drill-list"></ol>'
        '<div class="drill-work" id="drill-work">'
        '<p class="drill-now" id="drill-now"></p>'
        '<div class="drill-slots" id="drill-slots"></div>'
        '<label class="w-field"><span>اكتب الجملة</span>'
        '<textarea id="drill-input" rows="3" spellcheck="false"></textarea></label>'
        '<div class="w-actions">'
        '<button class="btn w-review" id="drill-submit" type="button">صحح</button>'
        '</div>'
        '<div class="drill-result" id="drill-result" hidden></div>'
        '</div>'
        '<div class="drill-final" id="drill-final-wrap" hidden>'
        '<p class="drill-now">الاختبار الأخير: اكتب الجواب كله من غير أي مساعدة.</p>'
        '<label class="w-field"><span>الجواب كامل</span>'
        '<textarea id="drill-final-input" rows="6" spellcheck="false"></textarea></label>'
        '<div class="w-actions"><button class="btn" id="drill-final" type="button">صحح الجواب كله</button></div>'
        '<p class="drill-score" id="drill-score" hidden></p>'
        '</div>'
        '<div class="w-actions"><button class="btn btn-quiet" id="drill-reveal" type="button">أظهر الجواب كامل</button></div>'
        '<div class="w-model" id="drill-answer" hidden><p class="w-text">%s</p></div>'
        '<div class="w-foot"><span class="w-note">التمرين يحفظك الجواب جملة جملة، ولا يدخل في النقاط.</span></div>'
        '<script type="application/json" id="drill-sentences">%s</script>'
        '</section></div>'
        % (" hidden" if (unit.get("questions") or []) else "", unit["id"],
           esc(w["q"]), esc(model), sents)
    )


def channel_block():
    return (
        '<section class="channel">'
        '<p class="channel-k">قناة الواتساب</p>'
        '<p class="channel-t">انضم إلى القناة لتصلك تحديثات المحاضرات.</p>'
        '<a class="btn channel-btn" href="%s" target="_blank" rel="noopener">انضم إلى القناة</a>'
        '</section>' % CHANNEL)


ARROW_R = ('<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" '
           'stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
           '<path d="M9 5l7 7-7 7"/></svg>')
ARROW_L = ('<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" '
           'stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
           '<path d="M15 5l-7 7 7 7"/></svg>')


def pager_html(prev, nxt):
    """prev and nxt are (href, kind, title) or None. Back sits right, forward left."""
    cards = []
    if prev:
        href, kind, title = prev
        cards.append('<a class="pg pg-prev" href="%s"><span class="pg-arrow">%s</span>'
                     '<span class="pg-body"><span class="pg-k">%s</span>'
                     '<span class="pg-t">%s</span></span></a>'
                     % (href, ARROW_R, esc(kind), esc(title)))
    if nxt:
        href, kind, title = nxt
        cards.append('<a class="pg pg-next" href="%s">'
                     '<span class="pg-body"><span class="pg-k">%s</span>'
                     '<span class="pg-t">%s</span></span><span class="pg-arrow">%s</span></a>'
                     % (href, esc(kind), esc(title), ARROW_L))
    if not cards:
        return ""
    return '<nav class="pager">%s</nav>' % "".join(cards)



def booklet_note(unit):
    b = unit.get("booklet")
    if not b:
        return None
    return ("الملزمة: صفحة %s، السؤال المطبوع %s، ترتيبه في المقرر %s من %s"
            % (b["page"], b["label"], ar(b["order"]), ar(b.get("total", 16))))


def unit_body(unit, idx, units, prefix, vprefix=None, nav_home="index.html", nav_label="كل الدروس"):
    b = ['<p class="station">%s</p>' % esc(unit["station"]), "<h1>%s</h1>" % esc(unit["title"])]
    if unit.get("lead"):
        b.append('<p class="lead">%s</p>' % esc(unit["lead"]))
    b.append(video_block(unit, prefix, vprefix))
    if (unit.get("video") or {}).get("missing"):
        b.append('<p class="soon-lead">المراجعة المكتوبة جاهزة، والشرح المسموع قيد الإعداد</p>')
    if unit.get("review"):
        b.append(review_block(unit))
    else:
        b.append(lesson_block(unit))
    b.append(quiz_block(unit))
    b.append(written_block(unit))
    prev = (("%s.html" % units[idx - 1]["id"], "السابق", units[idx - 1]["title"])
            if idx > 0 else (nav_home, "رجوع", nav_label))
    nxt = (("%s.html" % units[idx + 1]["id"], "التالي", units[idx + 1]["title"])
           if idx < len(units) - 1 else (nav_home, "رجوع", nav_label))
    b.append(pager_html(prev, nxt))
    return "".join(b)



def plural_lect(n):
    if n == 1:
        return "محاضرة واحدة"
    if n == 2:
        return "محاضرتان"
    if 3 <= n <= 10:
        return "%s محاضرات" % num(n, True)
    return "%s محاضرة" % w(n, feminine=True, genitive=True)


def plural_lesson(n):
    if n == 1:
        return "درس واحد"
    if n == 2:
        return "درسان"
    if 3 <= n <= 10:
        return "%s دروس" % num(n)
    return "%s درسا" % w(n, genitive=True)


def progress_card(units, lesson_ids=None):
    max_points = sum(len(u["questions"]) * PER_Q + BONUS for u in units if u.get("questions"))
    data_map = ",".join("%s:%d" % (u["id"], len(u.get("questions") or [])) for u in units)
    lessons = [uid for uid in (lesson_ids if lesson_ids is not None else [u["id"] for u in units])]
    return (
        '<section class="progress-card" id="course-progress" data-map="%s" data-lessons="%s" data-max-points="%d">'
        '<div class="progress-top"><strong id="course-label">لم تبدأ أي درس بعد</strong>'
        '<span id="course-points">لم تحصل على نقاط بعد</span></div>'
        '<div class="meter"><i id="course-bar"></i></div>'
        '<div class="progress-foot"><a class="btn" id="continue" href="#" hidden>أكمل من حيث توقفت</a></div>'
        '</section>'
        % (data_map, ",".join(lessons), max_points)
    )


def row_html(u, badge, href_prefix=""):
    return (
        '<li><a href="%s%s.html" data-unit="%s" data-questions="%d">'
        '<span class="badge">%s</span>'
        '<span class="body"><span class="t">%s</span><span class="m">%s</span></span>'
        '<span class="status">لم تبدأ</span></a></li>'
        % (href_prefix, u["id"], u["id"], len(u.get("questions") or []), badge, esc(u["title"]),
           plural_q(len(u.get("questions") or [])))
    )


def lecture_section(course, lec, by_id, href=None, href_prefix=""):
    b = ['<section class="lecture">']
    title = esc(lec["title"])
    if href:
        b.append('<h2><a href="%s">%s</a></h2>' % (href, title))
    else:
        b.append('<h2>%s</h2>' % title)
    if lec.get("subtitle"):
        b.append('<p class="lecture-sub">%s</p>' % esc(lec["subtitle"]))
    rows = "".join(row_html(by_id[uid], ordw(i + 1), href_prefix) for i, uid in enumerate(lec["units"]) if uid in by_id)
    b.append('<ul class="units">%s</ul>' % rows)
    b.append("</section>")
    return "".join(b)


def planned_section(course):
    items = course.get("planned") or []
    if not items:
        return ""
    b = ['<section class="lecture planned">']
    for it in items:
        b.append('<h2>%s</h2>' % esc(it["title"]))
        if it.get("subtitle"):
            b.append('<p class="lecture-sub">%s</p>' % esc(it["subtitle"]))
    b.append('<p class="soon">قيد الإعداد</p></section>')
    return "".join(b)


def year_body(year, loaded):
    b = ['<p class="station">الفرقة</p>', "<h1>%s</h1>" % esc(year["title"])]
    if not loaded:
        b.append('<p class="lead">لا توجد مواد بعد.</p>')
        return "".join(b)
    b.append('<p class="lead">%s</p>' % ("مادة واحدة" if len(loaded) == 1 else "%s مواد" % w(len(loaded), genitive=True)))
    b.append('<ul class="books">')
    for (c, course, units) in loaded:
        n_lec = len(course.get("lectures") or [])
        n_lesson = sum(len(lec.get("units") or []) for lec in (course.get("lectures") or [])) or len(units)
        b.append(
            '<li><a href="%s/index.html">'
            '<img class="cover" src="../../%s" alt="غلاف %s" width="96" height="128">'
            '<span class="body"><span class="t">%s</span>'
            '<span class="m">%s، %s</span></span></a></li>'
            % (c["slug"], c.get("cover", ""), esc(course["title"]), esc(course["title"]),
               plural_lect(n_lec) if n_lec else "لا محاضرات", plural_lesson(n_lesson))
        )
    b.append("</ul>")
    return "".join(b)


def subject_body(c, course, units):
    by_id = {u["id"]: u for u in units}
    b = ['<p class="station">%s</p>' % esc(course.get("subtitle", "")),
         "<h1>%s</h1>" % esc(course["title"])]
    if course.get("source"):
        b.append('<p class="lead">%s</p>' % esc(course["source"]))
    if c.get("cover"):
        b.append('<img class="subject-cover" src="../../../%s" alt="غلاف %s" width="180" height="240">'
                 % (c["cover"], esc(course["title"])))
    lesson_ids = [uid for lec in (course.get("lectures") or []) for uid in lec.get("units") or []]
    b.append(progress_card(units, lesson_ids))
    intro = course.get("intro")
    if intro and intro in by_id:
        b.append('<ul class="units units-intro">%s</ul>' % row_html(by_id[intro], "مقدمة"))
    for lec in course.get("lectures") or []:
        b.append(lecture_section(course, lec, by_id, href="%s.html" % lec["id"]))
    b.append(planned_section(course))
    return "".join(b)


def lecture_body(course, lec, by_id, prev_lec, next_lec):
    us = [by_id[uid] for uid in lec["units"] if uid in by_id]
    b = ['<p class="station">%s</p>' % esc(course["title"]), "<h1>%s</h1>" % esc(lec["title"])]
    if lec.get("subtitle"):
        b.append('<p class="lead">%s</p>' % esc(lec["subtitle"]))
    b.append(progress_card(us))
    b.append('<ul class="units">%s</ul>' % "".join(row_html(u, ordw(i + 1)) for i, u in enumerate(us)))
    prev = (("%s.html" % prev_lec["id"], "السابق", prev_lec["title"])
            if prev_lec else ("../index.html", "رجوع", course["title"]))
    nxt = (("%s.html" % next_lec["id"], "التالي", next_lec["title"])
           if next_lec else ("../index.html", "رجوع", course["title"]))
    b.append(pager_html(prev, nxt))
    return "".join(b)


def load_course(slug):
    cdir = os.path.join(DATA, slug)
    course = json.load(open(os.path.join(cdir, "course.json"), encoding="utf-8"))
    units = []
    for uid in course["units"]:
        path = os.path.join(cdir, "units", uid + ".json")
        if os.path.exists(path):
            units.append(json.load(open(path, encoding="utf-8")))
    return course, units


def build_all():
    years = json.load(open(os.path.join(DATA, "years.json"), encoding="utf-8"))
    courses = json.load(open(os.path.join(DATA, "courses.json"), encoding="utf-8"))
    for d in ("years", "courses"):
        old_dir = os.path.join(OUT, d)
        if os.path.isdir(old_dir):
            shutil.rmtree(old_dir)
    cards, n_units, n_q = [], 0, 0
    by_year = {}
    for c in courses:
        course, units = load_course(c["slug"])
        by_year.setdefault(c.get("year"), []).append((c, course, units))

    for y in years:
        loaded = by_year.get(y["id"]) or []
        if loaded:
            total = sum(
                sum(len(lec.get("units") or []) for lec in (co.get("lectures") or [])) or len(us)
                for (c, co, us) in loaded
            )
            cards.append(
                '<a class="course" href="years/%s/index.html"><h2>%s</h2><p>%s</p><p>%s</p></a>'
                % (y["id"], esc(y["title"]), "، ".join(esc(co["title"]) for (c, co, us) in loaded), plural_lesson(total))
            )
        else:
            cards.append('<div class="course empty"><h2>%s</h2><p>لا توجد محاضرات بعد.</p></div>' % esc(y["title"]))

    page(os.path.join(ROOT, "index.html"), SITE,
         "محاضرات مشروحة بالفيديو، مرتبة بالفرق، ولكل درس مقطع وشرح واختبار.",
         '<div class="hero"><img class="hero-logo" src="assets/brand/logo.svg" alt="%s">'
         '<h1>%s</h1><p class="lead">اختر الفرقة، ثم المحاضرة، ثم الدرس.</p></div>'
         '<div class="years">%s</div>' % (esc(SITE), esc(SITE), "".join(cards)), "", "", "")

    for y in years:
        loaded = by_year.get(y["id"]) or []
        if not loaded:
            continue
        ydir = os.path.join(OUT, "years", y["id"])
        page(os.path.join(ydir, "index.html"), y["title"],
             "محاضرات %s" % y["title"], year_body(y, loaded),
             "../../", "../../index.html", "كل الفرق")
        for (c, course, units) in loaded:
            by_id = {u["id"]: u for u in units}
            cdir = os.path.join(ydir, c["slug"])
            page(os.path.join(cdir, "index.html"), "%s | %s" % (course["title"], y["title"]),
                 c.get("summary", ""), subject_body(c, course, units),
                 "../../../", "../index.html", y["title"])
            lecs = course.get("lectures") or []
            for li, lec in enumerate(lecs):
                prev_lec = lecs[li - 1] if li > 0 else None
                next_lec = lecs[li + 1] if li + 1 < len(lecs) else None
                page(os.path.join(cdir, lec["id"] + ".html"),
                     "%s | %s" % (lec["title"], course["title"]),
                     lec.get("subtitle", ""),
                     lecture_body(course, lec, by_id, prev_lec, next_lec),
                     "../../../", "../index.html", y["title"])
            for i, u in enumerate(units):
                lec_of = None
                for lc in lecs:
                    if u["id"] in lc["units"]:
                        lec_of = lc
                if lec_of:
                    up_href, up_label = lec_of["id"] + ".html", lec_of["title"]
                else:
                    up_href, up_label = "../index.html", y["title"]
                page(os.path.join(cdir, u["id"] + ".html"),
                     "%s | %s" % (u["title"], course["title"]), u.get("lead", ""),
                     unit_body(u, i, units, "../../../", nav_home=up_href, nav_label=up_label),
                     "../../../", up_href, up_label, note=booklet_note(u))
                n_q += len(u.get("questions") or [])
            n_units += len(units)
            # keep the old path alive with a redirect
            olddir = os.path.join(OUT, "courses", c["slug"])
            os.makedirs(olddir, exist_ok=True)
            with open(os.path.join(olddir, "index.html"), "w", encoding="utf-8") as fh:
                fh.write('<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8">'
                         '<meta http-equiv="refresh" content="0; url=../../years/%s/%s/index.html">'
                         '<title>%s</title></head><body><p><a href="../../years/%s/%s/index.html">%s</a></p>'
                         '</body></html>' % (y["id"], c["slug"], esc(course["title"]), y["id"], c["slug"],
                                             esc(course["title"])))
    print("units: %d, questions: %d" % (n_units, n_q))


def build_preview(slug, unit_id, outdir):
    odir = os.path.join(ROOT, outdir)
    os.makedirs(odir, exist_ok=True)
    target = "../../years/y3/%s/%s.html" % (slug, unit_id)
    with open(os.path.join(odir, "index.html"), "w", encoding="utf-8") as fh:
        fh.write('<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8">'
                 '<meta http-equiv="refresh" content="0; url=%s">'
                 '<title>الدرس</title></head><body><p><a href="%s">افتح الدرس</a></p>'
                 '</body></html>' % (target, target))
    print("preview: %s/index.html -> %s" % (outdir, target))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", help="unit id to build alone")
    ap.add_argument("--course", default="money-and-banking")
    ap.add_argument("--out", default="preview")
    a = ap.parse_args()
    if a.preview:
        build_preview(a.course, a.preview, a.out)
    else:
        build_all()
