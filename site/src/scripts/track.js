(function () {
  var root = document.querySelector('.track');
  if (!root) return;
  var VX = JSON.parse(root.dataset.vx), VZ = JSON.parse(root.dataset.vz), LIFT = +root.dataset.lift, GAP = +root.dataset.gap;
  var names = JSON.parse(root.dataset.names), MS = JSON.parse(root.dataset.ms), T = JSON.parse(root.dataset.text);
  function fill(t, v) { return t.replace(/\{(\w+)\}/g, function (_, k) { return v[k]; }); }
  var reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  var cart = root.querySelector('.cart'), live = root.querySelector('.live');
  var stateText = root.querySelector('[data-state-text]');
  var doors = [].slice.call(root.querySelectorAll('.door')), fronts = [].slice.call(root.querySelectorAll('.gf'));
  var radios = [].slice.call(root.querySelectorAll('input[name=state]'));
  var mv = root.querySelector('#mv'), statusEl = root.querySelector('#mv-status'), logEl = root.querySelector('#log'), curName = root.querySelector('#cur-name');
  var cur = +cart.dataset.start, sel = cur, busy = false, review = null;
  function sx(i) { return GAP * i + GAP / 2; }
  function gx(j) { return GAP * (j + 1); }
  function place(x) {
    cart.setAttribute('transform', 'translate(' + (VX[0] * x).toFixed(2) + ' ' + (VX[1] * x).toFixed(2) + ')');
    fronts.forEach(function (g, j) { var before = x > gx(j) + 14; var isBefore = g.compareDocumentPosition(cart) & Node.DOCUMENT_POSITION_FOLLOWING; if (before && !isBefore) live.insertBefore(g, cart); if (!before && isBefore) live.appendChild(g); });
  }
  function lift(j, h) { doors[j].setAttribute('transform', 'translate(' + (VZ[0] * h).toFixed(2) + ' ' + (VZ[1] * h).toFixed(2) + ')'); }
  function tween(ms, fn) {
    if (reduce || !ms) { fn(1); return Promise.resolve(); }
    return new Promise(function (done) { var t0 = performance.now(); (function f(t) { var p = Math.min(1, (t - t0) / ms); fn(p < 0.5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2); if (p < 1) requestAnimationFrame(f); else done(); })(t0); });
  }
  function hop(from, to, speed) {
    var j = Math.min(from, to), x0 = sx(from), x1 = sx(to);
    return tween(MS.lift * speed, function (e) { lift(j, LIFT * e); })
      .then(function () { return tween(MS.roll * speed, function (e) { place(x0 + (x1 - x0) * e); }); })
      .then(function () { return tween(MS.lift * speed, function (e) { lift(j, LIFT * (1 - e)); }); });
  }
  function lamp() {
    root.querySelectorAll('.lamp').forEach(function (l) { l.removeAttribute('data-lit'); });
    var l = root.querySelector('.stn[data-i="' + cur + '"] .lamp'); if (l) l.setAttribute('data-lit', '');
    radios.forEach(function (r, i) { r.parentNode.classList.toggle('here', i === cur); });
    stateText.textContent = fill(T.state, { state: names[cur] }); curName.textContent = names[cur];
  }
  function mark() {
    root.querySelectorAll('.bb, .pf').forEach(function (s) { s.removeAttribute('data-lit'); });
    root.querySelectorAll('.stn[data-i="' + sel + '"] .bb, .stn[data-i="' + sel + '"] .pf').forEach(function (s) { s.setAttribute('data-lit', ''); });
  }
  function say(t) { statusEl.textContent = t; }
  function addLog(a, b, text) {
    var e = root.querySelector('#log-empty'); if (e) e.remove();
    var li = document.createElement('li'), c = document.createElement('code');
    c.textContent = a + ' → ' + b; li.appendChild(c); li.appendChild(document.createTextNode(' ' + text)); logEl.appendChild(li);
  }
  function btn(text, cls, fn, disabled) { var b = document.createElement('button'); b.type = 'button'; b.textContent = text; b.className = cls; b.disabled = !!disabled; b.addEventListener('click', fn); return b; }
  function p(text) { var e = document.createElement('p'); e.textContent = text; return e; }
  function render() {
    mv.textContent = '';
    if (busy) { mv.appendChild(p(T.moving)); return; }
    if (review) {
      var ol = document.createElement('ol'); ol.className = 'steps';
      ol.innerHTML = '<li class="' + (review.done ? 'done' : '') + '"><b>1</b><span></span></li><li class="' + (review.done ? '' : 'wait') + '"><b>2</b><span></span></li>';
      ol.children[0].lastChild.textContent = review.done ? T.reviewDone : T.reviewRunning;
      ol.children[1].lastChild.textContent = review.done ? T.okWaiting : T.okAfter;
      mv.appendChild(ol);
      var row = document.createElement('div'); row.className = 'row';
      row.appendChild(btn(T.approve, 'again', function () { go(review.to, T.approved, true); }, !review.done));
      row.appendChild(btn(T.notYet, 'ghost', function () { review = null; say(fill(T.stayed, { state: names[cur] })); render(); }));
      mv.appendChild(row); return;
    }
    if (sel === cur) { mv.appendChild(p(T.here + (cur < names.length - 1 ? T.hereForward : '') + (cur > 0 ? T.hereBack : T.hereFirst))); return; }
    if (sel === cur + 1) { mv.appendChild(btn(fill(T.ask, { state: names[sel] }), 'again', function () { review = { to: sel, done: false }; say(T.reviewStarted); render(); setTimeout(function () { if (review) { review.done = true; say(T.reviewFinished); render(); } }, reduce ? 0 : MS.review); })); return; }
    if (sel > cur) { mv.appendChild(p(fill(T.skip, { state: names[cur], next: names[cur + 1] }))); return; }
    var lab = document.createElement('label'); lab.htmlFor = 'why'; lab.textContent = fill(T.why, { state: names[sel] });
    var inp = document.createElement('input'); inp.type = 'text'; inp.id = 'why'; inp.autocomplete = 'off';
    var go_ = btn(T.moveBack, 'again', function () { go(sel, inp.value.trim(), false); }, true);
    inp.addEventListener('input', function () { go_.disabled = !inp.value.trim(); });
    inp.addEventListener('keydown', function (e) { if (e.key === 'Enter' && inp.value.trim()) go(sel, inp.value.trim(), false); });
    mv.appendChild(lab); mv.appendChild(inp); mv.appendChild(go_);
  }
  async function go(to, text, forward) {
    var from = cur; busy = true; review = null; render(); say(fill(T.movingFrom, { from: names[from], to: names[to] }));
    for (var i = from; i !== to; i += to > from ? 1 : -1) { await hop(i, i + (to > from ? 1 : -1), Math.abs(to - from) > 1 ? MS.fastHop : 1); }
    cur = to; busy = false; lamp(); addLog(names[from], names[to], text);
    say(fill(T.arrived, { state: names[to] })); radios[to].checked = true; sel = to; mark(); render();
  }
  function pick(i) { sel = i; review = null; mark(); render(); }
  radios.forEach(function (r, i) { r.addEventListener('change', function () { if (r.checked && !busy) pick(i); }); });
  root.querySelectorAll('.stn').forEach(function (g) { g.addEventListener('click', function () { if (busy) return; var i = +g.dataset.i; radios[i].checked = true; pick(i); }); });
  place(sx(cur)); lamp(); mark(); render();
})();
