/* Behaviour for the shared sections: the musical-night artwork and FAQ chat. */
(() => {
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches;

  if (!still) document.querySelectorAll('[data-chat] .fb-turn').forEach(turn => {
    let timer;
    const finishReply = () => { clearTimeout(timer); turn.classList.remove('typing'); };
    turn.querySelector('summary').addEventListener('click', () => {
      finishReply();
      if (turn.open) return;
      turn.classList.add('typing');
      timer = setTimeout(finishReply, 320);
    });
    turn.addEventListener('toggle', () => { if (!turn.open) finishReply(); });
  });

  const TAU = Math.PI * 2, O = '#a9edff', K = '#e2eeff';
  let g;
  const R = (i, k) => { const x = Math.sin(i * 127.1 + (k || 0) * 311.7) * 43758.5453; return x - Math.floor(x); };
  const frac = x => x - Math.floor(x);
  const disc = (x, y, r, c) => { g.fillStyle = c; g.beginPath(); g.arc(x, y, r, 0, TAU); g.fill(); };
  const ring = (x, y, r, c, w) => { g.strokeStyle = c; g.lineWidth = w; g.beginPath(); g.arc(x, y, Math.max(0, r), 0, TAU); g.stroke(); };
  const line = (a, b, c, d, col, w) => { g.strokeStyle = col; g.lineWidth = w; g.beginPath(); g.moveTo(a, b); g.lineTo(c, d); g.stroke(); };
  const cyan = a => `rgba(169,237,255,${Math.max(0, Math.min(1, a))})`;
  const glow = (x, y, r, a) => { const q = g.createRadialGradient(x, y, 0, x, y, r); q.addColorStop(0, cyan(a)); q.addColorStop(1, cyan(0)); disc(x, y, r, q); };

  const paint = t => {
      const cx = -75;
      glow(cx, 0, 230, .26);
      for (let i = 0; i < 3; i++) { const q = frac(t * .22 + i / 3); ring(cx, 0, 50 + q * 160, cyan((1 - q) * .55), 5 - q * 3.5); }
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
  };

  document.querySelectorAll('canvas[data-art=music]').forEach(canvas => {
    let visible = false, frame;
    function draw(ms) {
      const { clientWidth: w, clientHeight: h } = canvas;
      if (!w || !h) return;
      const d = Math.min(devicePixelRatio || 1, 2);
      const pixelWidth = Math.round(w * d), pixelHeight = Math.round(h * d);
      if (canvas.width !== pixelWidth || canvas.height !== pixelHeight) {
        canvas.width = pixelWidth; canvas.height = pixelHeight;
      }
      const scale = Math.min(w / 760, h / 430);
      g = canvas.getContext('2d');
      g.setTransform(d, 0, 0, d, 0, 0);
      g.clearRect(0, 0, w, h);
      g.translate(w / 2, h / 2);
      g.scale(scale, scale);
      paint(still ? 1.3 : ms / 1000);
      if (visible && !still) frame = requestAnimationFrame(draw);
    }
    new IntersectionObserver(([entry]) => {
      visible = entry.isIntersecting;
      cancelAnimationFrame(frame);
      if (visible) frame = requestAnimationFrame(draw);
    }).observe(canvas);
    if (still) new ResizeObserver(() => { if (visible) draw(0); }).observe(canvas);
  });
})();
