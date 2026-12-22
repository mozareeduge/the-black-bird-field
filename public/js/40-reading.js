/* Writing and Research views. Progressive enhancement only: every view, link and the citation work without this file.
   1. Source: "Source 01" ([data-source-open]) opens dialog#source-01. Escape, "Back to the line" and a click outside close it and
      focus returns to the control that opened it.
   2. Dissolve: links between views (a[href^="#"] inside .view) fade the page out and in over 320 ms (160 + 160); with reduced
      motion the view changes immediately. A new action interrupts the one before. "Read in Persian" (href #poem-1, data-view
      "reading") shows the Reading view; without this script it goes straight to the poem in the edition.
   3. Deep links: a URL with #id lands on that target on first load, even when web fonts or images change the page height
      after the browser has already scrolled. The correction stops for good as soon as the reader scrolls (wheel, scrollbar
      or any other way), touches, presses a key or a mouse button, or follows another anchor.
   4. The dots beside "Source 01" thin once when the mark is focused or pointed at, and stay thinned.
   5. "Contents ↑" ([data-to-contents]) is shown only while the reader is inside the frozen edition. */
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
    if (!a || !(a.closest('.view') || a.hasAttribute('data-to-contents')) || a.hasAttribute('data-source-open') || a.hasAttribute('data-source-close')) return;
    var id = a.getAttribute('data-view') || decodeURIComponent(a.getAttribute('href').slice(1));
    if (!id || !document.getElementById(id)) return;
    e.preventDefault();
    dissolve(id);
  });

  /* ---- 3. Deep links on first load ----------------------------------------------------------------------------- */
  if (location.hash.length > 1 && location.hash !== '#source-01') {
    var target = null;
    try { target = document.getElementById(decodeURIComponent(location.hash.slice(1))); } catch (err) { target = null; }
    if (target) {
      var moved = false, expected = null, timers = [], i;
      var takeover = ['wheel', 'touchstart', 'keydown', 'mousedown', 'pointerdown', 'hashchange', 'popstate'];
      var stop = function () {
        if (moved) return;
        moved = true;
        timers.forEach(clearTimeout);
        window.removeEventListener('load', again);
        window.removeEventListener('scroll', onScroll);
        takeover.forEach(function (n) { window.removeEventListener(n, stop); });
      };
      var onScroll = function () { if (expected !== null && Math.abs(window.pageYOffset - expected) > 4) stop(); };
      var again = function () {
        if (moved) return;
        target.scrollIntoView({ block: 'start', inline: 'nearest', behavior: 'auto' });
        expected = window.pageYOffset;
      };
      takeover.forEach(function (n) { window.addEventListener(n, stop, { passive: true }); });
      window.addEventListener('scroll', onScroll, { passive: true });
      window.addEventListener('load', again);
      if (document.fonts && document.fonts.ready) document.fonts.ready.then(again);
      for (i = 1; i <= 3; i++) timers.push(setTimeout(again, i * 400));
      again();
    }
  }

  /* ---- 4. The dots beside Source 01 thin once ------------------------------------------------------------------ */
  Array.prototype.forEach.call(document.querySelectorAll('.frog-mark'), function (mark) {
    var stage = mark.closest('.frog-stage');
    function thin() { if (stage) stage.classList.add('is-thinned'); }
    mark.addEventListener('focus', thin);
    mark.addEventListener('pointerenter', thin);
  });

  /* ---- 5. Contents control, only inside the edition ------------------------------------------------------------ */
  var back = document.querySelector('[data-to-contents]');
  var edition = document.getElementById('edition');
  if (back && edition && 'IntersectionObserver' in window) {
    new IntersectionObserver(function (entries) {
      back.classList.toggle('is-on', entries[0].isIntersecting);
    }, { rootMargin: '-40% 0px -40% 0px' }).observe(edition);
  }
})();
