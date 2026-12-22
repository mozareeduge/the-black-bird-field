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
