(() => {
  const m = document.getElementById('m'); if (!m) return;
  const root = document.documentElement, phone = matchMedia('(max-width:899px)');
  const $ = (s, c = m) => c.querySelector(s), $$ = (s, c = m) => [...c.querySelectorAll(s)];
  const anim = root.classList.contains('anim');

  /* hold the reveals until the intro curtain opens */
  const loader = document.getElementById('loader'), go = () => root.classList.add('m-go');
  if (!anim || !loader) go();
  else { new MutationObserver(() => loader.classList.contains('go') && go()).observe(loader, { attributes: true }); setTimeout(go, 3200); }

  const num = new Intl.NumberFormat('en-IN');
  const count = el => {
    const end = +el.dataset.count, t0 = performance.now();
    const step = t => { const p = Math.min(1, Math.max(0, (t - t0) / 1400)); el.textContent = '₹' + num.format(Math.round(end * (1 - Math.pow(1 - p, 4)))); if (p < 1) requestAnimationFrame(step); };
    requestAnimationFrame(step);
  };
  const io = new IntersectionObserver(es => es.forEach(e => {
    if (!e.isIntersecting) return;
    io.unobserve(e.target);
    if (e.target.dataset.count) { if (anim) count(e.target); } else e.target.classList.add('in');
  }), { threshold: .05 });
  $$('[data-r], [data-count]').forEach(el => io.observe(el));

  /* dock highlights the section being read */
  const spy = new IntersectionObserver(es => es.forEach(e => {
    if (e.isIntersecting) $$('.m-dock a').forEach(a => a.classList.toggle('on', a.dataset.s === e.target.id));
  }), { rootMargin: '-45% 0px -50% 0px' });
  $$('main>section[id]').forEach(s => spy.observe(s));

  /* menu: a native dialog traps focus and closes on Escape */
  const menu = $('#m-menu');
  $('.m-open').addEventListener('click', () => menu.showModal());
  $('.m-close').addEventListener('click', () => menu.close());
  $$('a', menu).forEach(a => a.addEventListener('click', () => menu.close()));
  phone.addEventListener('change', () => menu.open && menu.close());

  /* tabs (prizes and schedule days), with arrow keys */
  $$('[role=tablist]').forEach(list => {
    const tabs = $$('[role=tab]', list);
    const pick = tab => {
      tabs.forEach(t => { t.setAttribute('aria-selected', t === tab); t.tabIndex = t === tab ? 0 : -1; });
      if (tab.dataset.amount) {
        const [name, amount, note] = $('#m-prize').children;
        name.textContent = tab.dataset.name; amount.textContent = tab.dataset.amount; note.textContent = tab.dataset.note;
      } else tabs.forEach(t => { document.getElementById(t.getAttribute('aria-controls')).hidden = t !== tab; });
    };
    tabs.forEach((t, i) => {
      t.tabIndex = t.getAttribute('aria-selected') === 'true' ? 0 : -1;
      t.addEventListener('click', () => pick(t));
      t.addEventListener('keydown', e => {
        const step = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (!step) return;
        const next = tabs[(i + step + tabs.length) % tabs.length]; next.focus(); pick(next);
      });
    });
  });

  /* swipe deck dots */
  const deck = $('.m-deck');
  if (deck) deck.addEventListener('scroll', () => {
    const w = deck.firstElementChild.offsetWidth + 12, end = deck.scrollLeft >= deck.scrollWidth - deck.clientWidth - 4;
    const at = end ? deck.children.length - 1 : Math.round(deck.scrollLeft / w);
    $$('.m-dots i').forEach((d, i) => d.classList.toggle('on', i === at));
  }, { passive: true });

  /* gallery: reuse the page's viewer, add swipe */
  const lb = document.getElementById('lb');
  $$('[data-photo]').forEach(b => b.addEventListener('click', () => {
    document.querySelectorAll('#gallery button.card')[+b.dataset.photo]?.click();
  }));
  if (lb) {
    let x = null;
    lb.addEventListener('touchstart', e => { x = e.touches[0].clientX; }, { passive: true });
    lb.addEventListener('touchend', e => {
      if (x === null) return; const d = e.changedTouches[0].clientX - x; x = null;
      if (Math.abs(d) > 50) lb.querySelector(d > 0 ? '.pr' : '.nx').click();
    });
  }

  /* desktop anchors (#prizes …) land on the matching phone section */
  const land = () => {
    if (!phone.matches || location.hash.length < 2 || location.hash.startsWith('#m-')) return;
    const id = 'm-' + location.hash.slice(1).replace(/^hero$/, 'top');
    document.getElementById(id)?.scrollIntoView();
  };
  addEventListener('hashchange', land); land();
})();
