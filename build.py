#!/usr/bin/env python3
"""Build the static study site from the per-course data files.

Content lives in data/courses.json and data/<slug>/{course.json,units/*.json}.
Adding a lecture means adding a folder plus one entry, then running this script.
"""
import html
import json
import os
import shutil

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(ROOT, "courses")
AR = "٠١٢٣٤٥٦٧٨٩"


def ar(n):
    return "".join(AR[int(c)] if c.isdigit() else c for c in str(n))


def minutes(sec):
    m = int(round(sec / 60.0))
    if sec < 60:
        return "أقل من دقيقة"
    if m == 1:
        return "دقيقة"
    if m == 2:
        return "دقيقتان"
    if 2 <= m <= 10:
        return ar(m) + " دقائق"
    return ar(m) + " دقيقة"


def mmss(sec):
    sec = int(round(sec))
    return ar("%d:%02d" % (sec // 60, sec % 60))


def esc(t):
    return html.escape(str(t), quote=True)


HEAD = """<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="stylesheet" href="{fonts}">
<link rel="stylesheet" href="{css}">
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

FOOT = """<p class="foot">{foot}</p>
</div>
<script src="{js}"></script>
</body>
</html>
"""


def page(path, title, desc, body, css, js, home, home_label, foot):
    out = HEAD.format(title=esc(title), desc=esc(desc), css=css, fonts=css.replace("style.css", "fonts.css"))
    if home:
        out += TOP.format(home=home, home_label=home_label)
    out += body
    out += FOOT.format(foot=esc(foot) if foot else "", js=js)
    with open(path, "w", encoding="utf-8") as f:
        f.write(out)


def unit_body(course, unit, idx, units, part_labels):
    v = unit["video"]
    part = course["parts"][v["part"] - 1]
    start, end = float(v["start"]), float(v["end"])
    poster = "../../video/posters/%s.jpg" % unit["id"]
    poster_attr = ' poster="%s"' % poster if os.path.exists(
        os.path.join(ROOT, "video", "posters", unit["id"] + ".jpg")) else ""
    b = []
    b.append('<p class="station">%s</p>' % esc(unit["station"]))
    b.append("<h1>%s</h1>" % esc(unit["title"]))
    if unit.get("lead"):
        b.append('<p class="lead">%s</p>' % esc(unit["lead"]))
    b.append('<section class="player">')
    b.append('<div class="frame">')
    b.append(
        '<video id="video" controls playsinline preload="metadata" src="../../%s" data-start="%.2f" data-end="%.2f"%s></video>'
        % (part["file"], start, end, poster_attr)
    )
    b.append("</div>")
    b.append('<div class="playerbar">')
    b.append('<button class="btn" id="play" type="button">شاهد المحطة</button>')
    b.append(
        '<span class="range">%s، من %s إلى %s</span>'
        % (esc(part["label"]), mmss(start), mmss(end))
    )
    b.append("</div></section>")

    b.append('<section class="quiz" id="quiz">')
    b.append('<div class="quizhead"><h2>اختبار المحطة</h2>')
    b.append('<p class="score" id="score" aria-live="polite">٠ من %s</p></div>' % ar(len(unit["questions"])))
    for qi, q in enumerate(unit["questions"], 1):
        b.append('<article class="q" data-correct="%d">' % q["correct"])
        b.append("<p>%s %s</p>" % (ar(qi) + ".", esc(q["q"])))
        b.append('<div class="opts">')
        for oi, o in enumerate(q["options"]):
            b.append(
                '<button class="opt" type="button" data-i="%d">%s</button>' % (oi, esc(o))
            )
        b.append("</div>")
        b.append('<p class="why" hidden>%s</p>' % esc(q["why"]))
        b.append("</article>")
    b.append(
        '<div class="result" id="result" hidden><p id="result-text"></p>'
        '<button class="btn ghost" id="again" type="button">أعد المحاولة</button></div>'
    )
    b.append("</section>")

    nav = ['<nav class="pager">']
    if idx > 0:
        prev = units[idx - 1]
        nav.append('<a href="%s.html">السابق: %s</a>' % (prev["id"], esc(prev["title"])))
    else:
        nav.append('<a href="index.html">كل المحطات</a>')
    if idx < len(units) - 1:
        nxt = units[idx + 1]
        nav.append('<a href="%s.html">التالي: %s</a>' % (nxt["id"], esc(nxt["title"])))
    else:
        nav.append('<a href="index.html">كل المحطات</a>')
    nav.append("</nav>")
    b.append("".join(nav))
    return "\n".join(b)


def main():
    courses = json.load(open(os.path.join(DATA, "courses.json"), encoding="utf-8"))
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT, exist_ok=True)

    # index
    cards = []
    for c in courses:
        cards.append(
            '<a class="course" href="courses/%s/index.html"><h2>%s</h2><p>%s</p>'
            '<p>%s وحدة</p></a>' % (c["slug"], esc(c["title"]), esc(c["summary"]), ar(c["units"]))
        )
    body = ('<h1>المحاضرات</h1><p class="lead">كل محاضرة مقسمة إلى محطات، '
            'لكل محطة فيديو واختبار.</p>'
            '<div style="display:grid;gap:14px">%s</div>' % "".join(cards))
    page(
        os.path.join(ROOT, "index.html"),
        "المحاضرات",
        "محاضرات مشروحة بالفيديو مع اختبار بعد كل محطة.",
        body,
        "assets/style.css",
        "assets/app.js",
        "",
        "",
        "",
    )

    total_units = 0
    total_q = 0
    for c in courses:
        slug = c["slug"]
        cdir = os.path.join(DATA, slug)
        course = json.load(open(os.path.join(cdir, "course.json"), encoding="utf-8"))
        units = []
        for uid in course["units"]:
            units.append(json.load(open(os.path.join(cdir, "units", uid + ".json"), encoding="utf-8")))
        odir = os.path.join(OUT, slug)
        os.makedirs(odir, exist_ok=True)

        rows = []
        for i, u in enumerate(units):
            v = u["video"]
            span = float(v["end"]) - float(v["start"])
            rows.append(
                '<li><a href="%s.html"><span class="badge">%s</span>'
                '<span class="t">%s</span>'
                '<span class="m">%s، %s أسئلة</span></a></li>'
                % (
                    u["id"],
                    ar(i),
                    esc(u["title"]),
                    minutes(span),
                    ar(len(u["questions"])),
                )
            )
            total_q += len(u["questions"])
        total_units += len(units)
        cbody = '<p class="station">%s</p><h1>%s</h1><p class="lead">%s</p><ul class="units">%s</ul>' % (
            esc(course.get("subtitle", "")),
            esc(course["title"]),
            esc(course.get("source", "")),
            "".join(rows),
        )
        page(
            os.path.join(odir, "index.html"),
            course["title"],
            course.get("source", ""),
            cbody,
            "../../assets/style.css",
            "../../assets/app.js",
            "../../index.html",
            "كل المحاضرات",
            "",
        )
        for i, u in enumerate(units):
            page(
                os.path.join(odir, u["id"] + ".html"),
                "%s | %s" % (u["title"], course["title"]),
                u.get("lead", ""),
                unit_body(course, u, i, units, [p["label"] for p in course["parts"]]),
                "../../assets/style.css",
                "../../assets/app.js",
                "index.html",
                course["title"],
                "",
            )
    print("units: %d, questions: %d" % (total_units, total_q))


if __name__ == "__main__":
    main()
