#!/usr/bin/env python3
"""Build the study site from the per-course data files.

Content lives in data/courses.json and data/<slug>/{course.json,units/*.json}.
Adding a lecture means adding a folder plus one entry, then running this script.

  python3 build.py                     # build every course into courses/
  python3 build.py --preview u01 --out preview
"""
import argparse
import html
import json
import os, re
import shutil

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(ROOT, "courses")
AR = "٠١٢٣٤٥٦٧٨٩"
PER_Q = 10
BONUS = 20


def ar(n):
    return "".join(AR[int(c)] if c.isdigit() else c for c in str(n))


def esc(t):
    return html.escape(str(t), quote=True)


def plural_points(n):
    if n == 1:
        return "نقطة واحدة"
    if n == 2:
        return "نقطتان"
    if 3 <= n <= 10:
        return ar(n) + " نقاط"
    return ar(n) + " نقطة"


HEAD = """<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta name="theme-color" content="#0f4d45">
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
<a href="{home}">{home_label}</a>
<button class="theme" id="theme" type="button">الوضع الليلي</button>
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


def page(path, title, desc, body, prefix, home, home_label):
    out = HEAD.format(title=esc(title), desc=esc(desc), p=prefix, **asset_versions())
    if home:
        out += TOP.format(home=home, home_label=home_label)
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
    poster_attr = ' poster="%s"' % poster if os.path.exists(
        os.path.join(ROOT, "video", "posters", unit["id"] + ".jpg")) else ""
    return (
        '<section class="player">'
        '<div class="frame16">'
        '<video id="video" controls playsinline preload="metadata" src="%s%s" data-start="%.2f" data-end="%.2f"%s></video>'
        "</div>"
        '<div class="playerbar">'
        '<button class="btn ghost" id="replay" type="button">أعد المشاهدة</button>'
        '<span class="watched" id="watched">لم تشاهد بعد</span>'
        "</div></section>"
        % (vprefix, src, start, end, poster_attr)
    )


def lesson_block(unit):
    lesson = unit.get("lesson") or []
    if not lesson:
        return ""
    b = ['<div class="sep"><span>الدرس</span></div>', '<article class="book">']
    for block in lesson:
        if "h" in block:
            b.append("<h2>%s</h2>" % esc(block["h"]))
        elif "p" in block:
            b.append("<p>%s</p>" % esc(block["p"]))
        elif "list" in block:
            b.append("<ul>%s</ul>" % "".join("<li>%s</li>" % esc(x) for x in block["list"]))
    b.append("</article>")
    return "".join(b)


def quiz_block(unit):
    qs = sorted(unit.get("questions") or [], key=lambda q: q.get("level", 1))
    if not qs:
        return ""
    vv = unit.get("video") or {}
    has_video = bool(vv.get("file") or vv.get("part"))
    b = ['<section class="quiz%s" id="quiz" data-unit="%s" data-total="%d">'
         % ("" if not has_video else " locked", unit["id"], len(qs))]
    b.append('<div class="quizhead"><h2>اختبار الدرس</h2>')
    b.append('<p class="score" id="score" aria-live="polite">٠ من %s</p></div>' % ar(len(qs)))
    if has_video:
        b.append('<p class="lockline" id="lockline">يفتح الاختبار عند نهاية المقطع.</p>')
    b.append('<div class="meter"><i id="qbar"></i></div>')
    b.append(
        '<p class="hint">%s لكل إجابة صحيحة، و%s عند إكمال أسئلة الدرس. مجموعك في الدرس: <span id="unit-points">٠</span>.</p>'
        % (plural_points(PER_Q), plural_points(BONUS))
    )
    b.append('<div class="qwrap" id="qwrap">')
    for qi, q in enumerate(qs, 1):
        kind = q.get("type") or "mc"
        opts = q["options"] if kind != "tf" else ["صحيح", "خطأ"]
        b.append('<article class="q" data-correct="%d" data-type="%s">' % (q["correct"], kind))
        b.append("<p>%s %s</p>" % (ar(qi) + ".", esc(q["q"])))
        b.append('<div class="opts">')
        for oi, o in enumerate(opts):
            b.append('<button class="opt" type="button" data-i="%d">%s</button>' % (oi, esc(o)))
        b.append("</div>")
        b.append('<p class="why" hidden>%s</p>' % esc(q["why"]))
        b.append("</article>")
    b.append(
        '<div class="result" id="result" hidden><p id="result-text"></p>'
        '<button class="btn ghost" id="again" type="button">أعد الاختبار</button></div>'
    )
    b.append("</div>")
    b.append("</section>")
    return "".join(b)


def unit_body(unit, idx, units, prefix, vprefix=None):
    b = ['<p class="station">%s</p>' % esc(unit["station"]), "<h1>%s</h1>" % esc(unit["title"])]
    if unit.get("lead"):
        b.append('<p class="lead">%s</p>' % esc(unit["lead"]))
    b.append(video_block(unit, prefix, vprefix))
    b.append(lesson_block(unit))
    b.append(quiz_block(unit))
    nav = ['<nav class="pager">']
    if idx > 0:
        nav.append('<a href="%s.html">السابق: %s</a>' % (units[idx - 1]["id"], esc(units[idx - 1]["title"])))
    else:
        nav.append('<a href="index.html">كل الدروس</a>')
    if idx < len(units) - 1:
        nav.append('<a href="%s.html">التالي: %s</a>' % (units[idx + 1]["id"], esc(units[idx + 1]["title"])))
    else:
        nav.append('<a href="index.html">كل الدروس</a>')
    nav.append("</nav>")
    b.append("".join(nav))
    return "".join(b)


def course_body(course, units):
    total = len(units)
    max_points = sum(len(u["questions"]) * PER_Q + BONUS for u in units if u.get("questions"))
    b = ['<p class="station">%s</p>' % esc(course.get("subtitle", "")), "<h1>%s</h1>" % esc(course["title"])]
    if course.get("source"):
        b.append('<p class="lead">%s</p>' % esc(course["source"]))
    b.append('<section class="progress-card" id="course-progress">')
    b.append('<div class="progress-top"><strong id="course-label">الدروس المكتملة ٠ من %s</strong>' % ar(total))
    b.append('<span><span id="course-points">٠</span> من %s</span></div>' % plural_points(max_points))
    b.append('<div class="meter"><i id="course-bar"></i></div>')
    b.append('<div class="progress-foot">')
    b.append('<a class="btn" id="continue" href="#" hidden>أكمل من حيث توقفت</a></div></section>')
    by_id = {u["id"]: u for u in units}

    def row(u, badge):
        return (
            '<li><a href="%s.html" data-unit="%s" data-questions="%d">'
            '<span class="badge">%s</span>'
            '<span class="body"><span class="t">%s</span><span class="m">%s أسئلة</span></span>'
            '<span class="status">لم تبدأ</span></a></li>'
            % (u["id"], u["id"], len(u.get("questions") or []), badge, esc(u["title"]),
               ar(len(u.get("questions") or [])))
        )

    intro = course.get("intro")
    if intro and intro in by_id:
        b.append('<ul class="units units-intro">%s</ul>' % row(by_id[intro], "مقدمة"))
    for lec in course.get("lectures") or []:
        b.append('<section class="lecture">')
        b.append('<h2>%s</h2>' % esc(lec["title"]))
        if lec.get("subtitle"):
            b.append('<p class="lecture-sub">%s</p>' % esc(lec["subtitle"]))
        rows = "".join(row(by_id[uid], ar(i + 1)) for i, uid in enumerate(lec["units"]) if uid in by_id)
        b.append('<ul class="units">%s</ul>' % rows)
        b.append("</section>")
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
    courses = json.load(open(os.path.join(DATA, "courses.json"), encoding="utf-8"))
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT, exist_ok=True)
    cards, n_units, n_q = [], 0, 0
    for c in courses:
        course, units = load_course(c["slug"])
        cards.append(
            '<a class="course" href="courses/%s/index.html"><h2>%s</h2><p>%s</p><p>الدروس: %s</p></a>'
            % (c["slug"], esc(course["title"]), esc(c.get("source", "")), ar(len(units)))
        )
        odir = os.path.join(OUT, c["slug"])
        page(os.path.join(odir, "index.html"), course["title"], course.get("source", ""),
             course_body(course, units), "../../", "../../index.html", "كل المحاضرات")
        for i, u in enumerate(units):
            page(os.path.join(odir, u["id"] + ".html"), "%s | %s" % (u["title"], course["title"]),
                 u.get("lead", ""), unit_body(u, i, units, "../../"),
                 "../../", "index.html", course["title"])
            n_q += len(u.get("questions") or [])
        n_units += len(units)
    page(os.path.join(ROOT, "index.html"), "المحاضرات",
         "محاضرات مشروحة بالفيديو، لكل درس مقطع وشرح واختبار.",
         '<h1>المحاضرات</h1><p class="lead">كل محاضرة مقسمة إلى دروس، ولكل درس مقطع وشرح واختبار.</p>'
         '<div style="display:grid;gap:14px">%s</div>' % "".join(cards),
         "", "", "")
    print("units: %d, questions: %d" % (n_units, n_q))


def build_preview(slug, unit_id, outdir):
    course, units = load_course(slug)
    unit = [u for u in units if u["id"] == unit_id][0]
    idx = units.index(unit)
    odir = os.path.join(ROOT, outdir)
    os.makedirs(odir, exist_ok=True)
    adir = os.path.join(odir, "assets")
    if os.path.isdir(adir):
        shutil.rmtree(adir)
    shutil.copytree(os.path.join(ROOT, "assets"), adir)
    out = os.path.join(odir, "index.html")
    page(out, "%s | %s" % (unit["title"], course["title"]),
         unit.get("lead", ""), unit_body(unit, idx, units, "", "../"), "", "#", course["title"])
    html = open(out, encoding="utf-8").read()
    html = re.sub(r'href="(?:\.\./)?u\d+\.html"', 'href="#"', html)
    open(out, "w", encoding="utf-8").write(html)
    print("preview: %s/index.html" % outdir)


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
