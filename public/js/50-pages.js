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
