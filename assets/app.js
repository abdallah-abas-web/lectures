(function () {
  var AR = '٠١٢٣٤٥٦٧٨٩';
  /* progress is scoped to the course folder: u01 exists in every subject */
  var KEY = 'lectures.v1:' + ((document.documentElement.getAttribute('data-course')) || 'root');
  var PER_Q = 10, BONUS = 20;

  function ar(n) { return String(n).replace(/[0-9]/g, function (d) { return AR[+d]; }); }

  /* counts written as words: a circle for five reads as a zero at small sizes */
  var ONES_M = ['', 'واحد', 'اثنان', 'ثلاثة', 'أربعة', 'خمسة', 'ستة', 'سبعة', 'ثمانية', 'تسعة'];
  var ONES_F = ['', 'واحدة', 'اثنتان', 'ثلاث', 'أربع', 'خمس', 'ست', 'سبع', 'ثمان', 'تسع'];
  var TEEN_M = ['عشرة', 'أحد عشر', 'اثنا عشر', 'ثلاثة عشر', 'أربعة عشر', 'خمسة عشر', 'ستة عشر', 'سبعة عشر', 'ثمانية عشر', 'تسعة عشر'];
  var TEEN_F = ['عشر', 'إحدى عشرة', 'اثنتا عشرة', 'ثلاث عشرة', 'أربع عشرة', 'خمس عشرة', 'ست عشرة', 'سبع عشرة', 'ثماني عشرة', 'تسع عشرة'];
  var TENS = { 2: ['عشرون', 'عشرين'], 3: ['ثلاثون', 'ثلاثين'], 4: ['أربعون', 'أربعين'], 5: ['خمسون', 'خمسين'], 6: ['ستون', 'ستين'], 7: ['سبعون', 'سبعين'], 8: ['ثمانون', 'ثمانين'], 9: ['تسعون', 'تسعين'] };
  var HUND = { 1: 'مئة', 2: 'مئتان', 3: 'ثلاثمئة', 4: 'أربعمئة', 5: 'خمسمئة', 6: 'ستمئة', 7: 'سبعمئة', 8: 'ثمانمئة', 9: 'تسعمئة' };
  var ORD_M = ['', 'الأول', 'الثاني', 'الثالث', 'الرابع', 'الخامس', 'السادس', 'السابع', 'الثامن', 'التاسع', 'العاشر', 'الحادي عشر', 'الثاني عشر'];
  var ORD_F = ['', 'الأولى', 'الثانية', 'الثالثة', 'الرابعة', 'الخامسة', 'السادسة', 'السابعة', 'الثامنة', 'التاسعة', 'العاشرة', 'الحادية عشرة', 'الثانية عشرة'];

  function w(n, feminine, genitive) {
    n = Math.round(Number(n) || 0);
    if (n < 0 || n > 9999) return ar(n);
    if (n === 0) return 'صفر';
    if (n >= 1000) {
      var q = Math.floor(n / 1000), r = n % 1000;
      var head = q === 1 ? 'ألف' : q === 2 ? 'ألفان' : q <= 10 ? (feminine ? ONES_F : ONES_M)[q] + ' آلاف' : w(q) + ' ألف';
      return r ? head + ' و' + w(r, feminine, genitive) : head;
    }
    if (n >= 100) {
      var h = Math.floor(n / 100), rr = n % 100;
      var hh = HUND[h];
      if (h === 2 && genitive) hh = 'مئتين';
      return rr ? hh + ' و' + w(rr, feminine, genitive) : hh;
    }
    if (n >= 20) {
      var t = Math.floor(n / 10), u = n % 10;
      var tw = TENS[t][genitive ? 1 : 0];
      return u ? w(u, feminine, genitive) + ' و' + tw : tw;
    }
    if (n >= 11) return (feminine ? TEEN_F : TEEN_M)[n - 10];
    if (n === 10) return feminine ? 'عشر' : 'عشرة';
    if (n === 2 && genitive) return feminine ? 'اثنتين' : 'اثنين';
    return (feminine ? ONES_F : ONES_M)[n];
  }

  function ordw(n, feminine) {
    n = Math.round(Number(n) || 0);
    if (n >= 1 && n < ORD_M.length) return (feminine ? ORD_F : ORD_M)[n];
    return w(n, feminine);
  }
  function pts(n) {
    if (n === 1) return 'نقطة واحدة';
    if (n === 2) return 'نقطتان';
    if (n >= 3 && n <= 10) return w(n, true) + ' نقاط';
    return w(n) + ' نقطة';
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


  /* ---------- quiet feedback sounds ---------- */
  var SND = (function () {
    var me = document.currentScript;
    var base = me && me.src ? me.src.replace(/app\.js.*$/, '') : 'assets/';
    var FILES = { open: 'chip-open.wav', close: 'chip-close.wav', right: 'right.wav',
                  wrong: 'wrong.wav', next: 'next.wav', prev: 'prev.wav',
                  save: 'save.wav', reset: 'reset.wav' };
    var buf = {}, ctx = null, muted = false;
    function ac() {
      if (ctx) return ctx;
      var C = window.AudioContext || window.webkitAudioContext;
      if (!C) return null;
      try { ctx = new C(); } catch (e) { ctx = null; }
      return ctx;
    }
    function preload() {
      var c = ac();
      if (!c || !c.decodeAudioData || !window.fetch) return;
      Object.keys(FILES).forEach(function (k) {
        fetch(base + 'sound/' + FILES[k])
          .then(function (r) { return r.arrayBuffer(); })
          .then(function (b) {
            return new Promise(function (res, rej) { c.decodeAudioData(b, res, rej); });
          })
          .then(function (d) { buf[k] = d; })
          .catch(function () {});
      });
    }
    function unlock() {
      var c = ac();
      if (!c) return;
      if (c.state === 'suspended' && c.resume) c.resume();
    }
    /* iOS will not play before a gesture: the first tap unlocks, files are already decoded */
    ['pointerdown', 'touchstart', 'keydown'].forEach(function (ev) {
      document.addEventListener(ev, unlock, { once: true, passive: true });
    });
    preload();
    function play(name) {
      if (muted) return;
      var c = ac();
      if (!c) return;
      if (c.state === 'suspended' && c.resume) c.resume();
      var b = buf[name];
      if (!b) return;
      try {
        var src = c.createBufferSource(); src.buffer = b;
        var g = c.createGain(); g.gain.value = 0.6;
        src.connect(g); g.connect(c.destination); src.start(0);
      } catch (e) {}
    }
    return { play: play, mute: function (v) { muted = !!v; } };
  })();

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

  /* sound toggle, remembered with the rest of the saved state */
  var sndBtn = document.getElementById('sound');
  function soundState() {
    if (!sndBtn) return;
    var on = load().sound !== false;
    sndBtn.classList.toggle('on', on);
    sndBtn.setAttribute('aria-pressed', on ? 'true' : 'false');
    SND.mute(!on);
  }
  soundState();
  if (sndBtn) {
    sndBtn.addEventListener('click', function () {
      var st = load();
      st.sound = st.sound === false;
      save(st);
      soundState();
      if (st.sound) SND.play('open');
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
      SND.play('reset');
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
      SND.play('save');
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
      SND.play(a.hidden ? 'close' : 'open');
    });
  });

  document.addEventListener('click', function (e) {
    var el = e.target.closest ? e.target.closest('.term') : null;
    if (!el) return;
    var m = el.querySelector('.meaning');
    if (!m) return;
    m.hidden = !m.hidden;
    el.setAttribute('aria-expanded', m.hidden ? 'false' : 'true');
    SND.play(m.hidden ? 'close' : 'open');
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
      if (countEl) countEl.textContent = 'الخطوة ' + ordw(shown, true) + ' من ' + w(totalSteps, false, true);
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
      SND.play('next');
      gotoStep(shown + 1);
    });
    if (prevBtn) prevBtn.addEventListener('click', function () {
      if (shown <= 1) return;
      SND.play('prev');
      gotoStep(shown - 1);
    });

    paintSteps();
  }

  /* ---------- memorisation drill ---------- */
  (function () {
    var box = document.getElementById('drill');
    if (!box) return;
    var uid = box.getAttribute('data-unit');
    var listEl = document.getElementById('drill-list');
    var nowEl = document.getElementById('drill-now');
    var slotsEl = document.getElementById('drill-slots');
    var input = document.getElementById('drill-input');
    var submit = document.getElementById('drill-submit');
    var resultEl = document.getElementById('drill-result');
    var workEl = document.getElementById('drill-work');
    var finalWrap = document.getElementById('drill-final-wrap');
    var finalInput = document.getElementById('drill-final-input');
    var finalBtn = document.getElementById('drill-final');
    var scoreEl = document.getElementById('drill-score');
    var revealBtn = document.getElementById('drill-reveal');
    var answerEl = document.getElementById('drill-answer');

    var sents = [];
    try { sents = JSON.parse(document.getElementById('drill-sentences').textContent) || []; } catch (e) { sents = []; }
    if (!sents.length) return;

    var st = load();
    var unit = unitState(st, uid);
    unit.drill = unit.drill || { done: {}, at: 0 };

    function norm(t) {
      return String(t)
        .replace(/[\u064B-\u0652\u0670\u0640]/g, '')
        .replace(/[\u0623\u0625\u0622]/g, '\u0627')
        .replace(/\u0649/g, '\u064A')
        .replace(/[^\u0621-\u064A0-9\s]/g, ' ')
        .replace(/\s+/g, ' ')
        .trim();
    }
    function stem(w) { return w.replace(/^\u0627\u0644/, ''); }
    function words(t) { return norm(t).split(' ').filter(Boolean); }
    function stems(t) { return words(t).map(stem); }

    function paintList() {
      listEl.innerHTML = '';
      sents.forEach(function (s, i) {
        var li = document.createElement('li');
        var open = i === unit.drill.at && !unit.drill.done[i];
        li.className = 'drill-item' + (unit.drill.done[i] ? ' done' : '') + (open ? ' open' : '');
        var n = document.createElement('span');
        n.className = 'd-num';
        n.textContent = ordw(i + 1);
        var body = document.createElement('span');
        body.className = 'd-body';
        if (unit.drill.done[i]) {
          body.textContent = s;
        } else if (open) {
          body.textContent = 'الجملة الحالية';
        } else {
          body.textContent = 'مقفلة';
        }
        li.appendChild(n);
        li.appendChild(body);
        listEl.appendChild(li);
      });
    }

    function paintSlots() {
      var i = unit.drill.at;
      var s = sents[i];
      if (!s) return;
      var ws = s.split(/\s+/);
      nowEl.textContent = 'الجملة ' + ordw(i + 1, true) + ' من ' + w(sents.length, true, true);
      slotsEl.innerHTML = '';
      ws.forEach(function (w, k) {
        var sp = document.createElement('span');
        if (k === 0) {
          sp.className = 'slot slot-first';
          sp.textContent = w;
        } else {
          sp.className = 'slot';
          sp.textContent = '…';
        }
        slotsEl.appendChild(sp);
      });
    }

    function markWord(ok) { return ok ? 'ok' : 'bad'; }

    function check(sentence, typed) {
      var model = words(sentence), mine = words(typed);
      var ms = stems(sentence), ts = stems(typed);
      var out = [];
      var n = Math.max(model.length, mine.length);
      var right = 0;
      for (var i = 0; i < n; i++) {
        var m = model[i], t = mine[i];
        if (m && t && ms[i] === ts[i]) { out.push({ w: t, s: 'ok' }); right++; }
        else if (m && t) out.push({ w: t, s: 'bad', want: m });
        else if (t) out.push({ w: t, s: 'bad', want: '' });
        else out.push({ w: m, s: 'miss' });
      }
      return { marks: out, right: right, total: model.length };
    }

    function showResult(res, sentence) {
      resultEl.innerHTML = '';
      var your = document.createElement('p');
      your.className = 'drill-line';
      your.appendChild(document.createTextNode('ما كتبته: '));
      res.marks.forEach(function (m) {
        var sp = document.createElement('span');
        sp.className = 'mk mk-' + m.s;
        sp.textContent = m.w + ' ';
        if (m.s === 'miss') sp.textContent = '… ';
        your.appendChild(sp);
      });
      var good = document.createElement('p');
      good.className = 'drill-line drill-good';
      good.textContent = 'الصواب: ' + sentence;
      var sum = document.createElement('p');
      sum.className = 'drill-sum';
      var pc = res.total ? Math.round(res.right * 100 / res.total) : 0;
      sum.textContent = 'أصبت ' + w(res.right, true) + ' كلمات من ' + w(res.total, true, true) + '، والنسبة ' + w(pc, true) + ' بالمئة.';
      resultEl.appendChild(your);
      resultEl.appendChild(good);
      resultEl.appendChild(sum);
      resultEl.hidden = false;
      SND.play(res.right * 2 >= res.total ? 'right' : 'wrong');
    }

    function next() {
      var i = unit.drill.at;
      unit.drill.done[i] = 1;
      unit.drill.at = i + 1;
      save(st);
      input.value = '';
      resultEl.hidden = true;
      if (unit.drill.at >= sents.length) {
        workEl.hidden = true;
        finalWrap.hidden = false;
      } else {
        paintSlots();
      }
      paintList();
    }

    if (submit) {
      submit.addEventListener('click', function () {
        var i = unit.drill.at;
        var s = sents[i];
        if (!s) return;
        if (resultEl.hidden) {
          if (!input.value.trim()) return;
          var res = check(s, input.value);
          showResult(res, s);
          submit.textContent = 'الجملة التالية';
          SND.play('save');
        } else {
          submit.textContent = 'صحح';
          next();
        }
      });
    }

    if (finalBtn) {
      finalBtn.addEventListener('click', function () {
        var all = words(sents.join(' '));
        var mine = words(finalInput.value);
        var hit = 0;
        all.forEach(function (w, i) { if (mine[i] === w) hit++; });
        var pct = all.length ? Math.round(100 * hit / all.length) : 0;
        scoreEl.textContent = 'طابقت ' + w(pct, true) + ' في المئة من كلمات الجواب.';
        scoreEl.hidden = false;
        SND.play(pct >= 70 ? 'right' : 'wrong');
      });
    }

    if (revealBtn) {
      revealBtn.addEventListener('click', function () {
        answerEl.hidden = !answerEl.hidden;
        revealBtn.textContent = answerEl.hidden ? 'أظهر الجواب كامل' : 'أخف الجواب كامل';
        SND.play(answerEl.hidden ? 'close' : 'open');
      });
    }

    if (unit.drill.at >= sents.length) {
      workEl.hidden = true;
      finalWrap.hidden = false;
    } else {
      paintSlots();
    }
    paintList();
  })();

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
      scoreEl.textContent = t.answered ? w(t.correct) + ' من ' + w(total, false, true) : 'لم تجب بعد';
      if (barEl) barEl.style.width = Math.round(100 * t.answered / total) + '%';
      if (unitPtsEl) unitPtsEl.textContent = pts(t.points);
      if (t.answered >= total && resultEl) {
        var msg = t.correct === total ? 'إجابة كاملة، أتقنت هذا الدرس.' :
          (t.correct * 4 >= total * 3 ? 'مستوى جيد، راجع ما أخطأت فيه.' :
            (t.correct * 2 >= total ? 'تحتاج مراجعة هذا الدرس.' : 'أعد قراءة الدرس ثم أعد المحاولة.'));
        resultText.textContent = 'أجبت ' + w(t.correct) + ' من ' + w(total, false, true) + '، وحصلت على ' + pts(t.points) + '. ' + msg;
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
      if (posEl) posEl.textContent = 'السؤال ' + ordw(current + 1) + ' من ' + w(total, false, true);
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
          SND.play(i === correct ? 'right' : 'wrong');
          mark(q, i, correct);
          paint();
          if (nextQ) { nextQ.disabled = false; }
        });
      });
    });

    if (nextQ) nextQ.addEventListener('click', function () {
      SND.play('next');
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
        ? 'الدروس المكتملة ' + w(done) + ' من ' + w(lessonIds.length, false, true)
        : 'لم تبدأ أي درس بعد';
    }
    var pEl = document.getElementById('course-points');
    var maxPoints = parseInt(course.getAttribute('data-max-points'), 10) || 0;
    if (pEl) {
      pEl.textContent = points
        ? w(points) + ' من ' + w(maxPoints, false, true) + ' نقطة'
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
