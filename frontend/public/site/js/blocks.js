/* Behaviour for the shared sections: the experience tabs with their drawings, and the FAQ chat. */
(() => {
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches;

  document.querySelectorAll('[data-chat]').forEach(box => {
    box.classList.add('js');
    box.querySelectorAll('.fb-q').forEach(q => q.addEventListener('click', () => {
      const turn = q.parentElement, open = !turn.classList.contains('on');
      if (open) box.querySelectorAll('.fb-turn.on').forEach(other => { other.classList.remove('on', 'typing'); clearTimeout(other.timer); other.querySelector('.fb-q').setAttribute('aria-expanded', false); });
      turn.classList.toggle('on', open); q.setAttribute('aria-expanded', open);
      clearTimeout(turn.timer); turn.classList.remove('typing');
      if (!open || still) return;
      turn.classList.add('typing'); turn.timer = setTimeout(() => turn.classList.remove('typing'), 650);
    }));
  });

  const TAU = Math.PI * 2, O = '#f46a1b', K = '#111113', N = '#0f1a33';
  let g;
  const R = (i, k) => { const x = Math.sin(i * 127.1 + (k || 0) * 311.7) * 43758.5453; return x - Math.floor(x); };
  const frac = x => x - Math.floor(x);
  const disc = (x, y, r, c) => { g.fillStyle = c; g.beginPath(); g.arc(x, y, Math.max(0, r), 0, TAU); g.fill(); };
  const ring = (x, y, r, c, w) => { g.strokeStyle = c; g.lineWidth = w; g.beginPath(); g.arc(x, y, Math.max(0, r), 0, TAU); g.stroke(); };
  const line = (a, b, c, d, col, w) => { g.strokeStyle = col; g.lineWidth = w; g.beginPath(); g.moveTo(a, b); g.lineTo(c, d); g.stroke(); };
  const orange = a => `rgba(244,106,27,${Math.max(0, Math.min(1, a))})`;
  const glow = (x, y, r, a) => { const q = g.createRadialGradient(x, y, 0, x, y, r); q.addColorStop(0, orange(a)); q.addColorStop(1, orange(0)); disc(x, y, r, q); };
  const font = px => `900 ${px}px FD, "Big Shoulders Display", sans-serif`;
  const spark = (x, y, r, c) => { line(x - r, y, x + r, y, c, 2); line(x, y - r, x, y + r, c, 2); };

  const ART = {
    music: [760, 430, t => {
      const cx = -75;
      glow(cx, 0, 230, .26);
      for (let i = 0; i < 3; i++) { const q = frac(t * .22 + i / 3); ring(cx, 0, 50 + q * 160, orange((1 - q) * .55), 5 - q * 3.5); }
      [[O, 5, 1, 0], [K, 3, .85, 1.4], [O, 2.4, .65, 2.6], [K, 1.5, 1.2, 3.9], [O, 1.5, .42, 5]].forEach(o => {
        g.strokeStyle = o[0]; g.lineWidth = o[1]; g.beginPath();
        for (let x = -365; x <= 215; x += 4) { const d = x - cx, y = Math.sin(d * .052 + o[3] - t * 3) * Math.exp(-d * d / 16000) * 135 * o[2]; x === -365 ? g.moveTo(x, y) : g.lineTo(x, y); }
        g.stroke();
      });
      g.lineCap = 'round';
      for (let i = 0; i < 18; i++) { const x = 80 + i * 11, h = 8 + 120 * Math.abs(Math.sin(i * .55 + .4 + t * 2.2)) * (.45 + R(i, 1)) * Math.sin((i + 1) / 19 * Math.PI); line(x, -h, x, h, i % 3 ? K : O, 4); }
      [1, -1].forEach(s => { g.strokeStyle = s > 0 ? K : O; g.lineWidth = 3; g.beginPath(); for (let x = 290; x <= 370; x += 3) { const y = s * Math.sin((x - 290) / 80 * Math.PI) ** 2 * (44 + 12 * Math.sin(t * 3)); x === 290 ? g.moveTo(x, y) : g.lineTo(x, y); } g.stroke(); });
      [[-300, -130, 38], [-220, 125, 30], [130, -165, 34], [300, -135, 46], [340, 125, 36], [-335, 85, 26], [225, 175, 30], [-120, -175, 24]].forEach((n, i) => {
        g.font = `700 ${n[2]}px sans-serif`; g.fillStyle = i % 2 ? O : K; g.fillText(['♪', '♫', '♩', '♬'][i % 4], n[0], n[1] + Math.sin(t * 1.8 + i) * 9);
      });
    }],
    fire: [520, 440, t => {
      const b = 135, fl = Math.sin(t * 9) * .5 + Math.sin(t * 5.3) * .5;
      const flame = (x, w, h, lean, c, y = b) => {
        g.fillStyle = c; g.beginPath(); g.moveTo(x, y);
        g.bezierCurveTo(x - w * 1.25, y, x - w, y - h * .42, x - w * .3, y - h * .58); g.bezierCurveTo(x - w * .05, y - h * .72, x - w * .2, y - h * .86, x + lean, y - h);
        g.bezierCurveTo(x + w * .1, y - h * .78, x + w * .55, y - h * .66, x + w * .62, y - h * .5); g.bezierCurveTo(x + w * .72, y - h * .6, x + w * .8, y - h * .66, x + w * .78, y - h * .74);
        g.bezierCurveTo(x + w * 1.3, y - h * .42, x + w * 1.1, y, x, y); g.fill();
      };
      glow(0, 45, 235, .4 + fl * .04);
      [95, 130, 170].forEach((r, i) => { g.setLineDash([3, 9]); g.lineDashOffset = -t * (8 + i * 4); ring(0, 55, r, orange(.7 - i * .18), 2.5); g.setLineDash([]); });
      for (let k = 0; k < 36; k++) { const a = Math.PI * (1 + k / 35), r = 148 + R(k, 2) * 22, v = (14 + R(k, 3) * 34) * (.75 + .25 * Math.sin(t * 3 + k)); line(Math.cos(a) * r, 55 + Math.sin(a) * r, Math.cos(a) * (r + v), 55 + Math.sin(a) * (r + v), k % 4 ? O : K, 2.4); }
      flame(-48, 44, 135 + fl * 10, -24 + fl * 8, orange(.55)); flame(52, 42, 150 - fl * 10, 26 - fl * 6, orange(.55));
      const q = g.createLinearGradient(0, b - 240, 0, b); q.addColorStop(0, '#ff9a3d'); q.addColorStop(.55, O); q.addColorStop(1, '#e04800');
      flame(0, 82, 230 + fl * 9, 16 + fl * 9, q); flame(-4, 50, 150 - fl * 8, -12 - fl * 7, '#ff9526', b - 4); flame(4, 30, 94 + fl * 7, 8 + fl * 5, '#ffc25c', b - 6); flame(0, 15, 50 - fl * 4, -4, '#fff3df', b - 8);
      [[-.3, 0], [.3, 0], [-.07, 16], [.09, 24]].forEach(o => { g.save(); g.translate(0, b + o[1] - 2); g.rotate(o[0]); g.fillStyle = '#fff'; g.strokeStyle = K; g.lineWidth = 3; g.beginPath(); g.rect(-112, -11, 224, 22); g.fill(); g.stroke(); ring(101, 0, 5, K, 2); line(-80, 0, 20, 0, O, 2.5); g.restore(); });
      for (let m = 0; m < 40; m++) { const p = frac(R(m, 5) + t * (.12 + R(m, 8) * .18)), d = m % 2 ? 1 : -1, x = d * (48 + R(m, 6) * 85 + p * 25) + Math.sin(p * 9 + m) * 6, y = b - 90 - p * 200, s = (1 - p) * 4.5 + 1; glow(x, y, s * 3, .4 * (1 - p)); disc(x, y, s, orange(1 - p * p)); }
      spark(-135, -60, 11, O); spark(140, -40, 8, O); spark(105, -105, 6, K);
    }],
    rocket: [520, 440, t => {
      const bob = Math.sin(t * 2.2) * 7;
      glow(-30, 40, 230, .3);
      g.setLineDash([6, 8]); g.lineDashOffset = -t * 20; g.strokeStyle = '#9a978d'; g.lineWidth = 1.5; g.beginPath(); g.ellipse(0, 0, 215, 112, -.2, 0, TAU); g.stroke(); g.setLineDash([]); ring(0, 0, 150, orange(.25), 2);
      g.save(); g.translate(22 + bob * .5, -26 - bob); g.rotate(.5);
      for (let k = 0; k < 22; k++) { const x = (R(k, 1) - .5) * 250, y = 40 + frac(R(k, 2) + t * .9) * 160; line(x, y, x, y + 22 + R(k, 3) * 40, k % 3 ? orange(.5) : 'rgba(17,17,19,.3)', 2.2); }
      for (let m = 0; m < 60; m++) { const p = frac(R(m, 4) + t * .7), x = (R(m, 5) - .5) * (30 + p * 190), y = 105 + p * 140; glow(x, y, 10 + p * 30, .3 * (1 - p)); disc(x + p * 16, y, 2 + R(m, 8) * 3, orange(1 - p)); }
      const fl = 1 + Math.sin(t * 25) * .06;
      [[30, 160, orange(.9)], [21, 120, '#ff9526'], [13, 82, '#ffc25c'], [6, 46, '#fff3df']].forEach(f => { g.fillStyle = f[2]; g.beginPath(); g.moveTo(-f[0], 60); g.quadraticCurveTo(-f[0] * .7, 60 + f[1] * fl * .55, 4, 60 + f[1] * fl); g.quadraticCurveTo(f[0] * .8, 60 + f[1] * fl * .5, f[0], 60); g.fill(); });
      g.strokeStyle = K; g.lineWidth = 3; g.lineJoin = 'round';
      [-1, 1].forEach(d => { g.fillStyle = O; g.beginPath(); g.moveTo(d * 30, -2); g.lineTo(d * 68, 50); g.lineTo(d * 63, 76); g.lineTo(d * 24, 48); g.closePath(); g.fill(); g.stroke(); });
      g.fillStyle = '#fff'; g.beginPath(); g.moveTo(0, -122); g.bezierCurveTo(48, -80, 48, 0, 28, 62); g.lineTo(-28, 62); g.bezierCurveTo(-48, 0, -48, -80, 0, -122); g.fill(); g.stroke();
      g.fillStyle = O; g.beginPath(); g.moveTo(0, -122); g.bezierCurveTo(16, -108, 28, -92, 33, -76); g.lineTo(-33, -76); g.bezierCurveTo(-28, -92, -16, -108, 0, -122); g.fill(); g.stroke(); g.fillRect(-4, 18, 8, 44);
      disc(0, -34, 19, N); ring(0, -34, 19, O, 5); disc(-6, -40, 5, 'rgba(255,255,255,.8)'); g.restore();
      [['IDEA', -185, 40], ['PITCH', -135, -85], ['FOUNDERS', 165, -40], ['GROW', 150, 85]].forEach((w, i) => {
        g.font = font(23); const tw = g.measureText(w[0]).width + 24, x = w[1], y = w[2] + Math.sin(t * 1.6 + i * 1.7) * 7;
        line(x, y, 0, 0, orange(.35), 1.2); g.fillStyle = '#fff'; g.fillRect(x - tw / 2, y - 18, tw, 35); g.strokeStyle = K; g.lineWidth = 2; g.strokeRect(x - tw / 2, y - 18, tw, 35); g.fillStyle = K; g.fillText(w[0], x - tw / 2 + 12, y + 8); disc(x + tw / 2, y - 18, 5, O);
      });
      spark(90, -135, 10, O); spark(-60, -140, 7, K);
    }],
    net: [540, 420, t => {
      const n = 56, V = [], a = t * .22;
      glow(0, 0, 220, .24);
      for (let i = 0; i < n; i++) { const yy = 1 - 2 * (i + .5) / n, r = Math.sqrt(1 - yy * yy), th = i * 2.39996 + a, m = .82 + R(i, 1) * .32, x = Math.cos(th) * r * m, y = yy * m, z = Math.sin(th) * r * m, y2 = y * .9 - z * .42, z2 = y * .42 + z * .9, k = 2.8 / (2.8 - z2); V.push([x, y2, z2, x * k * 165, y2 * k * 150, k]); }
      [0, 1, 2].forEach(o => { g.save(); g.rotate(o * 1.05 + .25); g.setLineDash([7, 9]); g.lineDashOffset = -t * 25; g.strokeStyle = o === 1 ? O : '#9a978d'; g.lineWidth = 1.4; g.beginPath(); g.ellipse(0, 0, 245, 80, 0, 0, TAU); g.stroke(); g.setLineDash([]); const an = 1 + o * 2 + t * (.8 + o * .25); for (let s = 0; s < 10; s++) disc(Math.cos(an - s * .07) * 245, Math.sin(an - s * .07) * 80, 8 - s * .6, orange(1 - s / 10)); g.restore(); });
      const E = [];
      V.forEach((p, i) => V.map((q, j) => [Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]), j]).filter(d => d[1] > i && d[0] < .8).sort((x, y) => x[0] - y[0]).slice(0, 3).forEach(d => E.push([i, d[1]])));
      E.forEach((e, i) => {
        const A = V[e[0]], B = V[e[1]], hot = i % 5 === 0;
        line(A[3], A[4], B[3], B[4], hot ? O : `rgba(17,17,19,${.2 + .5 * Math.max(0, (A[2] + B[2]) / 2 * .5 + .5)})`, hot ? 3 : 1.3);
        if (i % 4 === 0) { const f = frac(t * (.35 + R(i, 2) * .4) + R(i, 3)); for (let s = 0; s < 6; s++) { const u = f - s * .05; if (u < 0) break; disc(A[3] + (B[3] - A[3]) * u, A[4] + (B[4] - A[4]) * u, 5.5 - s * .7, orange(1 - s / 6)); } }
      });
      V.map((p, i) => [p, i]).sort((x, y) => x[0][2] - y[0][2]).forEach(([p, i]) => {
        const r = (4.5 + R(i, 4) * 4) * p[5];
        if (i % 7 === 2) {
          const w = frac(t * .5 + i * .13), pr = r * 2.3;
          ring(p[3], p[4], pr + w * 20, orange((1 - w) * .7), 2);
          const paper = i % 14 === 2, fill = paper ? '#fff' : O, ink = paper ? K : '#fff';
          disc(p[3], p[4], pr, fill); ring(p[3], p[4], pr, K, 2.4); disc(p[3], p[4] - pr * .22, pr * .28, ink); g.beginPath(); g.arc(p[3], p[4] + pr * .62, pr * .5, Math.PI, TAU); g.fill();
        } else { const c = i % 3 === 0; disc(p[3], p[4], r, c ? O : '#fff'); ring(p[3], p[4], r, c ? O : K, 2); }
      });
    }],
  };

  document.querySelectorAll('[data-beyond]').forEach(box => {
    const tabs = [...box.querySelectorAll('[role=tab]')], stages = [...box.querySelectorAll('.fb-stage')], minis = [...box.querySelectorAll('.fb-mini')];
    let at = 0, visible = false, running = false;
    function draw(ms) {
      const cv = stages[at].querySelector('canvas'), w = cv.clientWidth, h = cv.clientHeight;
      if (!w || !h) return false;
      const d = Math.min(devicePixelRatio || 1, 2);
      if (cv.width !== Math.round(w * d) || cv.height !== Math.round(h * d)) { cv.width = Math.round(w * d); cv.height = Math.round(h * d); }
      const [aw, ah, paint] = ART[cv.dataset.art], s = Math.min(w / aw, h / ah, 1.25);
      g = cv.getContext('2d'); g.setTransform(d, 0, 0, d, 0, 0); g.clearRect(0, 0, w, h); g.translate(w / 2, h / 2); g.scale(s, s);
      paint(still ? 1.3 : ms / 1000);
      return true;
    }
    function loop(ms) { if (visible && draw(ms) && !still) requestAnimationFrame(loop); else running = false; }
    const start = () => { if (!running) { running = true; requestAnimationFrame(loop); } };
    function pick(i, focus) {
      at = i;
      tabs.forEach((b, k) => { b.setAttribute('aria-selected', k === i); b.tabIndex = k === i ? 0 : -1; });
      stages.forEach((p, k) => { p.hidden = k !== i; });
      minis.forEach((m, k) => { m.hidden = k === i; });
      if (focus) tabs[i].focus();
      start();
    }
    tabs.forEach((b, i) => {
      b.tabIndex = i ? -1 : 0;
      b.addEventListener('click', () => pick(i));
      b.addEventListener('keydown', e => { const step = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (step) { e.preventDefault(); pick((i + step + tabs.length) % tabs.length, true); } });
    });
    /* a small card moves up into the big stage */
    minis.forEach(m => m.addEventListener('click', () => {
      pick(+m.dataset.go, true);
      if (tabs[at].getBoundingClientRect().top < 70) box.querySelector('.fb-tabs').scrollIntoView({ behavior: still ? 'auto' : 'smooth', block: 'center' });
    }));
    new IntersectionObserver(es => { visible = es[0].isIntersecting; if (visible) start(); }).observe(box);
    addEventListener('resize', start);
    document.fonts.ready.then(start);
  });
})();
