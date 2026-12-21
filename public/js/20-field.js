/* Flight field: draws the flock (plate(0) of the design prototype) into [data-field] .flock and moves only the birds.
   - Text and red marks never move. The flock is decorative (aria-hidden); every title is a plain link in the HTML.
   - data-motion on [data-field]: "running" | "paused" | "reduced". CSS has no animation at all, so with JS off or
     prefers-reduced-motion nothing ever moves; with reduced motion a still flock is drawn and no frame loop starts.
   - Birds ease toward the pointer over 240 ms (exponential approach, so a new pointer position simply re-aims the
     running transition: a new action interrupts the previous one) plus a slow idle drift.
   - Hidden tab: the requestAnimationFrame loop is cancelled and data-motion becomes "paused"; it resumes when the tab is
     visible again unless the visitor pressed "Pause birds". */
(function () {
  var field = document.querySelector('[data-field]');
  if (!field) return;
  var holder = field.querySelector('.flock');
  var toggle = field.querySelector('[data-motion-toggle]');
  if (!holder) return;

  // ---- plate(0): 3,550 bird shapes on a 1440 x 940 frame, two tones (same seed and formulas as the prototype) ----------
  function plate() {
    var seed = 837;
    function rnd() { seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0; return seed / 4294967296; }
    function gauss() { return rnd() + rnd() + rnd() + rnd() - 2; }
    var sin = Math.sin, cos = Math.cos, p = '', q = '';
    for (var i = 0; i < 3550; i++) {
      var u = rnd(), t = u * 1.35 - 0.26, z = gauss(), x = 235 + t * 1310 + gauss() * 36,
          y = 633 - 385 * t + 133 * sin(t * 5.7 + 0.3) + 47 * sin(t * 11.5 + 0.2),
          b = 31 + 106 * Math.pow(sin(5 * t - 0.3), 2);
      y += z * b + 20 * sin(t * 17 + 2 * z);
      x += z * 36;
      if (x < 570 && y < 560 || y > 866 || y < 90) continue;
      var a = rnd() * 1.7 - 1.1, s = (0.7 + Math.pow(rnd(), 4) * 5.8) * (1 + 0.5 * z), h = 0.3 + rnd() * 0.8;
      if (i % 181 === 0) s = 13;
      var ca = cos(a), sa = sin(a);
      var v = function (l, k) { return Math.round(x + s * (l * ca - k * sa)) + ' ' + Math.round(y + s * (l * sa + k * ca)) + ' '; };
      var d = 'M' + v(-1, -h) + 'Q' + v(-0.32, -h * 0.8) + v(0, 0) + 'Q' + v(0.44, -h) + v(1, -h * 0.96) +
              'Q' + v(0.34, -h * 0.41) + v(0, 0.41) + 'Q' + v(-0.44, -h * 0.75) + v(-1, -h) + 'Z';
      if (i % 3) p += d; else q += d;
    }
    return [[q, '#716E63'], [p, '#161714']];
  }

  var layers = plate();
  holder.innerHTML = layers.map(function (l) {
    return '<svg viewBox="0 0 1440 940" focusable="false"><path fill="' + l[1] + '" d="' + l[0] + '"/></svg>';
  }).join('');
  var svgs = holder.querySelectorAll('svg');

  // ---- motion state -------------------------------------------------------------------------------------------------
  var reduceMq = window.matchMedia ? window.matchMedia('(prefers-reduced-motion: reduce)') : null;
  var reduced = !!(reduceMq && reduceMq.matches);
  var userPaused = false, raf = 0, prev = 0, time = 0, tx = 0, ty = 0, X = 0, Y = 0;

  function label() {
    if (!toggle) return;
    toggle.textContent = userPaused ? toggle.getAttribute('data-label-resume') : toggle.getAttribute('data-label-pause');
    toggle.setAttribute('aria-pressed', userPaused ? 'true' : 'false');
  }

  function still() {
    for (var i = 0; i < svgs.length; i++) svgs[i].style.transform = 'none';
  }

  function frame(now) {
    raf = requestAnimationFrame(frame);
    var dt = prev ? Math.min(50, now - prev) : 16;
    prev = now;
    time += dt * 0.00045;
    var f = 1 - Math.exp(-dt / 240);
    X += (tx - X) * f;
    Y += (ty - Y) * f;
    for (var i = 0; i < svgs.length; i++) {
      var a = time * (1 + i * 0.36) + i;
      svgs[i].style.transform = 'translate3d(' + (X * (20 + i * 19) + Math.sin(a) * 16).toFixed(2) + 'px,' +
        (Y * 23 + Math.cos(a * 1.6) * 11).toFixed(2) + 'px,0) rotate(' + (Math.sin(a) * 1.3).toFixed(3) + 'deg)';
    }
  }

  function sync() {
    var run = !reduced && !userPaused && !document.hidden;
    field.setAttribute('data-motion', reduced ? 'reduced' : (run ? 'running' : 'paused'));
    if (run && !raf) { prev = 0; raf = requestAnimationFrame(frame); }
    else if (!run && raf) { cancelAnimationFrame(raf); raf = 0; }
    if (reduced) still();
  }

  window.addEventListener('pointermove', function (e) {
    tx = e.clientX / window.innerWidth - 0.5;
    ty = e.clientY / window.innerHeight - 0.5;
  }, { passive: true });
  document.addEventListener('visibilitychange', sync);
  if (toggle) toggle.addEventListener('click', function () { userPaused = !userPaused; label(); sync(); });
  if (reduceMq) {
    var onReduce = function (e) { reduced = e.matches; sync(); };
    if (reduceMq.addEventListener) reduceMq.addEventListener('change', onReduce); else if (reduceMq.addListener) reduceMq.addListener(onReduce);
  }

  label();
  sync();
})();
