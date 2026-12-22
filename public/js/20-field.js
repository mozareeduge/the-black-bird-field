/* Flight field: the ink drawing is already in the HTML. This only moves it.
   - The nearest group follows the pointer by 3-6 px; the two behind it less and later. Text and marks never move.
   - The requestAnimationFrame loop runs only while something is still travelling, and stops when settled.
   - Off-screen, hidden tab, paused or reduced motion: still.
   - On touch, a mark answers on press (no delay to navigation) and the near ink leans towards it.
   data-motion on [data-field] mirrors the site state: "running" | "paused" | "reduced". */
(function () {
  var field = document.querySelector('[data-field]');
  if (!field || !window.tbbfMotion) return;
  var svgs = field.querySelectorAll('.ink-field svg');
  // near, middle, far: how far it goes (screen px) and how late it arrives (ms)
  var DEPTH = [['near', 6, 140], ['middle', 2.6, 300], ['far', 1.2, 460]];
  var layers = [];
  Array.prototype.forEach.call(svgs, function (svg) {
    DEPTH.forEach(function (d) {
      var g = svg.querySelector('[data-depth="' + d[0] + '"]');
      if (g) layers.push({ g: g, svg: svg, reach: d[1], tau: d[2], x: 0, y: 0 });
    });
  });
  var tx = 0, ty = 0, raf = 0, prev = 0, visible = true, state = 'on';

  function able() { return state === 'on' && visible && !document.hidden; }

  function still() {
    if (raf) { window.cancelAnimationFrame(raf); raf = 0; }
    layers.forEach(function (l) { l.x = l.y = 0; l.g.style.transform = ''; });
    tx = ty = 0;
  }

  function frame(now) {
    var dt = prev ? Math.min(50, now - prev) : 16, moving = false;
    prev = now;
    layers.forEach(function (l) {
      var box = l.svg.getBoundingClientRect();
      if (!box.width) return; // the other breakpoint's drawing
      var f = 1 - Math.exp(-dt / l.tau), unit = l.svg.viewBox.baseVal.width / box.width;
      var gx = tx * l.reach, gy = ty * l.reach * 0.7;
      l.x += (gx - l.x) * f;
      l.y += (gy - l.y) * f;
      if (Math.abs(gx - l.x) > 0.05 || Math.abs(gy - l.y) > 0.05) moving = true;
      else { l.x = gx; l.y = gy; }
      l.g.style.transform = 'translate(' + (l.x * unit).toFixed(2) + 'px,' + (l.y * unit).toFixed(2) + 'px)';
    });
    raf = moving ? window.requestAnimationFrame(frame) : 0;
  }

  function aim(clientX, clientY) {
    if (!able()) return;
    tx = Math.max(-1, Math.min(1, clientX / window.innerWidth * 2 - 1));
    ty = Math.max(-1, Math.min(1, clientY / window.innerHeight * 2 - 1));
    if (!raf) { prev = 0; raf = window.requestAnimationFrame(frame); }
  }

  function sync() {
    field.setAttribute('data-motion', state === 'reduced' ? 'reduced' : (able() ? 'running' : 'paused'));
    if (!able()) still();
  }

  window.addEventListener('pointermove', function (e) { if (e.pointerType !== 'touch') aim(e.clientX, e.clientY); }, { passive: true });
  field.addEventListener('focusin', function (e) {
    var a = e.target.closest('a.mark');
    if (a && a.matches(':focus-visible')) { var r = a.getBoundingClientRect(); aim(r.left + r.width / 2, r.top + r.height / 2); }
  });
  field.addEventListener('pointerdown', function (e) {
    var a = e.target.closest('a.mark');
    if (!a) return;
    a.setAttribute('data-pressed', '');
    if (e.pointerType === 'touch') aim(e.clientX, e.clientY);
  }, { passive: true });
  function release() {
    field.querySelectorAll('a[data-pressed]').forEach(function (a) { a.removeAttribute('data-pressed'); });
  }
  ['pointerup', 'pointercancel'].forEach(function (t) { window.addEventListener(t, release, { passive: true }); });
  window.addEventListener('pageshow', function () { release(); });
  document.addEventListener('visibilitychange', sync);
  if (window.IntersectionObserver) {
    new IntersectionObserver(function (entries) { visible = entries[entries.length - 1].isIntersecting; sync(); }).observe(field);
  }
  window.tbbfMotion.subscribe(function (s) { state = s; sync(); });
})();
