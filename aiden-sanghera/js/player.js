/* The song, the ice hanging off the top bar (which is the seek bar), and the small synthesised sounds. */
(() => {
const A = window.A, $ = A.$;

/* ---------- song ---------- */
const au = new Audio(); au.preload = 'none';
const P = A.player = { au, i: 0, env: null };
const list = () => A.C.music.filter(m => m.audio);
P.list = list;
P.cur = () => list()[P.i];

const decode = m => {
  if (!m.env) return null;
  const b = atob(m.env), d = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) d[i] = b.charCodeAt(i);
  return { d, fps: m.fps, n: d.length / 3 };
};
let loaded = '';
P.load = () => {
  const m = P.cur(); if (!m) return;
  const src = A.mediaURL(m.audio);
  if (loaded !== src) { loaded = src; au.src = src; P.env = decode(m); }
};
P.dur = () => (isFinite(au.duration) && au.duration) || P.cur()?.dur || 0;
P.play = () => {
  if (!P.cur()) return;
  P.load();
  if (au.ended) au.currentTime = 0;
  au.play().catch(() => A.toast("This browser won't play the song."));
};
P.pause = () => au.pause();
P.toggle = () => { A.sound.wake(); au.paused ? P.play() : P.pause(); };
P.seek = f => { P.load(); const d = P.dur(), go = () => { au.currentTime = A.clamp(f, 0, .999) * (P.dur() || d); }; if (au.readyState) go(); else { au.preload = 'metadata'; au.addEventListener('loadedmetadata', go, { once: true }); au.load(); } };
P.go = (id, f) => { const k = list().findIndex(m => m.id === id); if (k < 0) return; if (k !== P.i) { P.i = k; loaded = ''; P.load(); P.paint(); } if (f != null) P.seek(f); };
P.skip = d => { const n = list().length; if (n < 2) return; const on = !au.paused; P.i = (P.i + d + n) % n; loaded = ''; P.load(); P.paint(); if (on) P.play(); };

const sync = () => { A.playing = !au.paused && !au.ended; document.body.classList.toggle('playing', A.playing); P.paint(); };
['play', 'playing', 'pause', 'ended'].forEach(e => au.addEventListener(e, sync));
au.addEventListener('ended', () => { if (list().length > 1) { P.skip(1); P.play(); } });
P.paint = () => {
  const m = P.cur(); $('#bar').classList.toggle('empty', !m);
  if (!m) return;
  $('#np-title').textContent = m.title; $('#np-sub').textContent = m.sub || '';
  A.$$('[data-toggle]').forEach(b => { const mine = !b.dataset.toggle || b.dataset.toggle === m.id, on = A.playing && mine; b.classList.toggle('on', on); b.setAttribute('aria-label', `${on ? 'Pause' : 'Play'} ${b.dataset.title || m.title}`); });
  A.$$('.skip').forEach(b => { b.hidden = list().length < 2; });
};

A.onTick(() => {
  const m = P.cur(), d = P.dur(), t = au.currentTime;
  A.progress = m && d ? A.clamp(t / d) : 0;
  const e = P.env;
  if (A.playing && e) {
    const f = (t + .03) * e.fps, i = Math.min(e.n - 2, Math.floor(f)), k = f - i, g = c => A.lerp(e.d[i * 3 + c], e.d[i * 3 + 3 + c], k) / 255;
    if (i >= 0) { A.voice = g(0); A.bass = g(1); A.air = g(2); }
  } else { A.voice *= .85; A.bass *= .85; A.air *= .85; }
});

/* ---------- small sounds ---------- */
let ctx, out;
const S = A.sound = {
  muted: false,
  wake() { if (!ctx) try { ctx = new (window.AudioContext || window.webkitAudioContext)(); out = ctx.createGain(); out.gain.value = S.muted ? 0 : 1; out.connect(ctx.destination); } catch (_) {} if (ctx?.state === 'suspended') ctx.resume(); },
  mute(v) { S.muted = v; au.muted = v; if (out) out.gain.setTargetAtTime(v ? 0 : 1, ctx.currentTime, .02); },
  // Whiskers are tuned to the song: G minor pentatonic, low on the left, high on the right.
  NOTES: [293.66, 233.08, 196, 392, 466.16, 349.23],
  cache: {},
  pluck(i, vel) {
    if (!ctx || ctx.state !== 'running' || S.muted) return;
    let b = S.cache[i];
    if (!b) {
      const sr = ctx.sampleRate, n = Math.floor(sr * 1.8), L = Math.round(sr / S.NOTES[i]), d = new Float32Array(n);
      for (let k = 0; k < L; k++) d[k] = Math.random() * 2 - 1;
      for (let r = 0; r < 3; r++) for (let k = L - 1; k > 0; k--) d[k] = (d[k] + d[k - 1]) / 2;
      for (let k = L; k < n; k++) d[k] = (d[k - L] + (d[k - L - 1] || 0)) * .4985;
      let mx = 0; for (const v of d) mx = Math.max(mx, Math.abs(v)); for (let k = 0; k < n; k++) d[k] *= Math.min(1, (n - k) / (sr * .1)) / mx;
      b = S.cache[i] = ctx.createBuffer(1, n, sr); b.copyToChannel(d, 0);
    }
    const s = ctx.createBufferSource(), g = ctx.createGain(), p = ctx.createStereoPanner?.();
    s.buffer = b; g.gain.value = .16 * vel; s.connect(g);
    if (p) { p.pan.value = i < 3 ? -.5 : .5; g.connect(p).connect(out); } else g.connect(out);
    s.start();
  },
  // Point-and-shoot: shutter click, the pop, then the capacitor whining back up.
  flash() {
    if (!ctx || ctx.state !== 'running' || S.muted) return;
    const t = ctx.currentTime, sr = ctx.sampleRate;
    if (!S.nb) { S.nb = ctx.createBuffer(1, sr * .2, sr); const d = S.nb.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = (Math.random() * 2 - 1); }
    for (const [at, dur, f, g] of [[0, .018, 3200, .22], [.03, .05, 1100, .2], [.1, .02, 2600, .12]]) {
      const s = ctx.createBufferSource(), b = ctx.createBiquadFilter(), v = ctx.createGain(); s.buffer = S.nb; b.type = 'bandpass'; b.frequency.value = f; b.Q.value = 1.2;
      v.gain.setValueAtTime(g, t + at); v.gain.exponentialRampToValueAtTime(.0008, t + at + dur); s.connect(b).connect(v).connect(out); s.start(t + at); s.stop(t + at + dur);
    }
    const o = ctx.createOscillator(), v = ctx.createGain(); o.type = 'sine'; o.frequency.setValueAtTime(2400, t + .2); o.frequency.exponentialRampToValueAtTime(8800, t + 1.9);
    v.gain.setValueAtTime(0, t + .2); v.gain.linearRampToValueAtTime(.007, t + .5); v.gain.linearRampToValueAtTime(0, t + 2); o.connect(v).connect(out); o.start(t + .2); o.stop(t + 2);
  },
};
addEventListener('pointerdown', S.wake, { passive: true }); addEventListener('keydown', S.wake);

/* ---------- ice ---------- */
const Ice = A.ice = { len: [], drops: [], hover: -1 };
Ice.init = () => {
  const c = $('#ice'), g = c.getContext('2d'), seek = $('#seek'), bar = $('#bar'), tip = $('#seek-tip');
  const rnd = i => { const x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
  let hx = -1, drag = false;
  const frac = e => { const r = c.getBoundingClientRect(); return A.clamp((e.clientX - r.left) / r.width); };
  seek.addEventListener('pointermove', e => { hx = e.clientX; const f = frac(e); tip.textContent = A.fmtTime(f * P.dur()); tip.style.left = A.clamp(e.clientX, 30, innerWidth - 30) + 'px'; bar.classList.add('seeking'); if (drag) P.seek(f); });
  seek.addEventListener('pointerleave', () => { hx = -1; if (!drag) bar.classList.remove('seeking'); });
  seek.addEventListener('pointerdown', e => { drag = true; seek.setPointerCapture(e.pointerId); P.seek(frac(e)); if (au.paused) P.play(); });
  const up = () => { drag = false; if (A.touch) bar.classList.remove('seeking'); }; seek.addEventListener('pointerup', up); seek.addEventListener('pointercancel', up);
  seek.addEventListener('keydown', e => {
    const d = P.dur(), k = { ArrowRight: 5, ArrowUp: 5, ArrowLeft: -5, ArrowDown: -5, PageUp: 20, PageDown: -20 }[e.key];
    if (k) { e.preventDefault(); P.seek((au.currentTime + k) / d); } else if (e.key === 'Home') { e.preventDefault(); P.seek(0); } else if (e.key === 'End') { e.preventDefault(); P.seek(.99); } else if (e.key === ' ' || e.key === 'Enter') { e.preventDefault(); P.toggle(); }
  });
  let clock = '', aria = -1;
  A.onTick(dt => {
    const m = P.cur(); if (!m) return;
    const resized = A.fitCanvas(c, 2), d = c.width / Math.max(1, c.clientWidth), w = c.clientWidth, h = c.clientHeight;
    const step = w < 700 ? 6.5 : 9, n = Math.floor(w / step), pk = m.peaks || [];
    if (resized || Ice.len.length !== n) Ice.len = Array.from({ length: n }, (_, i) => Ice.len[i] || 0);
    g.setTransform(d, 0, 0, d, 0, 0); g.clearRect(0, 0, w, h);
    const ink = getComputedStyle(bar).getPropertyValue('--bar').trim() || '#1b1a20';
    g.fillStyle = ink; g.beginPath(); g.moveTo(0, -2);
    const head = A.progress * n, ptr = A.pointer, near = ptr.seen && ptr.y < 170 && A.now - ptr.t < 1.5;
    for (let i = 0; i < n; i++) {
      const f = i / n, a = (pk[Math.floor(f * pk.length)] ?? 30) / 99, r = rnd(i), r2 = rnd(i + 900);
      const frozen = A.clamp(head - i, 0, 1);
      let goal = 3 + a * 9 * (.5 + r) + frozen * (6 + Math.pow(a, 1.15) * (h - 26) * (.45 + .55 * r));
      if (hx >= 0) { const q = Math.abs(i * step - hx); if (q < 60) goal += (1 - q / 60) * 9; }
      else if (near && frozen) { const q = Math.hypot(i * step - ptr.x, 60 + goal * .5 - ptr.y); if (q < 70) { goal *= .35 + .65 * q / 70; if (Math.random() < dt * .9) Ice.drops.push([i * step, Ice.len[i], 30, 1.4 + r2 * 1.4]); } }
      if (A.playing && Math.abs(head - i) < 1.6) goal += A.voice * 10;
      Ice.len[i] = A.damp(Ice.len[i], goal, goal > Ice.len[i] ? 7 : 4, dt);
      const L = Ice.len[i], x = i * step, bw = step * (.78 + r2 * .5), tipx = x + step / 2 + (r - .5) * 2.4;
      g.lineTo(x + step / 2 - bw / 2, -2);
      g.bezierCurveTo(x + step / 2 - bw * .36, L * .3, tipx - .9, L * .7, tipx, L);
      g.bezierCurveTo(tipx + .9, L * .7, x + step / 2 + bw * .36, L * .3, x + step / 2 + bw / 2, -2);
    }
    g.lineTo(w, -2); g.fill();
    for (const q of Ice.drops) { q[2] += 900 * dt; q[1] += q[2] * dt; g.beginPath(); g.ellipse(q[0], q[1], q[3] * .8, q[3] * 1.5, 0, 0, 7); g.fill(); }
    Ice.drops = Ice.drops.filter(q => q[1] < h + 10);
    const s = `${A.fmtTime(au.currentTime)} / ${A.fmtTime(P.dur())}`;
    if (s !== clock) { clock = s; $('#np-time').textContent = s; const v = Math.round(A.progress * 100); if (v !== aria) { aria = v; seek.setAttribute('aria-valuenow', v); } seek.setAttribute('aria-valuetext', `${A.fmtTime(au.currentTime)} of ${A.fmtTime(P.dur())}`); }
  });
};
})();
