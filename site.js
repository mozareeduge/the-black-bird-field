/* 10-menu.js */
/* Flight menu: "Menu +" opens the <dialog> menu; "Close ×", Escape, a backdrop click or following a link close it.
   Focus is trapped inside while open and returns to "Menu +" on close; aria-expanded stays in sync.
   Without this script the header nav stays visible (see 10-base.css: only html.js hides it on narrow screens). */
(function () {
  var root = document.documentElement;
  root.classList.add('js');

  var dialog = document.querySelector('[data-menu]');
  var opener = document.querySelector('[data-menu-open]');
  if (!dialog || !opener || typeof dialog.showModal !== 'function') {
    root.classList.remove('js'); // no <dialog> support: keep the plain nav
    return;
  }

  var FOCUSABLE = 'a[href],button:not([disabled]),[tabindex]:not([tabindex="-1"])';

  function open() {
    if (dialog.open) return;
    dialog.showModal();
    opener.setAttribute('aria-expanded', 'true');
    var first = dialog.querySelector('[data-menu-close]');
    if (first) first.focus();
  }

  function close(restore) {
    if (dialog.open) dialog.close();
    opener.setAttribute('aria-expanded', 'false');
    if (restore !== false) opener.focus();
  }

  opener.addEventListener('click', open);
  dialog.querySelectorAll('[data-menu-close]').forEach(function (b) { b.addEventListener('click', function () { close(); }); });
  dialog.querySelectorAll('a').forEach(function (a) { a.addEventListener('click', function () { close(false); }); });

  // Escape fires "cancel": close ourselves so focus is restored deterministically.
  dialog.addEventListener('cancel', function (e) { e.preventDefault(); close(); });
  // Native dialogs also close for other reasons (form method=dialog); keep aria-expanded honest.
  dialog.addEventListener('close', function () { opener.setAttribute('aria-expanded', 'false'); });
  // Click on the backdrop (the dialog element itself, outside .menu-inner content).
  dialog.addEventListener('click', function (e) { if (e.target === dialog) close(); });

  // Trap Tab inside the dialog.
  dialog.addEventListener('keydown', function (e) {
    if (e.key !== 'Tab') return;
    var items = Array.prototype.filter.call(dialog.querySelectorAll(FOCUSABLE), function (el) { return el.offsetParent !== null || el === document.activeElement; });
    if (!items.length) return;
    var first = items[0], last = items[items.length - 1];
    if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
    else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
  });

  // Widening past the narrow breakpoint while open: the menu is no longer reachable, so close it.
  if (window.matchMedia) {
    var mq = window.matchMedia('(min-width:861px)');
    var onChange = function (e) { if (e.matches && dialog.open) close(false); };
    if (mq.addEventListener) mq.addEventListener('change', onChange); else if (mq.addListener) mq.addListener(onChange);
  }
})();

;
/* 20-field.js */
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

;
/* 40-reading.js */
/* Writing and Research views. Progressive enhancement only: every view, link and the citation work without this file.
   1. Source: "Source 01" ([data-source-open]) opens dialog#source-01. Escape, "Back to poem" and a click outside close it and
      focus returns to the control that opened it.
   2. Dissolve: links between views (a[href^="#"] inside .view) fade the page out and in over 320 ms (160 + 160); with reduced
      motion the view changes immediately. A new action interrupts the one before. "Read in Persian" (href #poem-1, data-view
      "reading") shows the Reading view; without this script it goes straight to the poem in the edition.
   3. Deep links: a URL with #id lands on that target on first load, even when web fonts or images change the page height
      after the browser has already scrolled (it scrolls again until the visitor scrolls or touches the page). */
(function () {
  var main = document.getElementById('main');
  if (!main) return;
  var mq = window.matchMedia ? window.matchMedia('(prefers-reduced-motion: reduce)') : null;
  function reduced() { return !!(mq && mq.matches); }

  /* ---- 1. Source dialog ---------------------------------------------------------------------------------------- */
  var dlg = document.getElementById('source-01');
  var openers = Array.prototype.slice.call(document.querySelectorAll('[data-source-open]'));
  var lastOpener = null;

  if (dlg && typeof dlg.showModal === 'function') {
    var openSource = function (from) {
      if (from) lastOpener = from;
      if (!dlg.open) dlg.showModal();
      openers.forEach(function (o) { o.setAttribute('aria-expanded', 'true'); });
    };
    var closeSource = function () {
      if (dlg.open) dlg.close();
      openers.forEach(function (o) { o.removeAttribute('aria-expanded'); });
      var back = lastOpener || openers[0];
      if (back) back.focus();
    };
    openers.forEach(function (o) {
      o.addEventListener('click', function (e) { e.preventDefault(); openSource(o); });
    });
    Array.prototype.forEach.call(dlg.querySelectorAll('[data-source-close]'), function (b) {
      b.addEventListener('click', function (e) { e.preventDefault(); closeSource(); });
    });
    dlg.addEventListener('cancel', function (e) { e.preventDefault(); closeSource(); });
    dlg.addEventListener('click', function (e) {
      if (e.target !== dlg) return;
      var r = dlg.getBoundingClientRect();
      if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) closeSource();
    });
    if (location.hash === '#source-01' && openers.length) openSource(openers[0]);
  }

  /* ---- 2. Dissolve between views ------------------------------------------------------------------------------- */
  var HALF = 160, timer = 0;

  function land(id, push) {
    var t = document.getElementById(id);
    if (!t) return;
    if (push && window.history && history.pushState) history.pushState(null, '', '#' + id);
    t.scrollIntoView({ block: 'start', inline: 'nearest' });
    if (!t.hasAttribute('tabindex')) t.setAttribute('tabindex', '-1');
    try { t.focus({ preventScroll: true }); } catch (err) { t.focus(); }
  }

  function dissolve(id) {
    clearTimeout(timer);
    if (reduced()) { main.classList.remove('is-fading'); land(id, true); return; }
    if (main.classList.contains('is-fading')) { land(id, true); main.classList.remove('is-fading'); return; }
    main.classList.add('is-fading');
    timer = setTimeout(function () { land(id, true); main.classList.remove('is-fading'); }, HALF);
  }

  main.addEventListener('click', function (e) {
    if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    var a = e.target.closest ? e.target.closest('a[href^="#"]') : null;
    if (!a || !a.closest('.view') || a.hasAttribute('data-source-open') || a.hasAttribute('data-source-close')) return;
    var id = a.getAttribute('data-view') || decodeURIComponent(a.getAttribute('href').slice(1));
    if (!id || !document.getElementById(id)) return;
    e.preventDefault();
    dissolve(id);
  });

  /* ---- 3. Deep links on first load ----------------------------------------------------------------------------- */
  if (location.hash.length > 1 && location.hash !== '#source-01') {
    var target = null, moved = false, i;
    try { target = document.getElementById(decodeURIComponent(location.hash.slice(1))); } catch (err) { target = null; }
    if (target) {
      var stop = function () { moved = true; };
      ['wheel', 'touchstart', 'keydown', 'mousedown'].forEach(function (n) { window.addEventListener(n, stop, { passive: true, once: true }); });
      var again = function () { if (!moved) target.scrollIntoView({ block: 'start', inline: 'nearest' }); };
      window.addEventListener('load', again);
      if (document.fonts && document.fonts.ready) document.fonts.ready.then(again);
      for (i = 1; i <= 3; i++) setTimeout(again, i * 400);
      again();
    }
  }
})();
