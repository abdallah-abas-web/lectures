(function () {
  var AR = '٠١٢٣٤٥٦٧٨٩';
  var KEY = 'lectures.v1';
  var PER_Q = 10, BONUS = 20;

  function ar(n) { return String(n).replace(/[0-9]/g, function (d) { return AR[+d]; }); }
  function pts(n) {
    if (n === 1) return 'نقطة واحدة';
    if (n === 2) return 'نقطتان';
    if (n >= 3 && n <= 10) return ar(n) + ' نقاط';
    return ar(n) + ' نقطة';
  }
  function load() {
    try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch (e) { return {}; }
  }
  function save(s) { try { localStorage.setItem(KEY, JSON.stringify(s)); } catch (e) {} }
  function unitState(s, id) {
    s.units = s.units || {};
    s.units[id] = s.units[id] || { a: {}, v: 0, best: 0, done: false };
    return s.units[id];
  }
  function unitPoints(u, total) {
    var correct = 0, answered = 0;
    for (var k in u.a) { if (u.a[k] != null) { answered++; if (u.a[k].ok) correct++; } }
    var p = correct * PER_Q;
    if (answered >= total) p += BONUS;
    return { points: p, correct: correct, answered: answered };
  }

  /* theme */
  var root = document.documentElement, tbtn = document.getElementById('theme');
  function effective() {
    var set = root.getAttribute('data-theme');
    if (set) return set;
    return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  }
  if (tbtn) {
    tbtn.textContent = effective() === 'dark' ? 'الوضع النهاري' : 'الوضع الليلي';
    tbtn.addEventListener('click', function () {
      var next = effective() === 'dark' ? 'light' : 'dark';
      root.setAttribute('data-theme', next);
      try { localStorage.setItem('theme', next); } catch (e) {}
      tbtn.textContent = next === 'dark' ? 'الوضع النهاري' : 'الوضع الليلي';
    });
  }

  /* ---------- unit page ---------- */
  var quiz = document.getElementById('quiz');
  if (quiz) {
    var uid = quiz.getAttribute('data-unit');
    var total = parseInt(quiz.getAttribute('data-total'), 10);
    var state = load();
    var us = unitState(state, uid);
    state.last = uid;

    var qs = Array.prototype.slice.call(quiz.querySelectorAll('.q'));
    var scoreEl = document.getElementById('score');
    var barEl = document.getElementById('qbar');
    var resultEl = document.getElementById('result');
    var resultText = document.getElementById('result-text');
    var again = document.getElementById('again');
    var unitPtsEl = document.getElementById('unit-points');
    var lockLine = document.getElementById('lockline');
    var qwrap = document.getElementById('qwrap');
    var quizLocked = quiz.classList.contains('locked');

    function setQuizLock(on) {
      quizLocked = on;
      quiz.classList.toggle('locked', on);
      if (lockLine) lockLine.hidden = !on;
      if (qwrap) qwrap.setAttribute('aria-hidden', on ? 'true' : 'false');
      if (on) {
        Array.prototype.slice.call(quiz.querySelectorAll('.opt')).forEach(function (o) { o.disabled = true; });
      } else {
        qs.forEach(function (q) {
          if (q.classList.contains('done')) return;
          Array.prototype.slice.call(q.querySelectorAll('.opt')).forEach(function (o) { o.disabled = false; });
        });
      }
    }

    function paint() {
      var t = unitPoints(us, total);
      scoreEl.textContent = ar(t.correct) + ' من ' + ar(total);
      if (barEl) barEl.style.width = Math.round(100 * t.answered / total) + '%';
      if (unitPtsEl) unitPtsEl.textContent = pts(t.points);
      if (t.answered >= total && resultEl) {
        var msg = t.correct === total ? 'إجابة كاملة، أتقنت هذا الدرس.' :
          (t.correct * 4 >= total * 3 ? 'مستوى جيد، راجع ما أخطأت فيه.' :
            (t.correct * 2 >= total ? 'تحتاج مراجعة هذا الدرس.' : 'أعد قراءة الدرس ثم أعد المحاولة.'));
        resultText.textContent = 'أجبت ' + ar(t.correct) + ' من ' + ar(total) + '، ولك ' + pts(t.points) + '. ' + msg;
        resultEl.hidden = false;
      }
      us.best = Math.max(us.best || 0, t.correct);
      us.done = t.answered >= total;
      save(state);
    }

    function lock(q, chosen, correct) {
      q.classList.add('done');
      var opts = Array.prototype.slice.call(q.querySelectorAll('.opt'));
      opts.forEach(function (o, i) {
        o.disabled = true;
        if (i === correct) o.classList.add('right');
        else if (i === chosen) o.classList.add('wrong');
      });
      var why = q.querySelector('.why');
      if (why) why.hidden = false;
      if (chosen === correct) q.classList.add('right');
    }

    qs.forEach(function (q, qi) {
      var correct = parseInt(q.getAttribute('data-correct'), 10);
      var opts = Array.prototype.slice.call(q.querySelectorAll('.opt'));
      var rec = us.a[qi];
      if (rec && rec.c != null) lock(q, rec.c, correct);
      opts.forEach(function (b, i) {
        b.addEventListener('click', function () {
          if (quizLocked || q.classList.contains('done')) return;
          us.a[qi] = { c: i, ok: i === correct };
          lock(q, i, correct);
          paint();
        });
      });
    });

    if (quizLocked) setQuizLock(true);

    if (again) {
      again.addEventListener('click', function () {
        us.a = {};
        us.done = false;
        qs.forEach(function (q) {
          q.classList.remove('done', 'right');
          Array.prototype.slice.call(q.querySelectorAll('.opt')).forEach(function (o) {
            o.classList.remove('right', 'wrong'); o.disabled = false;
          });
          var why = q.querySelector('.why');
          if (why) why.hidden = true;
        });
        if (resultEl) resultEl.hidden = true;
        paint();
        quiz.scrollIntoView({ behavior: 'smooth', block: 'start' });
      });
    }


    /* video */
    var v = document.getElementById('video');
    if (v) {
      var start = parseFloat(v.getAttribute('data-start') || '0');
      var end = parseFloat(v.getAttribute('data-end') || '0');
      var replay = document.getElementById('replay');
      var watchedEl = document.getElementById('watched');
      var resumed = false;

      function markWatched() {
        us.v = Math.max(us.v || 0, end ? end - start : v.duration || 0);
        save(state);
        if (watchedEl) watchedEl.textContent = 'تمت المشاهدة';
        setQuizLock(false);
      }

      var needed = end ? end - start : 0;
      if (us.done || (needed && (us.v || 0) >= needed - 0.6)) setQuizLock(false);

      v.addEventListener('loadedmetadata', function () {
        var dur = end ? end : v.duration;
        if (!resumed) {
          resumed = true;
          if (us.v && us.v > 5 && us.v < (dur - start) - 3) v.currentTime = start + us.v;
          else if (start > 0.2) v.currentTime = start;
        }
      });
      v.addEventListener('timeupdate', function () {
        if (end && v.currentTime >= end) { v.pause(); v.currentTime = Math.max(start, end - 0.25); markWatched(); }
        if (!end && v.duration && v.currentTime > v.duration * 0.9) markWatched();
      });
      v.addEventListener('ended', markWatched);
      if (replay) {
        replay.addEventListener('click', function () {
          if (start > 0.2) v.currentTime = start;
          var p = v.play(); if (p && p.catch) p.catch(function () {});
        });
      }
      if (watchedEl && us.v > 0) watchedEl.textContent = 'تمت المشاهدة';
    }
    paint();
  }

  /* ---------- course page ---------- */
  var course = document.getElementById('course-progress');
  if (course) {
    var cstate = load();
    var rows = Array.prototype.slice.call(document.querySelectorAll('.units a[data-unit]'));
    var done = 0, points = 0, totalPoints = 0;
    rows.forEach(function (row) {
      var id = row.getAttribute('data-unit');
      var n = parseInt(row.getAttribute('data-questions'), 10);
      var u = (cstate.units || {})[id] || { a: {} };
      var t = unitPoints(u, n);
      var status = row.querySelector('.status');
      var meta = row.querySelector('.m');
      totalPoints += n * PER_Q + BONUS;
      points += t.points;
      if (t.answered >= n) {
        done++;
        if (status) { status.textContent = 'مكتملة'; status.className = 'status ok'; }
      } else if (t.answered > 0) {
        if (status) { status.textContent = 'قيد التقدم'; status.className = 'status mid'; }
      } else {
        if (status) { status.textContent = 'لم تبدأ'; status.className = 'status'; }
      }
      if (meta && t.points) meta.textContent = ar(t.correct) + ' من ' + ar(n) + '، ' + pts(t.points);
    });
    var pct = rows.length ? Math.round(100 * done / rows.length) : 0;
    var fill = document.getElementById('course-bar');
    if (fill) fill.style.width = pct + '%';
    var label = document.getElementById('course-label');
    if (label) label.textContent = 'الدروس المكتملة ' + ar(done) + ' من ' + ar(rows.length);
    var pEl = document.getElementById('course-points');
    if (pEl) pEl.textContent = pts(points);
    var cont = document.getElementById('continue');
    if (cont) {
      var target = null;
      rows.forEach(function (row) {
        if (row.getAttribute('data-unit') === cstate.last) target = row.getAttribute('data-unit');
      });
      if (!target) {
        for (var k = 0; k < rows.length; k++) {
          var rid = rows[k].getAttribute('data-unit');
          var rn = parseInt(rows[k].getAttribute('data-questions'), 10);
          var ru = (cstate.units || {})[rid] || { a: {} };
          if (unitPoints(ru, rn).answered < rn) { target = rid; break; }
        }
      }
      if (target) {
        cont.href = target + '.html';
        cont.hidden = false;
      }
    }
  }
})();
