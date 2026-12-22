/* Broken-ink drawings: no arrival on history restore, one response to pointer, focus or touch on the near lines.
   The movement itself is a CSS transition in 15-ink.css; nothing here runs a frame loop. */
(function () {
  var root = document.documentElement;
  function arrived() { root.setAttribute('data-arrived', ''); }
  var nav = window.performance && performance.getEntriesByType ? performance.getEntriesByType('navigation')[0] : null;
  if (nav && nav.type === 'back_forward') arrived(); else window.setTimeout(arrived, 600);
  window.addEventListener('pageshow', function (e) { if (e.persisted) arrived(); });

  var drawings = Array.prototype.slice.call(document.querySelectorAll('.ink-drawing'));
  if (!drawings.length || !window.tbbfMotion) return;
  var seen = new Set(drawings);

  function able(d) { return seen.has(d) && !document.hidden && window.tbbfMotion.get() === 'on'; }
  function rest(d) { d.removeAttribute('data-near'); }
  function respond(d, x, y) {
    if (!able(d)) return;
    d.style.setProperty('--near-x', (x === undefined ? 3 : x).toFixed(1) + 'px');
    d.style.setProperty('--near-y', (y === undefined ? -2 : y).toFixed(1) + 'px');
    d.setAttribute('data-near', '');
  }
  function restAll() { drawings.forEach(rest); }

  if (window.IntersectionObserver) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting) seen.add(en.target); else { seen.delete(en.target); rest(en.target); }
      });
    });
    drawings.forEach(function (d) { io.observe(d); });
  }

  // proximity (mouse and pen): lean a few pixels towards the pointer while it is on the drawing
  window.addEventListener('pointermove', function (e) {
    if (e.pointerType === 'touch') return;
    drawings.forEach(function (d) {
      var r = d.getBoundingClientRect();
      var inside = r.width && e.clientX >= r.left && e.clientX <= r.right && e.clientY >= r.top && e.clientY <= r.bottom;
      if (inside) respond(d, ((e.clientX - r.left) / r.width - 0.5) * 8, ((e.clientY - r.top) / r.height - 0.5) * 8);
      else if (!d.hasAttribute('data-focus')) rest(d);
    });
  }, { passive: true });

  // keyboard focus on an action of the same section
  function near(el) { var s = el.closest && el.closest('section,main'); return s ? s.querySelector('.ink-drawing') : null; }
  document.addEventListener('focusin', function (e) {
    var t = e.target;
    if (!t.matches || !t.matches(':focus-visible') || !t.closest('main')) return;
    var d = near(t);
    if (d) { d.setAttribute('data-focus', ''); respond(d); }
  });
  document.addEventListener('focusout', function (e) {
    var d = near(e.target);
    if (d && d.hasAttribute('data-focus')) { d.removeAttribute('data-focus'); rest(d); }
  });

  // touch: a short answer on press. The drawing takes no pointer events, so hit-test its box; never preventDefault.
  document.addEventListener('pointerdown', function (e) {
    if (e.pointerType !== 'touch') return;
    drawings.forEach(function (d) {
      var r = d.getBoundingClientRect();
      if (e.clientX >= r.left && e.clientX <= r.right && e.clientY >= r.top && e.clientY <= r.bottom) {
        respond(d);
        window.setTimeout(function () { rest(d); }, 500);
      }
    });
  }, { passive: true });

  document.addEventListener('visibilitychange', restAll);
  window.tbbfMotion.subscribe(function (state) { if (state !== 'on') restAll(); });
})();
