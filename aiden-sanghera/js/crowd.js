/* Subscribers as phone lights in a dark crowd: one light for every address in the list. */
(() => {
const A = window.A, $ = A.$;
const Q = A.crowd = { count: null, lights: [], burst: null };
const rnd = i => { const x = Math.sin(i * 91.7 + 47.3) * 43758.5453; return x - Math.floor(x); };

/* One light through a cross-screen filter, computed per pixel: eight rays made of thin parallel lines whose
   colour splits from amber to teal with distance, like the ones in the concert photos. */
const sprite = () => {
  const n = 640, m = n / 2, c = document.createElement('canvas'); c.width = c.height = n; const g = c.getContext('2d'), im = g.createImageData(n, n), d = im.data;
  const ax = [0, 1, 2, 3].map(k => .1 + k * Math.PI / 4).map(a => [Math.cos(a), Math.sin(a)]);
  for (let y = 0, i = 0; y < n; y++) for (let x = 0; x < n; x++, i += 4) {
    const X = x - m, Y = y - m, r = Math.hypot(X, Y), edge = 1 - A.ss(m * .72, m * .98, r); let R = 0, G = 0, B = 0;
    if (edge > 0) {
      for (let k = 0; k < 4; k++) {
        const u = Math.abs(X * ax[k][0] + Y * ax[k][1]), v = -X * ax[k][1] + Y * ax[k][0], major = k % 2 === 0, L = major ? 92 : 44, gap = 1.7 + u * .011;
        const line = Math.exp(-v * v * .55) + .62 * Math.exp(-(v - gap * 2) * (v - gap * 2) * .6) + .62 * Math.exp(-(v + gap * 2) * (v + gap * 2) * .6) + .10 * Math.exp(-v * v * .02);
        const f = line * Math.exp(-u / L) * (major ? 1 : .6);
        if (f > .002) { const w = q => .55 + .45 * Math.cos(u * q); R += f * w(.105); G += f * w(.122) * .84; B += f * w(.148) * .66; }
      }
      const core = 3.4 * Math.exp(-r * r / 70) + .75 * Math.exp(-r / 13) + .13 * Math.exp(-r / 62);
      R += core; G += core * .84; B += core * .62;
    }
    const tone = q => 255 * (1 - Math.exp(-q * 1.7 * edge)); d[i] = tone(R); d[i + 1] = tone(G); d[i + 2] = tone(B); d[i + 3] = 255;
  }
  g.putImageData(im, 0, 0); return c;
};

const layout = () => {
  const n = Math.min(Q.count ?? 12, 260);
  while (Q.lights.length > n) Q.lights.pop();
  for (let i = Q.lights.length; i < n; i++) {
    // golden-ratio spread keeps them apart; the lower on the screen, the closer and bigger
    const d = Math.pow((i * .7548777 + .37) % 1, .8);
    Q.lights.push({ x: .04 + .92 * ((i * .5698403 + .81) % 1), d, p: rnd(i) * 6.28, s: .75 + rnd(i + 40) * .5, on: 0, wait: .15 + i * Math.min(.13, 2.2 / n) });
  }
};
Q.paint = () => {
  const S = A.C.subscribe, el = $('#sub-count'), n = Q.count;
  el.hidden = n == null; if (n != null) { $('#sub-n').textContent = n.toLocaleString('en-GB'); $('#sub-l').textContent = n === 1 ? (S.label || 'subscribers').replace(/s$/, '') : S.label || 'subscribers'; }
  A.$$('[data-subs]').forEach(e => { e.textContent = n == null ? '' : A.plural(n.toLocaleString('en-GB'), S.label || 'subscribers'); e.hidden = n == null; });
  layout();
};
Q.load = () => {
  const u = A.C.subscribe?.url; $('#subscribe').hidden = !u; if (!u) return;
  fetch(u).then(r => r.json()).then(d => { if (typeof d.count === 'number') { Q.count = d.count; Q.paint(); } }).catch(() => {});
};

Q.init = () => {
  const c = $('#crowd'), g = c.getContext('2d'), star = sprite(); let seen = 0;
  layout(); Q.paint(); Q.load();
  A.onTick((dt, t) => {
    if (!A.visible(c)) return;
    A.fitCanvas(c, 1.5); const w = c.width, h = c.height, k = w / Math.max(1, c.clientWidth);
    const r = c.getBoundingClientRect(); if (r.top < innerHeight * .75) seen += dt;
    g.setTransform(1, 0, 0, 1, 0, 0); g.globalCompositeOperation = 'source-over'; g.globalAlpha = 1; g.fillStyle = '#030304'; g.fillRect(0, 0, w, h);
    g.globalCompositeOperation = 'lighter';
    const small = c.clientWidth < 760, beat = A.playing ? A.bass : 0;
    for (const l of Q.lights) {
      if (seen > l.wait) l.on = A.damp(l.on, 1, 7, dt);
      if (l.on < .01) continue;
      const sway = A.reduced ? 0 : Math.sin(t * 1.15 + l.p * .35) * (8 + l.d * 22) * k, y = (small ? .5 : .4) + l.d * (small ? .46 : .54);
      const tw = .82 + .18 * Math.sin(t * (2.1 + l.s) + l.p) + beat * .55, sz = (190 + l.d * l.d * 640) * l.s * k * (small ? .6 : 1) * (.55 + .45 * l.on) * (.9 + tw * .15);
      const x = l.x * w + sway, Y = y * h - Math.abs(sway) * .18; g.globalAlpha = A.clamp(l.on * (.62 + l.d * .4) * tw); g.drawImage(star, x - sz / 2, Y - sz / 2, sz, sz);
    }
    if (Q.burst != null) { Q.burst += dt; const a = Math.exp(-Q.burst * 1.6), sz = (700 + 900 * a) * k; g.globalAlpha = A.clamp(a * 1.1); const x = w * .5, y = h * .6; g.drawImage(star, x - sz / 2, y - sz / 2, sz, sz); if (a < .02) Q.burst = null; }
    g.globalAlpha = 1;
  });

  $('#subform').addEventListener('submit', async e => {
    e.preventDefault();
    const f = e.target, i = f.querySelector('input'), b = f.querySelector('button'), m = $('#sub-msg');
    b.disabled = true; m.textContent = 'Subscribing…'; m.className = '';
    try {
      const r = await fetch(A.C.subscribe.url, { method: 'POST', body: JSON.stringify({ email: i.value.trim() }) }), d = await r.json();
      if (!d.ok) throw new Error(d.error || 'failed');
      if (typeof d.count === 'number') Q.count = d.count;
      if (!d.already) { Q.burst = 0; A.sound.flash(); }
      Q.paint(); i.value = ''; m.textContent = d.already ? "You're already subscribed. Thanks!" : "Thanks! You're subscribed.";
    } catch (err) { m.className = 'bad'; m.textContent = err.message === 'invalid' ? "That email address doesn't look right." : "Couldn't subscribe right now. Please try again later."; }
    b.disabled = false;
  });
};
})();
