/* 05-motion.js */
/* One motion state for the whole site: <html data-motion="on|paused|reduced">.
   "Pause motion" / "Resume motion" ([data-motion-toggle]) is remembered across pages in localStorage "tbbf-motion".
   Every script that moves something reads window.tbbfMotion.get() and listens with window.tbbfMotion.subscribe(fn). */
(function () {
  var KEY = 'tbbf-motion';
  var root = document.documentElement;
  var mq = window.matchMedia ? window.matchMedia('(prefers-reduced-motion: reduce)') : null;
  var listeners = [], paused = read();

  function read() {
    try { return window.localStorage.getItem(KEY) === 'paused'; } catch (e) { return false; }
  }
  function write() {
    try { window.localStorage.setItem(KEY, paused ? 'paused' : 'on'); } catch (e) { /* private mode: lasts for this page */ }
  }
  function get() { return mq && mq.matches ? 'reduced' : (paused ? 'paused' : 'on'); }

  function apply() {
    var state = get();
    root.setAttribute('data-motion', state);
    document.querySelectorAll('[data-motion-toggle]').forEach(function (b) {
      var label = b.getAttribute(paused ? 'data-label-resume' : 'data-label-pause') || (paused ? 'Resume motion' : 'Pause motion');
      if (b.textContent !== label) b.textContent = label;
      b.setAttribute('aria-pressed', paused ? 'true' : 'false');
    });
    listeners.forEach(function (fn) { fn(state); });
  }

  window.tbbfMotion = { get: get, subscribe: function (fn) { listeners.push(fn); fn(get()); } };

  document.addEventListener('click', function (e) {
    if (!e.target.closest || !e.target.closest('[data-motion-toggle]')) return;
    paused = !paused;
    root.setAttribute('data-arrived', ''); // resuming never replays the entrance
    write();
    apply();
  });
  window.addEventListener('storage', function (e) { if (e.key === KEY) { paused = read(); apply(); } });
  window.addEventListener('pageshow', function (e) { if (e.persisted) { paused = read(); apply(); } });
  // The page being left is the one whose scripts are certainly running: skip the crossfade there when motion is off.
  window.addEventListener('pageswap', function (e) { if (e.viewTransition && get() !== 'on') e.viewTransition.skipTransition(); });
  if (mq) { if (mq.addEventListener) mq.addEventListener('change', apply); else if (mq.addListener) mq.addListener(apply); }

  apply();
})();

;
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
    document.dispatchEvent(new CustomEvent('tbbf:menu')); // any open title list closes first (25-titles.js)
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
/* 15-ink.js */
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

;
/* 20-field.js */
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

;
/* 25-titles.js */
/* The title list ("All 8 works by title" on Home, "Index" on Works). The native <details> is the fallback without this file.
   Enhanced: a popover anchored beside its control (flipped above when needed, height capped to the viewport), or on small
   screens a sheet with a visible Close and a tappable area outside.
   It closes on an outside click or tap, Escape, pressing the control again, focus leaving, choosing a title and before the
   menu opens. Escape and Close hand focus back. The exit fades for 140 ms, is inert at once and is cancelled by reopening.
   Back restores the scroll position, the focused title and, if the title was chosen from the list, the open list. */
(function () {
  var EXIT = 140, STORE = 'tbbf-return';
  var sheetMq = window.matchMedia ? window.matchMedia('(max-width:860px)') : { matches: false };
  var lists = [];

  function enhance(details) {
    var summary = details.querySelector('summary');
    var nav = details.querySelector('nav');
    var panel = details.querySelector('.ti-panel');
    var closer = details.querySelector('[data-titles-close]');
    var host = details.closest('.field-tools,.field-copy');
    if (!summary || !nav || !panel) return;
    var scrim = document.createElement('div');
    scrim.className = 'ti-scrim';
    nav.insertBefore(scrim, panel);
    details.setAttribute('data-enhanced', '');
    details.open = false;
    var timer = 0, open = false;

    function sheet() { return nav.classList.contains('is-sheet'); }

    function place() {
      var small = sheetMq.matches;
      nav.classList.toggle('is-sheet', small);
      scrim.hidden = !small;
      nav.style.left = nav.style.top = panel.style.maxHeight = '';
      if (small) {
        panel.setAttribute('role', 'dialog');
        panel.setAttribute('aria-modal', 'true');
        panel.setAttribute('aria-labelledby', 'ti-name');
        return;
      }
      panel.removeAttribute('role');
      panel.removeAttribute('aria-modal');
      panel.removeAttribute('aria-labelledby');
      var r = summary.getBoundingClientRect();
      var vw = document.documentElement.clientWidth, vh = document.documentElement.clientHeight;
      var natural = panel.scrollHeight + 2, below = vh - r.bottom - 12, above = r.top - 12;
      var up = natural > below && above > below;
      var height = Math.max(96, Math.min(natural, up ? above : below));
      panel.style.maxHeight = height + 'px';
      nav.style.left = Math.max(8, Math.min(r.left, vw - nav.offsetWidth - 8)) + 'px';
      nav.style.top = (up ? r.top - 4 - height : r.bottom + 4) + 'px';
    }

    function show() {
      window.clearTimeout(timer);
      details.classList.remove('is-closing');
      nav.inert = false;
      details.open = true;
      open = true;
      if (host) host.classList.add('ti-open');
      place();
      if (sheet() && closer) closer.focus({ preventScroll: true });
    }

    function finish() {
      window.clearTimeout(timer);
      details.open = false;
      details.classList.remove('is-closing');
      nav.inert = false;
      if (host) host.classList.remove('ti-open');
    }

    function hide(opts) {
      opts = opts || {};
      if (!open) { if (opts.now) finish(); return; }
      open = false;
      if (opts.focus) summary.focus({ preventScroll: true });
      nav.inert = true;
      details.classList.add('is-closing');
      var still = !window.tbbfMotion || window.tbbfMotion.get() !== 'on';
      if (opts.now || still) finish(); else timer = window.setTimeout(finish, EXIT);
    }

    summary.addEventListener('click', function (e) {
      e.preventDefault();
      if (open) hide({ focus: true }); else show();
    });
    if (closer) closer.addEventListener('click', function () { hide({ focus: true }); });
    scrim.addEventListener('click', function () { hide({ focus: true }); });

    // capture, and never preventDefault: a click on another link closes the list and reaches the link the first time
    document.addEventListener('click', function (e) {
      if (!open) return;
      if (!details.contains(e.target)) hide();
      else if (e.target.closest('li a')) hide();
    }, true);

    document.addEventListener('keydown', function (e) {
      if (!open) return;
      if (e.key === 'Escape') { e.preventDefault(); hide({ focus: true }); return; }
      if (e.key !== 'Tab' || !sheet()) return;
      var items = panel.querySelectorAll('button,a[href]'); // the sheet is modal: keep Tab inside
      var first = items[0], last = items[items.length - 1], at = document.activeElement;
      if (e.shiftKey && (at === first || !panel.contains(at))) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && (at === last || !panel.contains(at))) { e.preventDefault(); first.focus(); }
    });

    details.addEventListener('focusout', function (e) {
      if (open && !sheet() && e.relatedTarget && !details.contains(e.relatedTarget)) hide();
    });

    function reflow() { if (open) place(); }
    window.addEventListener('resize', reflow);
    window.addEventListener('scroll', reflow, { passive: true });
    document.addEventListener('tbbf:menu', function () { hide({ now: true }); });

    lists.push({ details: details, show: show, reset: function () { open = false; finish(); } });
  }

  Array.prototype.forEach.call(document.querySelectorAll('details.title-index'), enhance);
  // iOS only sends click events to the document from elements that listen for them
  Array.prototype.forEach.call(document.body.children, function (el) { el.addEventListener('click', function () {}); });

  // ---- Back: scroll, focused title, open list ---------------------------------------------------------------------
  var field = document.querySelector('[data-field]');
  if (!field) return;
  field.addEventListener('click', function (e) {
    var a = e.target.closest('a.mark, .title-index li a');
    if (!a) return;
    try {
      window.sessionStorage.setItem(STORE, JSON.stringify({ path: location.pathname, y: window.scrollY,
        href: a.getAttribute('href'), list: !a.classList.contains('mark') }));
    } catch (err) { /* no storage: the browser's own restoration still applies */ }
  }, true);

  function restore() {
    var saved = null;
    try { saved = JSON.parse(window.sessionStorage.getItem(STORE)); } catch (err) { return; }
    if (!saved || saved.path !== location.pathname) return;
    var target = Array.prototype.filter.call(field.querySelectorAll(saved.list ? '.title-index li a' : 'a.mark'),
      function (a) { return a.getAttribute('href') === saved.href; })[0];
    if (!target) return;
    window.requestAnimationFrame(function () {
      window.scrollTo(0, saved.y);
      if (saved.list && lists[0]) lists[0].show();
      target.focus({ preventScroll: true });
    });
  }

  window.addEventListener('pageshow', function (e) {
    if (e.persisted) { lists.forEach(function (l) { l.reset(); }); restore(); }
  });
  var nav = window.performance && performance.getEntriesByType ? performance.getEntriesByType('navigation')[0] : null;
  if (nav && nav.type === 'back_forward') restore();
})();

;
/* 30-viewer.js */
/* Work pages, "See inside". "Full image" opens the file in a native <dialog>: Escape, Close or a click outside the image
   closes it and focus returns to the link; on narrow screens the image is shown at full size and scrolls. Without this
   script (or without <dialog>) the link simply opens the image. Also gives each phone crop its own description. */
(function () {
  if (!document.querySelector('.see')) return;
  var narrow = window.matchMedia ? window.matchMedia('(max-width:860px)') : null;

  var images = document.querySelectorAll('.see img[data-alt-narrow]');
  if (narrow && images.length) {
    var wideAlts = Array.prototype.map.call(images, function (img) { return img.alt; });
    var describe = function () {
      Array.prototype.forEach.call(images, function (img, i) { img.alt = narrow.matches ? img.getAttribute('data-alt-narrow') : wideAlts[i]; });
    };
    describe();
    if (narrow.addEventListener) narrow.addEventListener('change', describe); else if (narrow.addListener) narrow.addListener(describe);
  }

  if (typeof HTMLDialogElement !== 'function' || typeof HTMLDialogElement.prototype.showModal !== 'function') return;
  var dialog, title, body, opener;

  function el(tag, cls, parent) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    if (parent) parent.appendChild(node);
    return node;
  }

  function build() {
    dialog = el('dialog', 'zoom');
    var head = el('div', 'zoom-head', dialog);
    title = el('p', '', head);
    title.id = 'zoom-title';
    dialog.setAttribute('aria-labelledby', title.id);
    var close = el('button', 'zoom-close', head);
    close.type = 'button';
    close.textContent = 'Close \u00d7';
    close.addEventListener('click', function () { dialog.close(); });
    body = el('div', 'zoom-body', dialog);
    /* a click on the backdrop (the dialog itself) or beside the image */
    dialog.addEventListener('click', function (e) { if (e.target === dialog || e.target === body) dialog.close(); });
    dialog.addEventListener('close', function () {
      document.documentElement.classList.remove('zoom-open');
      body.textContent = '';
      if (opener) opener.focus({ preventScroll: true });
    });
    document.body.appendChild(dialog);
  }

  document.addEventListener('click', function (e) {
    var link = e.target.closest && e.target.closest('a[data-zoom]');
    if (!link || e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    e.preventDefault();
    if (!dialog) build();
    opener = link;
    var narrowFile = narrow && narrow.matches && link.getAttribute('data-zoom-narrow');
    var frame = link.closest('figure'), shown = frame && frame.querySelector('img');
    title.textContent = link.getAttribute('data-zoom-title') || '';
    body.textContent = '';
    var img = el('img', '', body);
    img.alt = shown ? shown.alt : title.textContent;
    img.src = narrowFile || link.getAttribute('href');
    document.documentElement.classList.add('zoom-open');
    dialog.showModal();
    dialog.querySelector('.zoom-close').focus();
  });
})();

;
/* 40-reading.js */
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

;
/* 50-pages.js */
/* Contact and Practice. Both pages are complete without this file.
   1. Copy email: announces success; if the clipboard is unavailable or refused, the address is selected for a manual copy.
   2. Practice: the marginal line of the module being read is marked once (CSS draws the change only while motion is on). */
(function () {
  var button = document.querySelector('[data-copy-email]');
  var email = document.querySelector('[data-email]');
  var status = document.querySelector('[data-copy-status]');
  if (button && email && status) {
    var say = function (ok) {
      status.textContent = '';
      status.classList.toggle('is-copied', ok);
      if (!ok && window.getSelection) {
        var range = document.createRange();
        range.selectNodeContents(email);
        var selection = window.getSelection();
        selection.removeAllRanges();
        selection.addRange(range);
      }
      // a fresh text node after a tick, so a second press is announced again
      setTimeout(function () { status.textContent = status.getAttribute(ok ? 'data-ok' : 'data-fail'); }, 30);
    };
    button.addEventListener('click', function () {
      var text = email.textContent.trim();
      if (!navigator.clipboard || !navigator.clipboard.writeText) { say(false); return; }
      navigator.clipboard.writeText(text).then(function () { say(true); }, function () { say(false); });
    });
  }

  var marks = document.querySelectorAll('[data-position]');
  if (marks.length && 'IntersectionObserver' in window) {
    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        var mark = entry.target.querySelector('[data-position]');
        if (mark) mark.classList.add('is-current');
        observer.unobserve(entry.target);
      });
    }, { rootMargin: '-35% 0px -45% 0px' });
    Array.prototype.forEach.call(marks, function (mark) {
      var module = mark.closest('article');
      if (module) observer.observe(module);
    });
  }
})();
