(() => {
  const root = document.documentElement, $ = (s, c = document) => c.querySelector(s), $$ = (s, c = document) => [...c.querySelectorAll(s)];
  const anim = root.classList.contains('anim'), desk = matchMedia('(min-width:900px)'), fine = matchMedia('(pointer:fine)').matches;
  const nav = $('#nav'), secs = $$('.sc');

  /* scale the 1280px artboards to the screen */
  const fit = () => { /* never let one screen grow taller than the window */
  root.style.setProperty('--k1', Math.min(root.clientWidth / 1280, Math.max(innerHeight / 800, .75))); onScroll(); };

  /* staggered reveals */
  const num = new Intl.NumberFormat('en-IN');
  function count(el) {
    const end = +el.dataset.count, i = $('.i', el), t0 = performance.now() + 300;
    const step = t => { const p = Math.min(1, Math.max(0, (t - t0) / 1600)); i.textContent = '₹' + num.format(Math.round(end * (1 - Math.pow(1 - p, 4)))); if (p < 1) requestAnimationFrame(step); };
    requestAnimationFrame(step);
  }
  const show = el => {
    el.classList.add('in');
    if (el.dataset.count && anim) count(el);
    if (el.matches('.t')) setTimeout(() => el.classList.add('done'), 2600);
  };
  function observe() {
    const items = $$('.sc .t, .sc .box, .sc .art');
    if (!anim) return items.forEach(show);
    const io = new IntersectionObserver(es => {
      es.filter(e => e.isIntersecting)
        .sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top || a.boundingClientRect.left - b.boundingClientRect.left)
        .forEach((e, n) => {
          e.target.style.setProperty('--dl', Math.min(n * .035, .9) + 's');
          show(e.target); io.unobserve(e.target);
        });
    }, { rootMargin: '0px' });
    items.forEach(el => io.observe(el));
    const so = new IntersectionObserver(es => es.forEach(e => e.isIntersecting && e.target.classList.add('seen')), { threshold: .08 });
    secs.forEach(s => so.observe(s));
  }

  /* scroll-linked: progress, parallax, self-drawing lines, section HUD */
  const flows = $$('.scrub2 .flow'), road = $('.scrub .road'), runner = $('.runner');
  let ticking = false;
  function frame() {
    ticking = false;
    const y = scrollY, vh = innerHeight, max = root.scrollHeight - vh;
    $('#progress i').style.transform = `scaleX(${max > 0 ? y / max : 0})`;
    nav.classList.toggle('stuck', y > 20);
    let cur = 0;
    secs.forEach((s, i) => { if (s.getBoundingClientRect().top < vh * .5) cur = i; });
    if (y >= max - 4) cur = secs.length - 1;
    $('#hud b').textContent = String(Math.min(cur, 8)).padStart(2, '0');
    const id = secs[cur].id;
    $$('.nl').forEach(a => a.classList.toggle('on', a.dataset.s === id));
    if (!anim) return;
    $$('[data-p]').forEach(el => {
      const r = el.closest('.sc').getBoundingClientRect();
      el.style.translate = desk.matches ? `0 ${(-r.top * el.dataset.p).toFixed(1)}px` : '';
    });
    /* schedule: the orange clock line follows the scroll */
    const sr = $('#schedule').getBoundingClientRect();
    const sp = Math.min(1, Math.max(0, (vh * .85 - sr.top) / (sr.height * .85)));
    flows.forEach((f, i) => f.style.setProperty('--off', 1 - Math.min(1, Math.max(0, sp * 3 - i))));
    /* experience: a marker travels the build road */
    const er = $('#experience').getBoundingClientRect();
    const ep = Math.min(1, Math.max(0, (vh - er.top) / (vh + er.height * .4)));
    if (road && runner) { const pt = road.getPointAtLength(road.getTotalLength() * ep); runner.setAttribute('cx', pt.x); runner.setAttribute('cy', pt.y); }
    /* headline drift as hero leaves */
    if (desk.matches && y < vh * 1.2) $$('.hw').forEach((el, i) => el.style.translate = `${-y * (.03 + i * .025)}px 0`);
    else $$('.hw').forEach(el => el.style.translate = '');
  }
  function onScroll() { if (!ticking) { ticking = true; requestAnimationFrame(frame); } }

  /* cinematic intro */
  function intro(done) {
    if (!anim) return done();
    const l = $('#loader'), c = $('#count'), t0 = performance.now();
    let finished = false;
    const end = () => { if (finished) return; finished = true; l.classList.add('go'); setTimeout(done, 350); setTimeout(() => root.classList.remove('intro'), 1100); };
    const step = t => { const p = Math.min(1, (t - t0) / 1500); c.textContent = String(Math.round(24 * p * p * (3 - 2 * p))).padStart(2, '0'); if (p < 1) requestAnimationFrame(step); else setTimeout(end, 150); };
    requestAnimationFrame(step);
    setTimeout(end, 3000); /* never trap the visitor behind the intro */
  }

  /* magnetic buttons + tilt (mouse only) */
  if (fine && anim) {
    $$('.mag').forEach(b => {
      b.addEventListener('pointermove', e => { const r = b.getBoundingClientRect(); b.style.translate = `${(e.clientX - r.left - r.width / 2) * .08}px ${(e.clientY - r.top - r.height / 2) * .18}px`; });
      b.addEventListener('pointerleave', () => b.style.translate = '');
    });
    $$('.certw, .card').forEach(c => {
      c.addEventListener('pointermove', e => { const r = c.getBoundingClientRect(), x = (e.clientX - r.left) / r.width - .5, y = (e.clientY - r.top) / r.height - .5; c.style.transform = `perspective(900px) rotateX(${-y * 5}deg) rotateY(${x * 5}deg)`; });
      c.addEventListener('pointerleave', () => c.style.transform = '');
    });
  }

  /* mobile menu */
  const burger = $('.burger');
  const menu = open => { nav.classList.toggle('open', open); burger.setAttribute('aria-expanded', open); };
  burger.addEventListener('click', () => menu(!nav.classList.contains('open')));
  $$('.menu a').forEach(a => a.addEventListener('click', () => menu(false)));

  /* gallery filters + lightbox */
  const cards = $$('.card');
  $$('.chip').forEach(ch => ch.addEventListener('click', () => {
    $$('.chip').forEach(c => c.classList.toggle('on', c === ch));
    cards.forEach(c => c.classList.toggle('dim', ch.dataset.f !== 'all' && !c.dataset.cat.split(' ').includes(ch.dataset.f)));
  }));
  const lb = $('#lb'); let at = 0, opener;
  const put = i => { at = (i + cards.length) % cards.length; const f = $('figure', lb); $('img', lb).src = cards[at].dataset.full; $('img', lb).alt = $('figcaption', lb).textContent = cards[at].dataset.cap; f.style.animation = 'none'; f.offsetWidth; f.style.animation = ''; };
  const close = () => { lb.hidden = true; document.body.style.overflow = ''; opener && opener.focus(); };
  cards.forEach((c, i) => c.addEventListener('click', () => { opener = c; lb.hidden = false; document.body.style.overflow = 'hidden'; put(i); $('.x', lb).focus(); }));
  $('.x', lb).onclick = close; $('.pr', lb).onclick = () => put(at - 1); $('.nx', lb).onclick = () => put(at + 1);
  lb.addEventListener('click', e => e.target === lb && close());
  addEventListener('keydown', e => { if (lb.hidden) return; if (e.key === 'Escape') close(); if (e.key === 'ArrowLeft') put(at - 1); if (e.key === 'ArrowRight') put(at + 1); });

  /* FAQ: open / close and topic tabs */
  const faqs = $$('.faq');
  const setOpen = (f, o) => { const b = $('.tog', f); f.classList.toggle('shut', !o && f.dataset.used === '1'); f.classList.toggle('on', o); b.textContent = o ? '[ − CLOSE ]' : '[ + EXPAND ]'; b.setAttribute('aria-expanded', o); };
  faqs.forEach(f => $('.tog', f).addEventListener('click', () => { const o = !f.classList.contains('on'); f.dataset.used = '1'; setOpen(f, o); }));
  const names = ['REGISTRATION QUESTIONS', 'EVENT EXPERIENCE', 'TRAVEL & FACILITIES', 'PRIZES & RECOGNITION', 'RULES & SUBMISSIONS'];
  $$('.tab').forEach(t => t.addEventListener('click', () => {
    const n = +t.dataset.t;
    $$('.tab').forEach(x => { x.classList.toggle('on', x === t); x.setAttribute('aria-selected', x === t); });
    $('.topic .i').textContent = n ? `[ ACTIVE TOPIC: 0${n + 1} — ${names[n]} // ANSWERS TO BE PUBLISHED ]` : '[ ACTIVE TOPIC: 01 — REGISTRATION QUESTIONS // FORGE 2027 ]';
    faqs.forEach(f => f.style.visibility = n ? 'hidden' : '');
  }));

  /* policy pages are not written yet */
  $$('[data-todo]').forEach(a => a.addEventListener('click', e => e.preventDefault()));

  addEventListener('scroll', onScroll, { passive: true });
  addEventListener('resize', fit);
  fit();
  document.fonts.ready.then(() => intro(observe));
})();
