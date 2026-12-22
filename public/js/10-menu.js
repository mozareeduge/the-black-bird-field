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
