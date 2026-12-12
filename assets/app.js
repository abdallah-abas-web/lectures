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
  var STATE = null;
  function load() {
    if (STATE) return STATE;
    try { STATE = JSON.parse(localStorage.getItem(KEY)) || {}; } catch (e) { STATE = {}; }
    return STATE;
  }
  function save(s) {
    STATE = s || STATE || {};
    try { localStorage.setItem(KEY, JSON.stringify(STATE)); } catch (e) {}
  }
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

  /* settings menu */
  var root = document.documentElement;
  var mbtn = document.getElementById('menu-btn'), menu = document.getElementById('menu');
  function closeMenu() {
    if (!menu || menu.hidden) return;
    menu.hidden = true;
    if (mbtn) mbtn.setAttribute('aria-expanded', 'false');
  }
  if (mbtn && menu) {
    mbtn.addEventListener('click', function (e) {
      e.stopPropagation();
      var open = menu.hidden;
      menu.hidden = !open;
      mbtn.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
    document.addEventListener('click', function (e) {
      if (menu.hidden) return;
      if (menu.contains(e.target) || mbtn.contains(e.target)) return;
      closeMenu();
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') closeMenu();
    });
  }

  /* theme */
  var tbtn = document.getElementById('theme');
  function effective() {
    var set = root.getAttribute('data-theme');
    if (set) return set;
    return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  }
  function themeState() {
    if (!tbtn) return;
    var dark = effective() === 'dark';
    tbtn.classList.toggle('on', dark);
    tbtn.setAttribute('aria-pressed', dark ? 'true' : 'false');
  }
  themeState();
  if (tbtn) {
    tbtn.addEventListener('click', function () {
      var next = effective() === 'dark' ? 'light' : 'dark';
      root.setAttribute('data-theme', next);
      try { localStorage.setItem('theme', next); } catch (e) {}
      themeState();
      closeMenu();
    });
  }

  /* back */
  var backBtn = document.getElementById('back');
  if (backBtn) {
    backBtn.addEventListener('click', function () {
      closeMenu();
      if (window.history.length > 1) window.history.back();
      else if (backBtn.getAttribute('data-up')) window.location.href = backBtn.getAttribute('data-up');
    });
  }

  /* reset, confirmed in place */
  var resetBtn = document.getElementById('reset');
  if (resetBtn) {
    var armed = false;
    resetBtn.addEventListener('click', function () {
      if (!armed) {
        armed = true;
        resetBtn.textContent = 'تأكيد مسح التقدم';
        resetBtn.classList.add('armed');
        resetBtn.setAttribute('aria-label', 'اضغط مرة أخرى لتأكيد مسح التقدم');
        return;
      }
      try { localStorage.removeItem(KEY); } catch (e) {}
      STATE = {};
      window.location.reload();
    });
  }

  /* save button: autosave already runs; this confirms it */
  var saveBtn = document.getElementById('save-btn');
  if (saveBtn) {
    var t = null;
    saveBtn.addEventListener('click', function () {
      save();
      saveBtn.textContent = 'تم الحفظ';
      saveBtn.classList.add('saved');
      clearTimeout(t);
      t = setTimeout(function () {
        saveBtn.textContent = 'حفظ';
        saveBtn.classList.remove('saved');
      }, 2200);
    });
  }


  /* tappable words: one pulse the first time each comes into view */
  (function () {
    var terms = Array.prototype.slice.call(document.querySelectorAll('.term'));
    if (!terms.length) return;
    var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduce || !('IntersectionObserver' in window)) return;
    var seen = {};
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (!en.isIntersecting) return;
        var el = en.target;
        io.unobserve(el);
        var key = el.textContent;
        if (seen[key]) return;
        seen[key] = 1;
        el.classList.add('pulse');
        setTimeout(function () { el.classList.remove('pulse'); }, 1300);
      });
    }, { threshold: 0.9 });
    terms.forEach(function (t) { io.observe(t); });
  })();

  Array.prototype.slice.call(document.querySelectorAll('.rc-toggle')).forEach(function (btn) {
    btn.addEventListener('click', function () {
      var a = btn.parentNode.querySelector('.rc-a');
      if (!a) return;
      a.hidden = !a.hidden;
      btn.textContent = a.hidden ? 'أظهر الجواب' : 'أخف الجواب';
      btn.setAttribute('aria-expanded', a.hidden ? 'false' : 'true');
    });
  });

  document.addEventListener('click', function (e) {
    var el = e.target.closest ? e.target.closest('.term') : null;
    if (!el) return;
    var m = el.querySelector('.meaning');
    if (!m) return;
    m.hidden = !m.hidden;
    el.setAttribute('aria-expanded', m.hidden ? 'false' : 'true');
  });

  /* ---------- stepped lesson ---------- */
  var stepsBox = document.getElementById('steps');
  if (stepsBox) {
    var allSteps = Array.prototype.slice.call(stepsBox.querySelectorAll('.step'));
    var totalSteps = allSteps.length;
    var nextBtn = document.getElementById('step-next');
    var prevBtn = document.getElementById('step-prev');
    var countEl = document.getElementById('step-count');
    var barEl = document.getElementById('step-bar');
    var lessonId = (document.getElementById('quiz') || {}).getAttribute
      ? document.getElementById('quiz').getAttribute('data-unit') : null;
    var sState = load();
    var sUnit = unitState(sState, lessonId);
    var shown = Math.min(Math.max(parseInt(sUnit.s, 10) || 1, 1), totalSteps);

    stepsBox.classList.add('steps--on');

    function paintSteps() {
      allSteps.forEach(function (el, i) {
        el.classList.toggle('open', i < shown);
      });
      if (countEl) countEl.textContent = 'الخطوة ' + ar(shown) + ' من ' + ar(totalSteps);
      if (barEl) barEl.style.width = Math.round(100 * shown / totalSteps) + '%';
      document.dispatchEvent(new CustomEvent('lesson-progress', { detail: { shown: shown, total: totalSteps } }));
      var atEnd = shown >= totalSteps;
      if (nextBtn) {
        nextBtn.textContent = atEnd ? 'نهاية الدرس' : 'التالي';
        nextBtn.disabled = atEnd;
        nextBtn.setAttribute('aria-disabled', atEnd ? 'true' : 'false');
      }
      if (prevBtn) {
        prevBtn.disabled = shown <= 1;
        prevBtn.setAttribute('aria-disabled', shown <= 1 ? 'true' : 'false');
      }
    }

    function gotoStep(n) {
      var target = Math.min(Math.max(n, 1), totalSteps);
      if (target === shown) return;
      shown = target;
      sUnit.s = shown;
      save(sState);
      paintSteps();
      var el = allSteps[shown - 1];
      if (el) {
        var top = el.getBoundingClientRect().top + window.pageYOffset - 70;
        window.scrollTo({ top: top, behavior: 'smooth' });
      }
    }

    if (nextBtn) nextBtn.addEventListener('click', function () {
      if (shown >= totalSteps) return;
      gotoStep(shown + 1);
    });
    if (prevBtn) prevBtn.addEventListener('click', function () {
      if (shown <= 1) return;
      gotoStep(shown - 1);
    });

    paintSteps();
  }

  /* ---------- written question ---------- */
  var written = document.getElementById('written');
  if (written) {
    var wId = written.getAttribute('data-unit');
    var wState = load();
    var wUnit = unitState(wState, wId);
    var area = document.getElementById('w-answer');
    var saved = document.getElementById('w-saved');
    var passage = document.getElementById('w-passage');
    var saveTimer = null;

    /* word suggestions drawn from this lesson's own wording */
    var suggest = document.getElementById('w-suggest');
    var vocabEl = document.getElementById('w-vocab');
    var vocab = [];
    try { vocab = JSON.parse(vocabEl ? vocabEl.textContent : '[]') || []; } catch (e) { vocab = []; }
    var modelEl = document.getElementById('w-model');
    var modelText = '';
    try { modelText = JSON.parse(modelEl ? modelEl.textContent : '""') || ''; } catch (e) { modelText = ''; }
    var modelWords = modelText.split(/\s+/).filter(Boolean);

    function currentWord() {
      if (!area) return '';
      var upto = area.value.slice(0, area.selectionStart);
      var m = upto.match(/[\u0600-\u06FF]+$/);
      return m ? m[0] : '';
    }

    function normAr(t) {
      return String(t)
        .replace(/[\u064B-\u0652\u0670\u0640]/g, '')
        .replace(/[\u0623\u0625\u0622]/g, '\u0627')
        .replace(/\u0629/g, '\u0647')
        .replace(/\u0649/g, '\u064A');
    }

    /* the next words the booklet itself uses after what has been typed */
    function nextPhrases() {
      if (!area || modelWords.length < 2) return [];
      var upto = normAr(area.value.slice(0, area.selectionStart)).replace(/\s+/g, ' ').trim();
      if (!upto) return [];
      var typed = upto.split(' ').slice(-3);
      var out = [];
      for (var n = typed.length; n >= 1; n--) {
        var tail = typed.slice(-n).join(' ');
        for (var i = 0; i + n < modelWords.length; i++) {
          if (normAr(modelWords.slice(i, i + n).join(' ')) !== tail) continue;
          var nxt = modelWords.slice(i + n, i + n + 2).join(' ');
          if (nxt && out.indexOf(nxt) < 0) out.push(nxt);
          if (out.length >= 3) break;
        }
        if (out.length >= 3) break;
      }
      return out.slice(0, 3);
    }

    function hideSuggestions() {
      if (suggest) { suggest.hidden = true; suggest.innerHTML = ''; }
    }

    function paintSuggestions() {
      if (!suggest) return;
      var word = currentWord();
      var phrases = nextPhrases();
      var hits = [];
      if (word.length >= 2) {
        hits = vocab.filter(function (v) {
          if (normAr(v).indexOf(normAr(word)) === 0) return true;
          return normAr(v).split(' ').some(function (part) { return part.indexOf(normAr(word)) === 0; });
        }).slice(0, 4);
      } else if (!area.value.trim() && vocab.length) {
        hits = vocab.slice(0, 3);
      }
      if (!phrases.length && !hits.length) { hideSuggestions(); return; }
      suggest.innerHTML = '';
      phrases.forEach(function (ph) {
        var b = document.createElement('button');
        b.type = 'button';
        b.className = 'w-chip w-chip-next';
        b.textContent = ph;
        b.title = 'الكلمة التالية من نص الدرس';
        b.addEventListener('mousedown', function (ev) { ev.preventDefault(); });
        b.addEventListener('click', function () { insertPhrase(ph); });
        suggest.appendChild(b);
      });
      hits.forEach(function (h) {
        var b = document.createElement('button');
        b.type = 'button';
        b.className = 'w-chip';
        b.textContent = h;
        b.addEventListener('mousedown', function (ev) { ev.preventDefault(); });
        b.addEventListener('click', function () { insertWord(h); });
        suggest.appendChild(b);
      });
      suggest.hidden = false;
    }

    /* a continuation goes after the word just typed, it does not replace it */
    function insertPhrase(phrase) {
      if (!area) return;
      var start = area.selectionStart;
      var before = area.value.slice(0, start);
      var after = area.value.slice(start);
      var tail = after.match(/^[\u0600-\u06FF]*/)[0];
      var joined = before + phrase + ' ' + after.slice(tail.length);
      area.value = joined;
      var pos = (before + phrase + ' ').length;
      area.focus();
      area.setSelectionRange(pos, pos);
      wUnit.w = area.value;
      save(wState);
      if (saved) saved.hidden = false;
      hideSuggestions();
    }

    function insertWord(phrase) {
      if (!area) return;
      var start = area.selectionStart;
      var before = area.value.slice(0, start);
      var m = before.match(/[\u0600-\u06FF]+$/);
      var keepPart = m ? before.slice(0, before.length - m[0].length) : before;
      var tail = area.value.slice(start).match(/^[\u0600-\u06FF]*/)[0];
      var after = area.value.slice(start + tail.length);
      var joined = keepPart + phrase + ' ' + after;
      area.value = joined;
      var pos = (keepPart + phrase + ' ').length;
      area.focus();
      area.setSelectionRange(pos, pos);
      wUnit.w = area.value;
      save(wState);
      if (saved) saved.hidden = false;
      hideSuggestions();
    }

    if (area) {
      area.addEventListener('input', paintSuggestions);
      area.addEventListener('click', paintSuggestions);
      area.addEventListener('keyup', function (e) {
        if (e.key === 'Escape') hideSuggestions();
      });
      area.addEventListener('blur', function () { setTimeout(hideSuggestions, 150); });
      area.value = wUnit.w || '';
      area.addEventListener('input', function () {
        wUnit.w = area.value;
        if (saved) saved.hidden = true;
        clearTimeout(saveTimer);
        saveTimer = setTimeout(function () {
          save(wState);
          if (saved) saved.hidden = false;
        }, 500);
      });
      area.addEventListener('blur', function () { save(wState); if (saved) saved.hidden = false; });
    }

    var revealPassage = function () {
      if (passage) passage.hidden = false;
    };
    if ('IntersectionObserver' in window && passage) {
      var obs = new IntersectionObserver(function (entries) {
        entries.forEach(function (en) { if (en.isIntersecting) { revealPassage(); obs.disconnect(); } });
      }, { threshold: 0.35 });
      obs.observe(written);
    } else {
      revealPassage();
    }
    if (area) area.addEventListener('focus', revealPassage);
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
    var gate = document.getElementById('gate');
    var enter = document.getElementById('enter-quiz');
    var nextQ = document.getElementById('q-next');
    var posEl = document.getElementById('q-pos');
    var current = Math.min(Math.max(parseInt(us.qi, 10) || 0, 0), total - 1);

    function paint() {
      var t = unitPoints(us, total);
      scoreEl.textContent = t.answered ? ar(t.correct) + ' من ' + ar(total) : 'لم تجب بعد';
      if (barEl) barEl.style.width = Math.round(100 * t.answered / total) + '%';
      if (unitPtsEl) unitPtsEl.textContent = pts(t.points);
      if (t.answered >= total && resultEl) {
        var msg = t.correct === total ? 'إجابة كاملة، أتقنت هذا الدرس.' :
          (t.correct * 4 >= total * 3 ? 'مستوى جيد، راجع ما أخطأت فيه.' :
            (t.correct * 2 >= total ? 'تحتاج مراجعة هذا الدرس.' : 'أعد قراءة الدرس ثم أعد المحاولة.'));
        resultText.textContent = 'أجبت ' + ar(t.correct) + ' من ' + ar(total) + '، وحصلت على ' + pts(t.points) + '. ' + msg;
        resultEl.hidden = false;
      }
      us.best = Math.max(us.best || 0, t.correct);
      us.done = t.answered >= total;
      save(state);
    }

    function showQuestion(i) {
      current = Math.min(Math.max(i, 0), total - 1);
      us.qi = current;
      save(state);
      qs.forEach(function (q, k) { q.classList.toggle('current', k === current); });
      if (posEl) posEl.textContent = 'السؤال ' + ar(current + 1) + ' من ' + ar(total);
      var cur = qs[current];
      if (nextQ) {
        var answered = cur && cur.classList.contains('done');
        nextQ.disabled = !answered;
        nextQ.textContent = current === total - 1 ? 'أظهر النتيجة' : 'السؤال التالي';
      }
    }

    function mark(q, chosen, correct) {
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
      if (rec && rec.c != null) mark(q, rec.c, correct);
      opts.forEach(function (b, i) {
        b.addEventListener('click', function () {
          if (q.classList.contains('done')) return;
          us.a[qi] = { c: i, ok: i === correct };
          mark(q, i, correct);
          paint();
          if (nextQ) { nextQ.disabled = false; }
        });
      });
    });

    if (nextQ) nextQ.addEventListener('click', function () {
      if (current < total - 1) {
        showQuestion(current + 1);
        var el = qs[current];
        if (el) {
          var top = el.getBoundingClientRect().top + window.pageYOffset - 80;
          window.scrollTo({ top: top, behavior: 'smooth' });
        }
      } else if (resultEl) {
        resultEl.hidden = false;
        var top2 = resultEl.getBoundingClientRect().top + window.pageYOffset - 80;
        window.scrollTo({ top: top2, behavior: 'smooth' });
      }
    });

    if (again) {
      again.addEventListener('click', function () {
        us.a = {};
        us.done = false;
        us.qi = 0;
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
        showQuestion(0);
      });
    }

    /* the gate: the quiz opens only after the clip is watched and every step is read */
    var v = document.getElementById('video');
    var stepsTotal = parseInt((document.getElementById('steps') || {}).getAttribute
      ? document.getElementById('steps').getAttribute('data-total') : '0', 10) || 0;

    function watched() {
      if (!v) return true;
      var start = parseFloat(v.getAttribute('data-start') || '0');
      var end = parseFloat(v.getAttribute('data-end') || '0');
      var need = end ? end - start : 0;
      if (!need) return (us.v || 0) > 0;
      return (us.v || 0) >= need - 0.6;
    }
    function readAll() {
      if (!stepsTotal) return true;
      return (parseInt(us.s, 10) || 0) >= stepsTotal;
    }
    function updateGate() {
      var open = watched() && readAll();
      if (us.q) {
        quiz.hidden = false;
        if (writtenEl) writtenEl.hidden = false;
        if (gate) gate.hidden = true;
        showQuestion(current);
        return;
      }
      if (open) {
        if (gate) gate.hidden = false;
        quiz.hidden = true;
      } else {
        if (gate) gate.hidden = true;
        quiz.hidden = true;
      }
    }
    var writtenEl = document.getElementById('written-wrap') || document.getElementById('written');
    if (enter) enter.addEventListener('click', function () {
      us.q = 1;
      save(state);
      if (gate) gate.hidden = true;
      quiz.hidden = false;
      if (writtenEl) writtenEl.hidden = false;
      showQuestion(current);
      var t = quiz.getBoundingClientRect().top + window.pageYOffset - 70;
      window.scrollTo({ top: t, behavior: 'smooth' });
    });
    /* video: resume, mark watched, replay */
    if (v) {
      var vStart = parseFloat(v.getAttribute('data-start') || '0');
      var vEnd = parseFloat(v.getAttribute('data-end') || '0');
      var replay = document.getElementById('replay');
      var watchedEl = document.getElementById('watched');
      var resumed = false;

      function markWatched() {
        us.v = Math.max(us.v || 0, vEnd ? vEnd - vStart : v.duration || 0);
        save(state);
        if (watchedEl) watchedEl.textContent = 'تمت المشاهدة';
        updateGate();
      }

      v.addEventListener('loadedmetadata', function () {
        var dur = vEnd ? vEnd : v.duration;
        if (!resumed) {
          resumed = true;
          if (us.v && us.v > 5 && us.v < (dur - vStart) - 3) v.currentTime = vStart + us.v;
          else if (vStart > 0.2) v.currentTime = vStart;
        }
      });
      v.addEventListener('timeupdate', function () {
        if (vEnd && v.currentTime >= vEnd) { v.pause(); v.currentTime = Math.max(vStart, vEnd - 0.25); markWatched(); }
        if (!vEnd && v.duration && v.currentTime > v.duration * 0.9) markWatched();
      });
      v.addEventListener('ended', markWatched);
      if (replay) replay.addEventListener('click', function () {
        if (vStart > 0.2) v.currentTime = vStart;
        var p2 = v.play(); if (p2 && p2.catch) p2.catch(function () {});
      });
      if (watchedEl && us.v > 0) watchedEl.textContent = 'تمت المشاهدة';
    }

    document.addEventListener('lesson-progress', updateGate);
    updateGate();
    paint();
  }

  /* ---------- written question ---------- */
  var written = document.getElementById('written');
  if (written) {
    var wId = written.getAttribute('data-unit');
    var wState = load();
    var wUnit = unitState(wState, wId);
    var area = document.getElementById('w-answer');
    var saved = document.getElementById('w-saved');
    var passage = document.getElementById('w-passage');
    var saveTimer = null;

    /* word suggestions drawn from this lesson's own wording */
    var suggest = document.getElementById('w-suggest');
    var vocabEl = document.getElementById('w-vocab');
    var vocab = [];
    try { vocab = JSON.parse(vocabEl ? vocabEl.textContent : '[]') || []; } catch (e) { vocab = []; }
    var modelEl = document.getElementById('w-model');
    var modelText = '';
    try { modelText = JSON.parse(modelEl ? modelEl.textContent : '""') || ''; } catch (e) { modelText = ''; }
    var modelWords = modelText.split(/\s+/).filter(Boolean);

    function currentWord() {
      if (!area) return '';
      var upto = area.value.slice(0, area.selectionStart);
      var m = upto.match(/[\u0600-\u06FF]+$/);
      return m ? m[0] : '';
    }

    function normAr(t) {
      return String(t)
        .replace(/[\u064B-\u0652\u0670\u0640]/g, '')
        .replace(/[\u0623\u0625\u0622]/g, '\u0627')
        .replace(/\u0629/g, '\u0647')
        .replace(/\u0649/g, '\u064A');
    }

    /* the next words the booklet itself uses after what has been typed */
    function nextPhrases() {
      if (!area || modelWords.length < 2) return [];
      var upto = normAr(area.value.slice(0, area.selectionStart)).replace(/\s+/g, ' ').trim();
      if (!upto) return [];
      var typed = upto.split(' ').slice(-3);
      var out = [];
      for (var n = typed.length; n >= 1; n--) {
        var tail = typed.slice(-n).join(' ');
        for (var i = 0; i + n < modelWords.length; i++) {
          if (normAr(modelWords.slice(i, i + n).join(' ')) !== tail) continue;
          var nxt = modelWords.slice(i + n, i + n + 2).join(' ');
          if (nxt && out.indexOf(nxt) < 0) out.push(nxt);
          if (out.length >= 3) break;
        }
        if (out.length >= 3) break;
      }
      return out.slice(0, 3);
    }

    function hideSuggestions() {
      if (suggest) { suggest.hidden = true; suggest.innerHTML = ''; }
    }

    function paintSuggestions() {
      if (!suggest) return;
      var word = currentWord();
      var phrases = nextPhrases();
      var hits = [];
      if (word.length >= 2) {
        hits = vocab.filter(function (v) {
          if (normAr(v).indexOf(normAr(word)) === 0) return true;
          return normAr(v).split(' ').some(function (part) { return part.indexOf(normAr(word)) === 0; });
        }).slice(0, 4);
      } else if (!area.value.trim() && vocab.length) {
        hits = vocab.slice(0, 3);
      }
      if (!phrases.length && !hits.length) { hideSuggestions(); return; }
      suggest.innerHTML = '';
      phrases.forEach(function (ph) {
        var b = document.createElement('button');
        b.type = 'button';
        b.className = 'w-chip w-chip-next';
        b.textContent = ph;
        b.title = 'الكلمة التالية من نص الدرس';
        b.addEventListener('mousedown', function (ev) { ev.preventDefault(); });
        b.addEventListener('click', function () { insertPhrase(ph); });
        suggest.appendChild(b);
      });
      hits.forEach(function (h) {
        var b = document.createElement('button');
        b.type = 'button';
        b.className = 'w-chip';
        b.textContent = h;
        b.addEventListener('mousedown', function (ev) { ev.preventDefault(); });
        b.addEventListener('click', function () { insertWord(h); });
        suggest.appendChild(b);
      });
      suggest.hidden = false;
    }

    /* a continuation goes after the word just typed, it does not replace it */
    function insertPhrase(phrase) {
      if (!area) return;
      var start = area.selectionStart;
      var before = area.value.slice(0, start);
      var after = area.value.slice(start);
      var tail = after.match(/^[\u0600-\u06FF]*/)[0];
      var joined = before + phrase + ' ' + after.slice(tail.length);
      area.value = joined;
      var pos = (before + phrase + ' ').length;
      area.focus();
      area.setSelectionRange(pos, pos);
      wUnit.w = area.value;
      save(wState);
      if (saved) saved.hidden = false;
      hideSuggestions();
    }

    function insertWord(phrase) {
      if (!area) return;
      var start = area.selectionStart;
      var before = area.value.slice(0, start);
      var m = before.match(/[\u0600-\u06FF]+$/);
      var keepPart = m ? before.slice(0, before.length - m[0].length) : before;
      var tail = area.value.slice(start).match(/^[\u0600-\u06FF]*/)[0];
      var after = area.value.slice(start + tail.length);
      var joined = keepPart + phrase + ' ' + after;
      area.value = joined;
      var pos = (keepPart + phrase + ' ').length;
      area.focus();
      area.setSelectionRange(pos, pos);
      wUnit.w = area.value;
      save(wState);
      if (saved) saved.hidden = false;
      hideSuggestions();
    }

    if (area) {
      area.addEventListener('input', paintSuggestions);
      area.addEventListener('click', paintSuggestions);
      area.addEventListener('keyup', function (e) {
        if (e.key === 'Escape') hideSuggestions();
      });
      area.addEventListener('blur', function () { setTimeout(hideSuggestions, 150); });
      area.value = wUnit.w || '';
      area.addEventListener('input', function () {
        wUnit.w = area.value;
        if (saved) saved.hidden = true;
        clearTimeout(saveTimer);
        saveTimer = setTimeout(function () {
          save(wState);
          if (saved) saved.hidden = false;
        }, 500);
      });
      area.addEventListener('blur', function () { save(wState); if (saved) saved.hidden = false; });
    }

    var revealPassage = function () {
      if (passage) passage.hidden = false;
    };
    if ('IntersectionObserver' in window && passage) {
      var obs = new IntersectionObserver(function (entries) {
        entries.forEach(function (en) { if (en.isIntersecting) { revealPassage(); obs.disconnect(); } });
      }, { threshold: 0.35 });
      obs.observe(written);
    } else {
      revealPassage();
    }
    if (area) area.addEventListener('focus', revealPassage);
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
      scoreEl.textContent = t.answered ? ar(t.correct) + ' من ' + ar(total) : 'لم تجب بعد';
      if (barEl) barEl.style.width = Math.round(100 * t.answered / total) + '%';
      if (unitPtsEl) unitPtsEl.textContent = pts(t.points);
      if (t.answered >= total && resultEl) {
        var msg = t.correct === total ? 'إجابة كاملة، أتقنت هذا الدرس.' :
          (t.correct * 4 >= total * 3 ? 'مستوى جيد، راجع ما أخطأت فيه.' :
            (t.correct * 2 >= total ? 'تحتاج مراجعة هذا الدرس.' : 'أعد قراءة الدرس ثم أعد المحاولة.'));
        resultText.textContent = 'أجبت ' + ar(t.correct) + ' من ' + ar(total) + '، وحصلت على ' + pts(t.points) + '. ' + msg;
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

  /* ---------- progress card (year, subject, lecture) ---------- */
  var course = document.getElementById('course-progress');
  if (course) {
    var cstate = load();
    var map = (course.getAttribute('data-map') || '').split(',').filter(Boolean).map(function (pair) {
      var bits = pair.split(':');
      return { id: bits[0], n: parseInt(bits[1], 10) || 0 };
    });
    var lessonIds = (course.getAttribute('data-lessons') || '').split(',').filter(Boolean);
    if (!lessonIds.length) lessonIds = map.map(function (m) { return m.id; });
    var done = 0, points = 0, totalPoints = 0, firstOpen = null, lastHere = false;
    map.forEach(function (m) {
      var u = (cstate.units || {})[m.id] || { a: {} };
      var t = unitPoints(u, m.n);
      totalPoints += m.n * PER_Q + BONUS;
      points += t.points;
      if (t.answered >= m.n && m.n > 0 && lessonIds.indexOf(m.id) >= 0) done++;
      else if (!firstOpen) firstOpen = m.id;
      if (m.id === cstate.last) lastHere = true;
    });
    var pct = lessonIds.length ? Math.round(100 * done / lessonIds.length) : 0;
    var fill = document.getElementById('course-bar');
    if (fill) fill.style.width = pct + '%';
    var label = document.getElementById('course-label');
    if (label) {
      label.textContent = done
        ? 'الدروس المكتملة ' + ar(done) + ' من ' + ar(lessonIds.length)
        : 'لم تبدأ أي درس بعد';
    }
    var pEl = document.getElementById('course-points');
    var maxPoints = parseInt(course.getAttribute('data-max-points'), 10) || 0;
    if (pEl) {
      pEl.textContent = points
        ? ar(points) + ' من ' + ar(maxPoints) + ' نقطة'
        : 'لم تحصل على نقاط بعد';
    }
    var cont = document.getElementById('continue');
    if (cont) {
      var target = lastHere ? cstate.last : firstOpen;
      if (target) {
        cont.href = target + '.html';
        cont.hidden = false;
      }
    }
  }
})();
