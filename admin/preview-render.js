/* JS twin of the Python page renderers, for the editor preview.
   Output must match the Python renderer byte for byte (tests/static/test_preview_parity.py).
   Work pages mirror src/flight/work.py (renderWork); the other pages still mirror src/renderers.py.
   When a renderer changes, change the same function here.
   The red ink drawings come from drawings.json beside this file (written by src/build.py from src/flight/ink/).
   Known, intended difference: the Python build adds width/height attributes to work images (read from the files);
   the preview cannot read files, so it leaves them out. */
(function (root) {
  'use strict';
  let DRAWINGS = {};
  if (typeof require === 'function' && typeof __dirname === 'string') {
    try { DRAWINGS = require('./drawings.json'); } catch (e) { /* not built yet: the etching fallback is drawn */ }
  } else if (typeof fetch === 'function') {
    fetch('./drawings.json', { cache: 'no-cache' }).then(r => r.ok ? r.json() : {}).then(d => { DRAWINGS = d; }).catch(() => {});
  }
  const NUMBERS = ['zero','one','two','three','four','five','six','seven','eight','nine','ten','eleven','twelve','thirteen','fourteen','fifteen','sixteen','seventeen','eighteen','nineteen','twenty'];
  const cap1 = s => s.charAt(0).toUpperCase() + s.slice(1).toLowerCase();
  const numWord = (n, cap) => { const s = NUMBERS[n] !== undefined ? NUMBERS[n] : String(n); return cap ? cap1(s) : s; };
  const pathPrefix = output => '../'.repeat(output.split('/').length - 1);
  const workPath = w => `works/${w.slug}/index.html`;
  const str = v => (v === null || v === undefined) ? 'None' : (typeof v === 'boolean' ? (v ? 'True' : 'False') : String(v));
  const esc = v => str(v).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#x27;');
  const faRuns = html => html.replace(/[\u0600-\u06FF][\u0600-\u06FF\u200c ]*[\u0600-\u06FF]/g, m => `<span lang="fa" dir="rtl">${m}</span>`);
  const get = (o, k, d) => (o && o[k] !== undefined && o[k] !== null) ? o[k] : d;
  const isRoute = u => str(u).startsWith('/') && !str(u).startsWith('//');
  const siteHref = (u, prefix) => { if (!isRoute(u)) return str(u); const p = str(u).replace(/^\/+/, ''); return prefix + (p === '' || p.endsWith('/') ? p + 'index.html' : p); };
  const linkAttrs = u => isRoute(u) ? '' : ' target="_blank" rel="noopener noreferrer"';

  function fmt(text, works) {
    const n = works.length;
    const last = n ? works[n - 1].title : '';
    const titles = n > 1 ? works.slice(0, -1).map(w => w.title).join(', ') + (n > 2 ? ', and ' : ' and ') + last : last;
    const vals = { count: String(n), count_word: numWord(n), Count_word: numWord(n, true), work_titles: titles };
    return str(text).replace(/\{\{|\}\}|\{(\w+)\}/g, (m, k) => m === '{{' ? '{' : m === '}}' ? '}' : (k in vals ? vals[k] : m));
  }

  function picture(prefix, work, role, alt, cls, caption, eager) {
    const asset = work.asset_slug;
    const desktop = `${prefix}assets/${asset}/${role}-desktop.webp`;
    const mobile = `${prefix}assets/${asset}/${role}-mobile.webp`;
    const attr = eager ? ' fetchpriority="high"' : '';
    let inner = `<picture><source media="(max-width:760px)" srcset="${esc(mobile)}"><img alt="${esc(alt)}" src="${esc(desktop)}"${attr}></picture>`;
    if (caption) inner += `<div class="caption"><span>${esc(caption[0])}</span><span>${esc(caption[1])}</span></div>`;
    return `<div class="picture${cls ? ' ' + cls : ''}">${inner}</div>`;
  }

  function motionPicture(prefix, work, alt, cls, caption, eager, surface) {
    const motion = work.motion || {};
    const role = motion.fallback_role || work.feature_image;
    const asset = work.asset_slug;
    const desktop = `${prefix}assets/${asset}/${role}-desktop.webp`;
    const mobile = `${prefix}assets/${asset}/${role}-mobile.webp`;
    const attr = eager ? ' fetchpriority="high"' : '';
    let inner = `<picture class="motion-poster"><source media="(max-width:760px)" srcset="${esc(mobile)}"><img alt="${esc(alt)}" src="${esc(desktop)}"${attr}></picture>`;
    if (motion.enabled) {
      const vd = `${prefix}assets/${asset}/${motion.desktop_file}`;
      const vm = `${prefix}assets/${asset}/${motion.mobile_file}`;
      inner += `<video class="motion-video" muted loop playsinline preload="none" data-motion-video data-motion-desktop="${esc(vd)}" data-motion-mobile="${esc(vm)}" aria-hidden="true"></video>`;
    }
    if (caption) inner += `<div class="caption"><span>${esc(caption[0])}</span><span>${esc(caption[1])}</span></div>`;
    return `<div class="picture motion-media${cls ? ' ' + cls : ''}" data-motion-surface="${esc(surface || 'project')}">${inner}</div>`;
  }

  function header(prefix, current, site) {
    const curr = key => current === key ? ' aria-current="page"' : '';
    return `<a class="skip" href="#main">Skip to main content</a><header class="site-header"><a class="wordmark" href="${prefix}index.html"><strong>${esc(site.site_title)}</strong><small>works by ${esc(site.artistic_name)}</small></a><nav aria-label="Primary" class="nav"><a${curr('works')} href="${prefix}works/index.html">Works</a><a${curr('practice')} href="${prefix}practice/index.html">Practice</a><a${curr('about')} href="${prefix}about/index.html">About</a></nav><nav aria-label="Utility" class="utility"><a${curr('contact')} href="${prefix}contact/index.html">Contact</a></nav><button aria-controls="site-menu" aria-expanded="false" class="menu-toggle" data-menu-open>Menu</button></header><noscript><nav aria-label="Primary navigation — JavaScript unavailable" class="noscript-nav"><a href="${prefix}works/index.html">Works</a><a href="${prefix}practice/index.html">Practice</a><a href="${prefix}about/index.html">About</a><a href="${prefix}contact/index.html">Contact</a></nav></noscript><dialog aria-labelledby="site-menu-title" class="menu" data-menu id="site-menu"><div class="menu-shell"><div class="menu-head"><strong id="site-menu-title">${esc(site.site_title)}</strong><button class="menu-close" data-menu-close>Close</button></div><nav aria-label="Menu" class="menu-links"><a href="${prefix}works/index.html"><span>01</span><strong>Works</strong><small>Open</small></a><a href="${prefix}practice/index.html"><span>02</span><strong>Practice</strong><small>Open</small></a><a href="${prefix}about/index.html"><span>03</span><strong>About</strong><small>Open</small></a><a href="${prefix}contact/index.html"><span>04</span><strong>Contact</strong><small>Open</small></a></nav><div class="menu-foot"><span>Artistic work: ${esc(site.artistic_name)}.</span><span>${esc(site.shared.menu_name_boundary)}</span></div></div></dialog>`;
  }

  function footer(prefix, site, works) {
    return `<footer class="site-footer"><div class="footer-identity"><strong>${esc(site.artistic_name)}</strong><p>${esc(site.shared.footer_identity)}</p><small>${esc(site.shared.name_boundary)}</small></div><nav aria-label="Footer"><a href="${prefix}works/index.html">Works</a><a href="${prefix}practice/index.html">Practice</a><a href="${prefix}about/index.html">About</a><a href="${prefix}contact/index.html">Contact</a><a href="${esc(site.github_profile)}" target="_blank" rel="noopener noreferrer">GitHub ↗</a></nav><div class="footer-meta"><p>${esc(fmt('The Black Bird Field presents {count_word} autonomous browser-native works.', works))}</p><p>© ${esc(site.year)} ${esc(site.formal_name)}.</p></div></footer>`;
  }

  function renderHome(site, works) {
    const n = works.length;
    const resp = works.map(w => w.responsibility);
    let responsibilities;
    if (resp.length === 1) responsibilities = resp[0];
    else if (resp.length === 2) responsibilities = `${resp[0]} and ${resp[1]}`;
    else responsibilities = resp.slice(0, -1).join('; ') + `; and ${resp[resp.length - 1]}`;
    const heroIntro = `The field gathers ${numWord(n)} autonomous works. Each gives the browser another literary responsibility: ${responsibilities}.`;
    const pad = i => String(i).padStart(2, '0');
    const frames = works.map((w, i) => `<div class="preview-frame${i === 0 ? ' active' : ''}" data-preview-frame data-work-slug="${esc(w.slug)}">${motionPicture('', w, `${w.title} primary surface`, '', null, i === 0, 'home')}</div>`);
    const index = works.map((w, i) => `<a data-caption="${pad(i + 1)} · ${esc(w.title)}" data-preview-index data-work-slug="${esc(w.slug)}" href="${workPath(w)}"><span>${pad(i + 1)}</span><b>${esc(w.title)}</b><small>${esc(w.mode)}</small></a>`);
    const features = works.map((w, i) => {
      const media = picture('', w, w.feature_image, `${w.title} selected view`, '', [w.form, w.feature_caption]);
      return `<article class="feature"><div class="work-no">${pad(i + 1)}</div><div class="feature-media">${media}</div><div class="feature-copy"><p class="eyebrow">${esc(w.form)} · ${esc(w.year)}</p><h2>${esc(w.title)}</h2><p>${esc(w.summary)}</p><div class="action-group"><a class="action primary" href="${esc(w.live_url)}" target="_blank" rel="noopener noreferrer"><span>Enter the work</span><span>↗</span></a><a class="action secondary" href="${workPath(w)}"><span>About the work</span><span>→</span></a></div></div></article>`;
    });
    const mods = site.practice.modules.map(m => `<article><span class="work-no">${m.index}</span><h3>${esc(m.home_title)}</h3><p>${esc(m.home_text)}</p></article>`).join('');
    const main = `<section class="hero"><div class="hero-copy"><h1>${esc(site.site_title)}</h1><p class="hero-deck">${esc(site.shared.deck)}</p><p class="hero-intro">${esc(heroIntro)}</p><div class="action-group"><a class="action primary" href="works/index.html"><span>View all works</span><span>→</span></a><a class="action secondary" href="practice/index.html"><span>About the practice</span><span>→</span></a></div></div><div class="hero-preview">${frames.join('')}<div class="preview-caption"><span data-preview-caption>01 · ${esc(works[0].title)}</span><span>Work preview</span></div></div><nav aria-label="Works" class="hero-index"><p>${esc(numWord(n, true))} works</p>${index.join('')}</nav><div class="hero-ledger"><span>${esc(site.artistic_name)}</span><span>${esc(numWord(n, true))} browser-native works</span><span>${esc(site.year)}</span></div></section><section class="section-lead"><span class="section-no">01 / WORKS</span><div><h2>${esc(numWord(n, true))} ways to enter the writing</h2><p>${esc(site.shared.section_intro)}</p></div></section><section class="features inverse">${features.join('')}</section><section class="practice-teaser inverse"><div class="section-lead"><span class="section-no">02 / PRACTICE</span><div><h2>${esc(site.practice.home_teaser.title)}</h2><p>${esc(site.practice.home_teaser.text)}</p></div></div><div class="practice-grid">${mods}</div></section><section class="about-strip"><span class="section-no">03 / ABOUT</span><p>${esc(site.shared.about_strip)}</p><div class="about-strip-action"><a class="action primary" href="about/index.html"><span>About Mozare</span><span>→</span></a></div></section>`;
    return { output: 'index.html', bodyClass: 'home-page', current: 'home', main };
  }

  function renderWorks(site, works) {
    const pad = i => String(i).padStart(2, '0');
    const rows = works.map((w, i) => {
      const role = w.feature_image, asset = w.asset_slug, href = `${w.slug}/index.html`;
      return `<article class="work-row"><div class="work-no">${pad(i + 1)}</div><div><h2>${esc(w.title)}</h2><div class="form">${esc(w.form)} · ${esc(w.year)}</div><div class="version">${esc(w.feature_caption)}</div></div><div><p>${esc(w.summary)}</p><div class="action-group"><a class="action secondary" href="${esc(href)}"><span>View work page</span><span>→</span></a></div></div><a class="thumb picture" href="${esc(href)}"><picture><source media="(max-width:760px)" srcset="../assets/${esc(asset)}/${esc(role)}-mobile.webp"><img alt="${esc(w.title)} selected view" src="../assets/${esc(asset)}/${esc(role)}-desktop.webp"></picture></a></article>`;
    });
    const main = `<section class="page-mast"><h1>Works</h1><p>${esc(numWord(works.length, true))} autonomous browser-native works by Mozare. Each gives reading another condition and asks the browser to carry it in another way.</p></section><section class="works-list">${rows.join('')}</section>`;
    return { output: 'works/index.html', bodyClass: 'works-page', current: 'works', main };
  }

  /* ---- Flight work page: twin of src/flight/work.py (+ the base.py pieces it uses) --------------------------- */
  const NEW_TAB = 'Opens in a new tab';
  const NAV = [['works', 'Works', 'works'], ['writing', 'Writing', 'writing/ten-research-poems'], ['research', 'Research', 'research/taroko-gorge-ecosystem'], ['practice', 'Practice', 'practice'], ['about', 'About', 'about'], ['contact', 'Contact', 'contact']];
  const isExternal = u => /^https?:\/\//.test(str(u));
  const fHref = (prefix, route) => { route = route.replace(/^\/+|\/+$/g, ''); return prefix + (route ? route + '/index.html' : 'index.html'); };
  const kernW = t => (t.startsWith('W') && t.length > 1) ? '<span class="kw">W</span>' + esc(t.slice(1)) : esc(t);
  const workPaper = order => `w${(order - 1) % 8 + 1}`;

  function fLink(url, label, prefix, cls, arrow) {
    const ext = isExternal(url);
    const klass = cls ? ` class="${esc(cls)}"` : '';
    const arr = ` <span class="arr" aria-hidden="true">${arrow || (ext ? '↗' : '→')}</span>`;
    if (ext) return `<a${klass} href="${esc(url)}" target="_blank" rel="noopener noreferrer">${esc(label)}${arr}<span class="sr-only"> (${NEW_TAB})</span></a>`;
    return `<a${klass} href="${esc(siteHref(url, prefix))}">${esc(label)}${arr}</a>`;
  }

  function fHeader(prefix, current, site) {
    const ui = (site.flight && site.flight.ui) || {};
    const skip = get(ui, 'skip', 'Skip to content'), mOpen = get(ui, 'menu_open', 'Menu'), mClose = get(ui, 'menu_close', 'Close'), mBack = get(ui, 'menu_back', 'Field');
    const nav = kern => NAV.map(([key, label, route]) => `<li><a href="${esc(fHref(prefix, route))}"${key === current ? ' aria-current="page"' : ''}>${kern ? kernW(label) : esc(label)}</a></li>`).join('');
    const home = esc(fHref(prefix, '')), name = esc(site.site_title);
    return `<a class="skip" href="#main">${esc(skip)}</a><header class="site-header"><a class="wordmark" href="${home}">${name}</a><nav class="site-nav" aria-label="Primary"><ul>${nav(false)}</ul></nav><button class="menu-btn" type="button" aria-haspopup="dialog" aria-expanded="false" aria-controls="site-menu" data-menu-open>${esc(mOpen)} <span aria-hidden="true">+</span></button></header><dialog class="menu" id="site-menu" aria-label="${esc(mOpen)}" data-menu><div class="menu-inner"><div class="menu-head"><a class="wordmark" href="${home}">${name}</a><button class="menu-close" type="button" data-menu-close>${esc(mClose)} <span aria-hidden="true">×</span></button></div><nav class="menu-nav" aria-label="${esc(mOpen)}"><ul>${nav(true)}</ul></nav><div class="menu-foot"><a class="menu-back" href="${home}"><span class="arr" aria-hidden="true">←</span> ${esc(mBack)}</a><button class="menu-close red" type="button" data-menu-close>${esc(mClose)} <span aria-hidden="true">×</span></button></div></div></dialog>`;
  }

  function fFootItem(item, prefix, side) {
    if (!item) return `<span class="foot-${side}"></span>`;
    if (typeof item === 'string') return `<span class="foot-${side} foot-note">${esc(item)}</span>`;
    const [label, url] = item;
    const l = side === 'prev' ? '<span class="arr" aria-hidden="true">←</span> ' : '';
    const r = side === 'next' ? ' <span class="arr" aria-hidden="true">→</span>' : '';
    return `<a class="foot-${side}" href="${esc(siteHref(url, prefix))}">${l}${esc(label)}${r}</a>`;
  }
  const fFooter = (prefix, prev, next) => `<footer class="site-foot"><nav class="foot-nav" aria-label="Page navigation">${fFootItem(prev, prefix, 'prev')}${fFootItem(next, prefix, 'next')}</nav></footer>`;

  // Etchings: port of src/flight/art.py (identical output).
  function etchPath(j) {
    const r = Math.sin, c = Math.cos; let p = '';
    for (let i = 0; i < 78; i++) {
      const a = i * 0.081, b = 90 + 70 * r(3 * a), x = 300 + 185 * c(a), y = 300 + 185 * r(a);
      p += [
        'M300 300L' + x + ' ' + y + 'l' + (b * c(5 * a)) + ' ' + (b * r(5 * a)),
        'M' + (160 + i * 4) + ' 590 Q' + (70 + i * 5) + ' 390 348 25',
        'M90 ' + (50 + i * 6) + 'h' + (180 + b) + 'm34 0h' + (175 - b),
        'M' + x + ' ' + y + 'Q300 ' + (120 + b) + ' ' + (600 - x) + ' ' + (600 - y),
        'M22 ' + (170 + i * 3) + 'Q' + (150 + b) + ' ' + (i * 5) + ' 300 300T578 ' + (170 + i * 3),
        'M' + (42 + i * 3) + ' ' + (60 + i * 2) + 'h275v192h-275Z',
        'M300 20V' + (70 + i * 5) + 'l' + (b * c(a * 8)) + ' ' + (b * r(a * 8)),
        'M' + x + ' ' + y + 'h' + (b / 2) + 'v' + (b / 3) + 'h-' + (b / 2) + 'Z',
        'M0 ' + (200 + i * 3) + 'C200 ' + (b - 100) + ' 400 ' + (600 - b) + ' 600 ' + (160 + i * 3),
      ][j];
    }
    return p.replace(/(\.\d)\d+/g, '$1');
  }
  const etchSvg = j => `<svg class="etch etch-${j}" viewBox="0 0 600 600" aria-hidden="true" focusable="false"><path fill="none" d="${etchPath(j)}"/></svg>`;

  function flightCopy(w) {
    const fl = w.flight || {};
    const still = fl.still || w.feature_image;
    const hit = w.views.items.find(v => v.role === still);
    const lines = (fl.title_lines && fl.title_lines.length) ? fl.title_lines : ((w.title_parts && w.title_parts.length) ? w.title_parts : [w.title]);
    return {
      form: fl.form || w.form, lines, intro: fl.intro || w.summary, description: fl.description || w.meta_description, still,
      image_alt: fl.image_alt || (hit ? hit.alt : '') || `${w.title} selected view`, related: fl.related || null,
      persian: fl.persian_line || null, enter: fl.enter_label || 'Enter the work', before: fl.before_entry || null,
      share_alt: fl.share_alt || null,
    };
  }

  function fFrame(w, f, p) {
    const base = `${p}assets/${w.asset_slug}/`;
    const image = f.image, mobile = f.mobile_image || f.image;
    const source = mobile !== image ? `<source media="(max-width:860px)" srcset="${esc(base + mobile)}">` : '';
    const narrowAlt = f.mobile_alt ? ` data-alt-narrow="${esc(f.mobile_alt)}"` : '';
    const img = `<img src="${esc(base + image)}" alt="${esc(f.alt)}"${narrowAlt} loading="lazy" decoding="async">`;
    const note = f.note ? `<p class="see-note">${esc(f.note)}</p>` : '';
    const caption = f.mobile_caption
      ? `<p class="cap-wide">${faRuns(esc(f.caption))}</p><p class="cap-narrow">${faRuns(esc(f.mobile_caption))}</p>`
      : `<p>${faRuns(esc(f.caption))}</p>`;
    const full = f.full || image, mobileFull = f.mobile_full || full;
    const narrowFull = mobileFull !== full ? ` data-zoom-narrow="${esc(base + mobileFull)}"` : '';
    const zoom = `<a class="see-full" href="${esc(base + full)}" data-zoom${narrowFull} data-zoom-title="${esc(f.title)}">Full image<span class="sr-only">: ${esc(f.title)}</span></a>`;
    return `<figure><picture>${source}${img}</picture><figcaption><h3>${esc(f.title)}</h3>${note}${caption}${zoom}</figcaption></figure>`;
  }

  function fSeeInside(w, p) {
    const si = w.see_inside || {};
    const frames = si.frames || [];
    if (!frames.length) return '';
    const rows = frames.map(f => {
      const ground = f.ground ? ` g-${f.ground}` : '';
      const layout = `see-item w${f.width || '100'} p-${f.place || 'below'}`;
      const figure = fFrame(w, f, p);
      const item = f.reveal
        ? `<details class="${esc(layout)}"><summary><span class="see-show">Show the ending</span> <span class="see-reveal-title">${esc(f.title)}</span></summary>${figure}</details>`
        : `<div class="${esc(layout)}">${figure}</div>`;
      return `<div class="see-row${esc(ground)}">${item}</div>`;
    }).join('');
    const intro = si.intro ? `<p class="see-intro">${esc(si.intro)}</p>` : '';
    return `<section class="see" id="see-inside" aria-labelledby="see-title"><div class="see-head"><h2 class="kicker" id="see-title">See inside</h2>${intro}</div>${rows}</section>`;
  }

  function renderWork(site, works, w) {
    const p = '../../', c = flightCopy(w), asset = esc(w.asset_slug);
    const long = Math.max(...c.lines.map(x => x.length)) >= 9 ? ' is-long' : '';
    let inner = `<span class="l1">${kernW(c.lines[0])}</span>`;
    if (c.lines.length > 1) {
      const glue = (c.lines[0].endsWith('-') || c.lines.join('') === w.title) ? '' : ' ';
      inner += `${glue}<span class="l2">${kernW(c.lines[1])}</span>`;
    }
    const sep = ch => `<span class="sep" aria-hidden="true">${ch}</span>`;
    const kicker = `<p class="kicker"><span>${String(w.order).padStart(2, '0')}</span>${sep('/')}<span class="kform">${esc(c.form)}</span><span class="ky">${sep('·')}<span>${esc(w.year)}</span></span></p>`;
    let actions = fLink(w.live_url, c.enter, p, 'red-link work-enter');
    const see = fSeeInside(w, p);
    let more = see ? fLink('#see-inside', 'See inside', p, 'work-jump', '↓') : '';
    more += fLink('#record-title', 'Record', p, 'work-jump', '↓');
    if (c.related) more += fLink(c.related.url, c.related.label, p, 'red-link');
    const persian = c.persian ? `<p class="work-fa" lang="fa" dir="rtl">${esc(c.persian)}</p>` : '';
    const before = c.before ? `<p class="work-before">${esc(c.before)}</p>` : '';
    const art = DRAWINGS[w.slug] || etchSvg((w.order - 1) % 9);
    const screen = `<section class="screen screen-work">${kicker}<div class="work-head"><h1 class="display${long}">${inner}</h1>${persian}</div><div class="work-media" aria-hidden="true">${art}</div><div class="lede"><p>${esc(c.intro)}</p></div>${before}<div class="actions">${actions}</div><div class="work-more">${more}</div></section>`;

    const ctx = w.context;
    const links = items => { const o = (items || []).map(x => fLink(x.url, x.label, p, 'red-link')).join(''); return o ? `<div class="actions record-links">${o}</div>` : ''; };
    const block = (cls, kick, h2, body) => `<div class="record-block ${cls}"><div class="rb-head">${kick}${h2}</div><div class="rb-body">${body}</div></div>`;
    const paras = ctx.paragraphs.map(x => `<p>${faRuns(esc(x))}</p>`).join('');
    const coda = ctx.coda ? `<p class="coda">${esc(ctx.coda)}</p>` : '';
    const conds = w.prelude.items.map(x => `<li><span class="step">${esc(x.label)}</span><p>${esc(x.title)}</p>${x.note ? `<p class="note">${esc(x.note)}</p>` : ''}</li>`).join('');
    const views = w.views.items.map(v => `<li class="record-view"><figure><img src="${p}assets/${asset}/${esc(v.role)}-desktop.webp" alt="${esc(v.alt)}" loading="lazy" decoding="async"><figcaption><span class="view-no">${esc(v.number)}</span><h3>${esc(v.title)}</h3><p>${faRuns(esc(v.text))}</p></figcaption></figure></li>`).join('');
    let annex = '';
    if (w.annex) {
      const ax = w.annex;
      annex = block('record-annex', `<p class="kicker"><span>${esc(ax.label)}</span></p>`, `<h2>${esc(ax.title)}</h2>`, `<div class="prose">${ax.paragraphs.map(x => `<p>${esc(x)}</p>`).join('')}</div>${links(ax.links)}`);
    }
    const cite = w.citation;
    const rows = [
      ['Form', esc(w.form)], ['Artist', esc(site.artistic_name)], ['Citation name', esc(site.formal_name)], ['Edition / build', esc(w.identity.edition)],
      ['Language', esc(w.identity.language)], ['Encounter', esc(w.identity.encounter)], ['Live work', fLink(w.live_url, 'Open work', p, '')],
      ['Repository', fLink(w.repository_url, 'Open source record', p, '')], ['Citation', `${esc(cite.author)} <em>${faRuns(esc(cite.title))}</em>. ${esc(cite.rest)}`],
    ].map(([k, v]) => `<div><dt>${k}</dt><dd>${v}</dd></div>`).join('');
    const parts = [
      block('record-context', `<p class="kicker"><span>Record</span>${sep('/')}<span>Context</span></p>`, `<h2 id="record-title">${esc(ctx.title)}</h2>`, `<div class="prose">${paras}</div>${coda}${links(ctx.links)}`),
      block('record-conditions', `<p class="kicker"><span>${esc(w.prelude.label)}</span></p>`, '', `<ol>${conds}</ol>`),
      (w.see_inside && w.see_inside.frames && w.see_inside.frames.length) ? '' : `<div class="record-block record-views"><div class="rb-head"><p class="kicker"><span>Selected views</span></p><h2>${esc(w.views.title)}</h2></div><div class="rb-body"><p class="views-intro">${esc(w.views.intro)}</p><ol class="views">${views}</ol></div></div>`,
      annex,
      block('record-id', '<p class="kicker"><span>Edition and access</span></p>', '<h2>Work identity</h2>', `<dl>${rows}</dl>`),
    ];
    const main = screen + see + `<section class="work-record" aria-labelledby="record-title">${parts.join('')}</section>`;
    const nxt = w.order < works.length ? works[w.order] : null;
    const foot = fFooter(p, ['Works', '/works/'], nxt ? [nxt.title, `/works/${nxt.slug}/`] : ['Field', '/']);
    return { output: `works/${w.slug}/index.html`, bodyClass: 'page-work', paper: workPaper(w.order), current: 'works', main, foot, flight: true };
  }

  function moduleLinks(m, prefix) {
    const links = get(m, 'links', []).map(l => `<a class="action secondary" href="${esc(siteHref(l.url, prefix))}"${linkAttrs(l.url)}><span>${esc(l.label)}</span><span>${isRoute(l.url) ? '→' : '↗'}</span></a>`).join('');
    return links ? `<div class="action-group module-actions">${links}</div>` : '';
  }

  function renderPractice(site, works) {
    const p = site.practice;
    const idx = p.modules.map(m => `<a href="#${esc(m.id)}">${esc(m.index)} · ${esc(m.title)}</a>`).join('');
    const intro = p.intro.map(x => `<p>${esc(x)}</p>`).join('');
    const mods = p.modules.map(m => `<article class="practice-module" id="${esc(m.id)}"><header><span class="work-no">${esc(m.index)}</span><h2>${esc(m.title)}</h2></header><div class="reading"><p>${esc(m.text)}</p>${moduleLinks(m, '../')}</div><figure><img alt="${esc(m.alt)}" src="../${esc(m.image)}"><figcaption>${esc(m.caption)}</figcaption></figure></article>`).join('');
    const main = `<section class="page-mast"><h1>Practice</h1><p>${esc(fmt(p.mast, works))}</p></section><section class="practice-intro"><div class="practice-index">${idx}</div><div class="practice-reading">${intro}</div></section><section class="practice-modules">${mods}</section>`;
    return { output: 'practice/index.html', bodyClass: 'practice-page', current: 'practice', main };
  }

  function renderAbout(site, works) {
    const a = site.about;
    const paras = a.paragraphs.map(x => `<p>${esc(fmt(x, works))}</p>`).join('');
    const facts = a.facts.map(f => {
      const lines = str(f.detail).split('\n').map(esc).join('<br>');
      const dd = f.url ? `<a href="${esc(siteHref(f.url, '../'))}"${linkAttrs(f.url)}>${lines}</a>` : lines;
      return `<div class="fact"><dt>${esc(f.term)}</dt><dd>${dd}</dd></div>`;
    }).join('');
    const cv = site.documents.cv;
    const cvHref = site.site_origin.replace(/\/+$/, '') + '/' + cv.path.replace(/^\/+/, '');
    const cvLink = `<div class="action-group about-actions"><a class="action primary" href="${esc(cvHref)}" download="Mohammad_Zare_AcademicCV.pdf"><span>${esc(cv.label)}</span><span>↓</span></a></div>`;
    const main = `<section class="page-mast"><h1>About</h1><p>${esc(a.mast)}</p></section><section class="about-layout"><div class="about-copy">${paras}${cvLink}</div><aside class="about-facts"><dl>${facts}</dl></aside></section>`;
    return { output: 'about/index.html', bodyClass: 'about-page', current: 'about', main };
  }

  function renderContact(site) {
    const main = `<section class="page-mast"><h1>Contact</h1><p>${esc(site.contact.mast)}</p></section><section class="contact-layout"><div class="contact-list"><a class="contact-row" href="mailto:${esc(site.email)}"><span>Email</span><strong>${esc(site.email)}</strong><b>→</b></a><a class="contact-row" href="${esc(site.github_profile)}" target="_blank" rel="noopener noreferrer"><span>GitHub</span><strong>mozareeduge</strong><b>↗</b></a><a class="contact-row" href="${esc(site.linkedin)}" target="_blank" rel="noopener noreferrer"><span>LinkedIn</span><strong>${esc(site.formal_name)}</strong><b>↗</b></a></div></section>`;
    return { output: 'contact/index.html', bodyClass: 'contact-page', current: 'contact', main };
  }

  /* page: 'home' | 'works' | 'practice' | 'about' | 'contact' | 'work:<slug>'.
     Returns what document() in renderers.py puts inside <body>, plus the page's own folder. */
  function renderPage(page, site, works) {
    let r;
    if (page === 'home') r = renderHome(site, works);
    else if (page === 'works') r = renderWorks(site, works);
    else if (page === 'practice') r = renderPractice(site, works);
    else if (page === 'about') r = renderAbout(site, works);
    else if (page === 'contact') r = renderContact(site, works);
    else if (page.startsWith('work:')) {
      const w = works.find(x => x.slug === page.slice(5));
      if (!w) throw new Error(`No work with slug ${page.slice(5)}`);
      r = renderWork(site, works, w);
    } else throw new Error(`Unknown page ${page}`);
    const prefix = pathPrefix(r.output);
    // Flight pages: same shell as src/flight/base.py document(); the older pages still use the legacy shell.
    r.body = r.flight ? fHeader(prefix, r.current, site) + `<main id="main" tabindex="-1">${r.main}</main>${r.foot}`
      : header(prefix, r.current, site) + `<main id="main">${r.main}</main>` + footer(prefix, site, works);
    r.folder = r.output.replace(/index\.html$/, '');
    return r;
  }

  const api = { renderPage, esc, fmt };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.TBBFRender = api;
})(typeof window !== 'undefined' ? window : globalThis);
