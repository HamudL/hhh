/* Shared state, the frame loop and the page's temperature.
   One rule runs the whole site: the page is cold and the pointer is the only warm thing on it. */
(() => {
const ESC = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
const A = window.A = {
  $: s => document.querySelector(s),
  $$: s => [...document.querySelectorAll(s)],
  esc: s => String(s ?? '').replace(/[&<>"']/g, c => ESC[c]),
  clamp: (v, a = 0, b = 1) => v < a ? a : v > b ? b : v,
  lerp: (a, b, t) => a + (b - a) * t,
  ss: (a, b, x) => { x = A.clamp((x - a) / (b - a)); return x * x * (3 - 2 * x); },
  damp: (a, b, k, dt) => a + (b - a) * (1 - Math.exp(-k * dt)),
  C: window.CONTENT,
  reduced: matchMedia('(prefers-reduced-motion: reduce)').matches,
  touch: matchMedia('(hover: none)').matches,
  now: 0,
  // weather
  outside: null,            // real temperature at the artist's location, null until known
  base: 6, temp: 6, cold: 0, frost: 0,
  // what the song is doing this instant, 0..1
  voice: 0, bass: 0, air: 0, playing: false, progress: 0,
  pointer: { x: innerWidth * .5, y: innerHeight * .45, px: 0, py: 0, seen: false, down: false, t: -9 },
  ticks: [],
  onTick(f) { A.ticks.push(f); },
};

const P = A.pointer;
const move = e => { P.x = e.clientX; P.y = e.clientY; P.seen = true; P.t = A.now; };
addEventListener('pointermove', move, { passive: true });
addEventListener('pointerdown', e => { move(e); P.down = true; }, { passive: true });
addEventListener('pointerup', () => { P.down = false; }, { passive: true });
addEventListener('pointercancel', () => { P.down = false; }, { passive: true });
// Touch scrolling cancels pointer events; keep following the finger so it can still wipe the frost.
addEventListener('touchmove', e => {
  const t = e.touches[0]; if (!t) return;
  P.x = t.clientX; P.y = t.clientY; P.seen = true; P.t = A.now;
}, { passive: true });

A.visible = el => { const r = el.getBoundingClientRect(); return r.bottom > -40 && r.top < innerHeight + 40; };

/* Temperature: starts at what it really is in Karlsruhe, ends at COLDEST when the song does. */
A.COLDEST = -22;
const root = document.documentElement;
let shown = '', shownCold = '';
A.fmtTemp = t => { const r = Math.round(t); return (r < 0 ? '\u2212' + -r : r) + '°'; };
A.onTick(dt => {
  const goal = A.playing ? A.lerp(A.base, A.COLDEST, Math.pow(A.progress, .85)) : A.base;
  const rate = A.playing ? 5 : .9;
  A.temp += A.clamp(goal - A.temp, -rate * dt, rate * dt);
  A.cold = A.clamp((9 - A.temp) / 31);
  A.frost = A.clamp(-A.temp / 21);
  const s = A.fmtTemp(A.temp), c = (A.cold * 100).toFixed(1) + '%';
  if (s !== shown) { shown = s; A.$$('[data-temp]').forEach(e => { e.textContent = s; }); }
  if (c !== shownCold) { shownCold = c; root.style.setProperty('--cold', c); }
});
A.loadWeather = async () => {
  const c = A.C.coords; if (!c) return;
  try {
    const r = await fetch(`https://api.open-meteo.com/v1/forecast?latitude=${c[0]}&longitude=${c[1]}&current=temperature_2m`);
    const t = (await r.json()).current?.temperature_2m;
    if (typeof t !== 'number') return;
    A.outside = t; A.base = t; if (!A.playing) A.temp = t;
    A.$$('[data-outside]').forEach(e => { e.textContent = `, ${A.fmtTemp(t)}\u00a0right\u00a0now`; });
  } catch (_) { /* offline or rate limited: the page simply starts at a mild 6° and does not claim it's real */ }
};

/* Frame loop */
let last = 0;
const frame = ms => {
  const t = ms / 1000, dt = Math.min(.05, t - last || .016); last = t; A.now = t;
  for (const f of A.ticks) f(dt, t);
  P.px = P.x; P.py = P.y;
  requestAnimationFrame(frame);
};
A.start = () => requestAnimationFrame(frame);

/* Small WebGL2 helpers */
A.gl = {
  ctx(canvas, opt) {
    try { return canvas.getContext('webgl2', { alpha: true, premultipliedAlpha: true, antialias: false, powerPreference: 'high-performance', ...opt }); } catch (_) { return null; }
  },
  prog(gl, vs, fs) {
    const p = gl.createProgram();
    for (const [t, src] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) {
      const s = gl.createShader(t);
      gl.shaderSource(s, '#version 300 es\nprecision highp float;precision highp int;precision highp sampler2D;\n' + src);
      gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS) && !gl.isContextLost()) throw new Error(gl.getShaderInfoLog(s));
      gl.attachShader(p, s);
    }
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS) && !gl.isContextLost()) throw new Error(gl.getProgramInfoLog(p));
    const u = {}, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS) || 0;
    for (let i = 0; i < n; i++) { const a = gl.getActiveUniform(p, i); u[a.name.replace('[0]', '')] = gl.getUniformLocation(p, a.name); }
    return { p, u };
  },
  tex(gl, src, o = {}) {
    const t = gl.createTexture(), f = o.filter || gl.LINEAR;
    gl.bindTexture(gl.TEXTURE_2D, t);
    if (src && src.nodeName) gl.texImage2D(gl.TEXTURE_2D, 0, o.i || gl.RGBA8, o.f || gl.RGBA, o.t || gl.UNSIGNED_BYTE, src);
    else gl.texImage2D(gl.TEXTURE_2D, 0, o.i || gl.RGBA8, o.w, o.h, 0, o.f || gl.RGBA, o.t || gl.UNSIGNED_BYTE, src || null);
    if (o.mip) gl.generateMipmap(gl.TEXTURE_2D);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, o.mip ? gl.LINEAR_MIPMAP_LINEAR : f);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, f);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    return t;
  },
  fbo(gl, tex) {
    const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tex, 0);
    return f;
  },
  bind(gl, unit, tex, loc) { gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, tex); gl.uniform1i(loc, unit); },
  QUAD: 'out vec2 v;void main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);v=p;gl_Position=vec4(p*2.-1.,0.,1.);}',
};
A.asset = p => (window.INLINE && window.INLINE[p]) || p;   // the single-file build carries its files along
A.img = src => new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = no; if (/^http/.test(new URL(src, location.href))) i.crossOrigin = 'anonymous'; i.src = src; });   // WebGL refuses pictures a host redirects elsewhere unless they were asked for this way
A.fitCanvas = (c, max = 2) => {
  const d = Math.min(devicePixelRatio || 1, max), w = Math.round(c.clientWidth * d), h = Math.round(c.clientHeight * d);
  if (c.width === w && c.height === h) return false;
  c.width = w; c.height = h; return true;
};
A.toast = (m, ms = 2600) => {
  const t = A.$('#toast'); t.textContent = m; t.classList.add('on');
  clearTimeout(A.toastT); A.toastT = setTimeout(() => t.classList.remove('on'), ms);
};
A.plural = (n, w) => `${n} ${+n === 1 ? w.replace(/s$/, '') : w}`;
A.fmtTime = s => { s = Math.max(0, Math.floor(s || 0)); return Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0'); };
A.fmtDate = d => { if (!d) return ''; const t = new Date(d + 'T00:00'); return isNaN(t) ? d : t.toLocaleDateString('en-GB', { year: 'numeric', month: 'long', day: 'numeric' }); };
})();
