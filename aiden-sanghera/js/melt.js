/* Lettering that melts and refreezes.
   "Climate Crisis" has one axis, YEAR: 1979 is solid ice, 2050 is what is left of it.
   The page temperature sets the resting state, the pointer melts whatever it is close to. */
(() => {
const A = window.A;
const SOLID = 1979, GONE = 2050;
const blocks = new Set();
const io = 'IntersectionObserver' in window ? new IntersectionObserver(es => es.forEach(e => { const b = e.target._melt; if (b) b.on = e.isIntersecting; }), { rootMargin: '80px' }) : null;

A.melt = {
  /* el: element whose text becomes letters. opt.year(i, n) can override the resting year. */
  set(el, text, opt = {}) {
    text = text ?? el.textContent;
    el.textContent = ''; el.setAttribute('aria-label', text); if (!/^(H[1-6]|A|BUTTON)$/.test(el.tagName)) el.setAttribute('role', 'text');
    const L = [];
    String(text).split(/(\s+)/).forEach(w => {
      if (!w) return;
      if (/^\s+$/.test(w)) { el.append(' '); return; }
      const word = document.createElement('span'); word.className = 'w'; word.setAttribute('aria-hidden', 'true');
      for (const ch of w) { const s = document.createElement('span'); s.className = 'l'; s.textContent = ch; word.append(s); L.push({ s, y: 2015, drawn: 0, x: 0, cy: 0 }); }
      el.append(word);
    });
    const b = { el, L, on: !io, opt, box: null };
    if (el._melt) blocks.delete(el._melt); el._melt = b; blocks.add(b); io?.observe(el);
    return b;
  },
  clean() { for (const b of blocks) if (!b.el.isConnected) { blocks.delete(b); io?.unobserve(b.el); } },
  /* Scale text so its longest line is exactly as wide as its box. */
  fit(el, max = 1e9, min = 12) {
    const w = el.clientWidth; if (!w) return;
    el.style.fontSize = '100px'; el.style.whiteSpace = 'nowrap';
    const r = document.createRange(); r.selectNodeContents(el); const tw = r.getBoundingClientRect().width;
    if (tw) el.style.fontSize = A.clamp(100 * w / tw * .997, min, max).toFixed(2) + 'px';
  },
};
A.restYear = () => A.lerp(2040, SOLID, A.clamp(A.cold * (A.playing ? 1.35 : 1.02)));

A.onTick(dt => {
  const P = A.pointer, warm = P.seen && (!A.touch || A.now - P.t < 1.2) && !A.reduced, rest = A.restYear();
  for (const b of blocks) {
    if (!b.on) continue;
    const r = b.el.getBoundingClientRect(); if (r.bottom < -60 || r.top > innerHeight + 60) continue;
    const fs = b.fs = b.fs && b.fw === r.width ? b.fs : parseFloat(getComputedStyle(b.el).fontSize); b.fw = r.width;
    const R = A.clamp(fs * 1.15, 70, 210);
    const close = warm && P.x > r.left - R && P.x < r.right + R && P.y > r.top - R && P.y < r.bottom + R;
    // measuring letters is only worth it while the pointer is close
    if (close && (!b.box || b.bw !== r.width || b.bh !== r.height)) { b.box = b.L.map(l => { const q = l.s.getBoundingClientRect(); return [q.left + q.width / 2 - r.left, q.top + q.height / 2 - r.top]; }); b.bw = r.width; b.bh = r.height; }
    for (let i = 0; i < b.L.length; i++) {
      const l = b.L[i]; let goal = b.opt.year ? b.opt.year(i, b.L.length, rest) : rest, k = 2.2;
      if (close) { const d = Math.hypot(P.x - r.left - b.box[i][0], P.y - r.top - b.box[i][1]), h = 1 - A.ss(R * .2, R, d); if (h > 0) { goal = A.lerp(goal, GONE, h); k = 9; } }
      l.y = A.damp(l.y, goal, goal > l.y ? k : A.playing ? 7 : 2.6, dt);
      const y = Math.round(l.y * 2) / 2;
      if (y !== l.drawn) { l.drawn = y; l.s.style.fontVariationSettings = `"YEAR" ${y}`; }
    }
  }
});
A.SOLID = SOLID; A.GONE = GONE;
})();
