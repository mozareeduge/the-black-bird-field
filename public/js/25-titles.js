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
