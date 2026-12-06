(function () {
  var root = document.querySelector('.cab');
  if (!root) return;
  var V = JSON.parse(root.dataset.vector), TRAVEL = +root.dataset.travel, OPEN = +root.dataset.open, EASE = +root.dataset.ease;
  var reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  var name = root.querySelector('#cab-name');
  var note = root.querySelector('#cab-note'), status = root.querySelector('#cab-status'), again = root.querySelector('#rerun');
  var buttons = [].slice.call(root.querySelectorAll('.files button'));
  var dr = [].slice.call(root.querySelectorAll('.dr')).sort(function (a, b) { return a.dataset.drawer - b.dataset.drawer; }).map(function (g, i) {
    return { g: g, i: i, pos: 0, to: 0, front: g.querySelector('.front'), cards: g.querySelector('.cards'), lab: g.querySelector('.lab'), sh: root.querySelector('[data-sh="' + i + '"]') };
  });
  var cur = null, selected = -1, raf = 0;
  function empty(d) { return d.cards.hasAttribute('data-empty'); }
  function paint(d) {
    var t = 'translate(' + (V[0] * d.pos).toFixed(2) + ' ' + (V[1] * d.pos).toFixed(2) + ')';
    d.g.setAttribute('transform', t); if (d.sh) d.sh.setAttribute('transform', t);
  }
  function step() {
    raf = 0; var busy = false;
    dr.forEach(function (d) { var e = d.to - d.pos; if (Math.abs(e) > 0.05) { d.pos += e * EASE; busy = true; } else d.pos = d.to; paint(d); });
    if (busy) raf = requestAnimationFrame(step);
  }
  function setOpen(d, open) {
    if (open) { dr.forEach(function (o) { if (o !== d && o.to) setOpen(o, false); }); cur = d; }
    if (open && selected >= 0) light();
    d.to = open ? TRAVEL : 0; d.front.setAttribute('aria-expanded', String(open));
    if (reduce) { d.pos = d.to; paint(d); } else if (!raf) raf = requestAnimationFrame(step);
  }
  function light() {
    root.querySelectorAll('.dr .iso-solid[data-lit]').forEach(function (s) { s.removeAttribute('data-lit'); });
    cur.g.querySelectorAll('.file[data-i="' + selected + '"] .iso-solid').forEach(function (s) { s.setAttribute('data-lit', ''); });
  }
  function show(i) {
    if (!cur || !cur.to) setOpen(cur || dr[OPEN], true);
    selected = i;
    light();
    buttons.forEach(function (b) { b.setAttribute('aria-pressed', String(+b.dataset.i === i)); });
    var b = buttons[i];
    name.textContent = b.textContent;
    note.textContent = b.dataset.note;
  }
  dr.forEach(function (d) {
    d.front.addEventListener('click', function () { setOpen(d, !d.to); });
    d.front.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); setOpen(d, !d.to); } });
    d.g.querySelectorAll('.file').forEach(function (f) {
      f.addEventListener('click', function (e) { e.stopPropagation(); if (!d.to) setOpen(d, true); cur = d; show(+f.dataset.i); });
    });
  });
  buttons.forEach(function (b) { b.addEventListener('click', function () { show(+b.dataset.i); }); });
  again.addEventListener('click', function () {
    var next = dr.filter(empty)[0];
    if (!next) return;
    next.cards.removeAttribute('data-empty'); next.lab.style.display = ''; setOpen(next, true);
    status.textContent = root.dataset.status.replace('{n}', next.i + 1);
    if (!dr.filter(empty).length) { again.disabled = true; again.textContent = root.dataset.full; }
    if (selected >= 0) show(selected);
  });
  setOpen(dr[OPEN], true); show(0);
})();
