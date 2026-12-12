(function () {
  var AR = '٠١٢٣٤٥٦٧٨٩';
  function ar(n) {
    return String(n).replace(/[0-9]/g, function (d) { return AR[+d]; });
  }

  /* theme */
  var root = document.documentElement;
  var btn = document.getElementById('theme');
  function effective() {
    var set = root.getAttribute('data-theme');
    if (set) return set;
    return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  }
  if (btn) {
    btn.addEventListener('click', function () {
      var next = effective() === 'dark' ? 'light' : 'dark';
      root.setAttribute('data-theme', next);
      try { localStorage.setItem('theme', next); } catch (e) {}
      btn.textContent = next === 'dark' ? 'الوضع النهاري' : 'الوضع الليلي';
    });
    btn.textContent = effective() === 'dark' ? 'الوضع النهاري' : 'الوضع الليلي';
  }

  /* video slice */
  var v = document.getElementById('video');
  if (v) {
    var start = parseFloat(v.getAttribute('data-start') || '0');
    var end = parseFloat(v.getAttribute('data-end') || '0');
    var go = document.getElementById('play');
    v.addEventListener('loadedmetadata', function () {
      if (start > 0.2 && Math.abs(v.currentTime - start) > 0.4) v.currentTime = start;
    });
    v.addEventListener('timeupdate', function () {
      if (end && v.currentTime >= end) {
        v.pause();
        v.currentTime = Math.max(start, end - 0.25);
      }
    });
    if (go) {
      go.addEventListener('click', function () {
        if (start > 0.2) v.currentTime = start;
        var p = v.play();
        if (p && p.catch) p.catch(function () {});
        v.focus();
      });
    }
  }

  /* quiz */
  var quiz = document.getElementById('quiz');
  if (!quiz) return;
  var qs = Array.prototype.slice.call(quiz.querySelectorAll('.q'));
  var scoreEl = document.getElementById('score');
  var resultEl = document.getElementById('result');
  var resultText = document.getElementById('result-text');
  var again = document.getElementById('again');
  var total = qs.length;

  function answered() {
    return qs.filter(function (q) { return q.classList.contains('done'); }).length;
  }
  function correctCount() {
    return qs.filter(function (q) { return q.classList.contains('right'); }).length;
  }
  function paint() {
    var done = answered();
    scoreEl.textContent = ar(correctCount()) + ' من ' + ar(total);
    if (done === total && resultEl) {
      var c = correctCount();
      var msg;
      if (c === total) msg = 'أتقنت هذه المحطة.';
      else if (c * 4 >= total * 3) msg = 'فهمك جيد. راجع الأسئلة التي أخطأت فيها.';
      else if (c * 2 >= total) msg = 'تحتاج مراجعة سريعة، ثم أعد الاختبار.';
      else msg = 'أعد مشاهدة المحطة بهدوء، ثم أعد المحاولة.';
      resultText.textContent = 'أجبت ' + ar(c) + ' من ' + ar(total) + '. ' + msg;
      resultEl.hidden = false;
    }
  }

  qs.forEach(function (q) {
    var correct = parseInt(q.getAttribute('data-correct'), 10);
    var opts = Array.prototype.slice.call(q.querySelectorAll('.opt'));
    var why = q.querySelector('.why');
    opts.forEach(function (b, i) {
      b.addEventListener('click', function () {
        if (q.classList.contains('done')) return;
        q.classList.add('done');
        if (i === correct) {
          q.classList.add('right');
          b.classList.add('right');
        } else {
          b.classList.add('wrong');
          opts[correct].classList.add('right');
        }
        opts.forEach(function (o) { o.disabled = true; });
        if (why) why.hidden = false;
        paint();
      });
    });
  });

  if (again) {
    again.addEventListener('click', function () {
      qs.forEach(function (q) {
        q.classList.remove('done', 'right');
        Array.prototype.slice.call(q.querySelectorAll('.opt')).forEach(function (o) {
          o.classList.remove('right', 'wrong');
          o.disabled = false;
        });
        var why = q.querySelector('.why');
        if (why) why.hidden = true;
      });
      if (resultEl) resultEl.hidden = true;
      paint();
      quiz.scrollIntoView({ behavior: 'smooth', block: 'start' });
    });
  }
  paint();
})();
