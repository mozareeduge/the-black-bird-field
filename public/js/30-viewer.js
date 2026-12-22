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
