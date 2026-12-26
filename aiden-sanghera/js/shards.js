/* Ice. Hard crystals punch in from the edges of the screen: the first ones the moment the song starts, more on
   every beat, everything at once when the drums come in. Touch them and they shatter. Pause and they all come down.
   Each crystal is one instance of a six-sided prism with a crooked tip, drawn flat and inked like the tiger. */
(() => {
const A = window.A, G = A.gl;
const MAX = 460;

/* Corner points of the prism: 0-3 root, 4-7 shoulder, 8 tip. Triangles carry which facet they belong to and
   which of their edges are outline (2), ridge (1) or nothing (0). */
const TRI = [];
const tri = (a, b, c, f, ea, eb, ec) => TRI.push([a, b, c, f, ea, eb, ec]);   // ea = edge opposite a, and so on
for (let i = 0; i < 3; i++) {                                                // body: three long facets
  const l = i === 0 ? 2 : 1, r = i === 2 ? 2 : 1;
  tri(i, i + 1, i + 4, i, 0, l, 3); tri(i + 1, i + 5, i + 4, i, 1, 0, r);
}
tri(4, 5, 8, 3, 1, 2, 1); tri(5, 6, 8, 4, 1, 1, 1); tri(6, 7, 8, 5, 2, 1, 1); // tip: three small ones
const VS = `layout(location=0)in vec3 a;layout(location=1)in vec3 e;layout(location=2)in vec3 b;layout(location=3)in vec4 i0;layout(location=4)in vec4 i1;layout(location=5)in vec4 i2;
uniform vec2 uV,uJolt;
out vec3 vB;flat out vec3 vE;out vec2 q;flat out vec4 fx;flat out vec3 nr;flat out float facet;out vec2 scr;
float h(float k){return fract(sin(i1.y*91.7+k*47.3)*4375.85);}
void main(){
  float r1=mix(-.6,-.12,h(1.)),r2=mix(.14,.62,h(2.)),sl=mix(.5,.8,h(3.)),sr=mix(.5,.8,h(4.)),root=i2.x;
  int k=int(a.x);vec2 p;                                     // p.x across, p.y along
  if(k<4){float w=k==0?-.86:k==1?r1:k==2?r2:.86;p=vec2(w*mix(.62,1.,root),mix((h(float(k)+9.)-.5)*.34,0.,root));}
  else if(k<8){p=k==4?vec2(-1.,sl):k==5?vec2(r1,sl+.06+.09*h(5.)):k==6?vec2(r2,sr+.05+.09*h(6.)):vec2(1.,sr);}
  else p=vec2((h(7.)-.5)*1.1,1.);
  float g=i1.z;vec2 ax=vec2(cos(i0.z),sin(i0.z)),ac=vec2(-ax.y,ax.x);
  vec2 l=vec2(p.x*i1.x*(.3+.7*min(g,1.)),p.y*i0.w*g);
  vec2 s=i0.xy+ax*l.y+ac*l.x+uJolt;
  float f=a.y,side=f==0.||f==3.?-1.:f==2.||f==5.?1.:(h(8.)-.5)*.5,tip=f>2.5?1.:0.;
  nr=normalize(vec3(ac*side*.95+ax*tip*.7,.62));
  vB=b;vE=e;q=l;fx=vec4(i1.y,i1.w,i2.y,i0.w*g);facet=f;scr=s;
  gl_Position=vec4(s.x/uV.x*2.-1.,1.-s.y/uV.y*2.,0.,1.);
}`;
const FS = `in vec3 vB;flat in vec3 vE;in vec2 q;flat in vec4 fx;flat in vec3 nr;flat in float facet;in vec2 scr;out vec4 o;
uniform sampler2D uNoise;uniform vec2 uPtr;uniform float uNight,uBeat,uDpr;
float line(float b,float w){float d=b/max(fwidth(b),1e-5)/uDpr;return 1.-smoothstep(w-.6,w+.6,d);}
void main(){
  float sd=fx.x*13.7;
  vec3 L=normalize(vec3(-.55,-.72,.5));float dif=dot(nr,L)*.62+.36;
  vec2 to=uPtr-scr;float pd=length(to);dif+=max(0.,dot(nr,normalize(vec3(to,90.))))*.35*exp(-pd/260.);
  float len=texture(uNoise,vec2(q.x*.021+sd,q.y*.0026+facet*.31)).r-.5;          // grain running along the crystal
  vec2 grit=texture(uNoise,scr*.013).ba-.5;float fine=grit.y*.6;
  dif+=len*.62+fine*.16;
  // cleavage planes: thin bright steps cutting across the facets
  float cl=q.y+q.x*(facet==0.||facet==3.?1.5:facet==1.||facet==4.?-.6:-1.7);
  float cell=floor(cl/23.),on=fract(sin(cell*12.9+fx.x*78.2+facet*3.1)*4375.5);
  float step_=on>.62?line(abs(fract(cl/23.)-.5)*23.,.55)*.75:0.;dif+=(on-.5)*.17;
  vec3 deep=vec3(.055,.125,.185),mid=vec3(.235,.475,.61),pale=vec3(.66,.86,.94),white=vec3(.965,.99,1.);
  float t=clamp(dif,0.,1.);
  vec3 c=t<.36?mix(deep,mid,smoothstep(.12,.36,t)):t<.62?mix(mid,pale,smoothstep(.40,.60,t)):mix(pale,white,smoothstep(.64,.80,t));
  c=mix(c,c*vec3(.72,.8,.86),uNight*.55);
  // the root is packed with snow, the tip is clear
  float u=q.y/max(fx.w,1.),rime=smoothstep(.42,.0,u+grit.x*.5)*fx.z;
  c=mix(c,mix(white,pale,uNight*.4)*(.9+fine*.35),rime*.85);
  float ridge=0.,ink=0.,cut=0.,rim=1.,inkw=mix(1.,2.1,smoothstep(40.,190.,fx.w));
  for(int i=0;i<3;i++){float k=vE[i];if(k>.5&&k<1.5)ridge=max(ridge,line(vB[i],.8));else if(k>1.5&&k<2.5){ink=max(ink,line(vB[i],inkw));rim=min(rim,vB[i]/max(fwidth(vB[i]),1e-5));}else if(k>2.5)cut=max(cut,line(vB[i],1.9)*(1.-fx.z));}
  c=mix(c,white,max(ridge*.95,step_));
  c+=fx.y*vec3(.75,.85,.9)+uBeat*.16*smoothstep(.3,.9,t);
  c=mix(c,mix(vec3(.106,.1,.126),vec3(.01,.02,.03),uNight),max(ink,cut));
  float a=mix(.86,.97,smoothstep(.25,.7,t));a=max(a,max(ink,rime))*clamp(rim,0.,1.);
  o=vec4(min(c,1.)*a,a);
}`;
/* rime: the crust of snow the crystals stand in */
const FS_R = `in vec2 v;out vec4 o;uniform sampler2D uNoise;uniform vec2 uV;uniform float uAmt,uNight,uFlash;
void main(){vec2 p=vec2(v.x,1.-v.y)*uV;float e=min(min(p.x,uV.x-p.x),uV.y-p.y);
  float far=(5.+min(uV.x,uV.y)*.03*uAmt)*uAmt*5.9;if(uFlash<=0.&&e>far)discard;
  float n=texture(uNoise,p*.0042).r*.6+texture(uNoise,p*.021).b*.4,g=texture(uNoise,p*.11).a;
  float w=(5.+min(uV.x,uV.y)*.03*uAmt)*uAmt*(.1+2.*n);float a=smoothstep(w,w*.8,e)*.96;a=max(a,step(e,w*2.8)*step(.86-.3*smoothstep(w*2.6,0.,e),g)*.85);
  a=max(a*step(.01,uAmt),uFlash*(.18+.5*smoothstep(min(uV.x,uV.y)*.5,0.,e)));
  vec3 c=mix(vec3(.95,.985,1.),vec3(.62,.75,.83),uNight*.6)*(.93+.1*g);o=vec4(c*a,a);}`;
/* cracks across the glass */
const VS_C = `layout(location=0)in vec4 a;uniform vec2 uV,uJolt;out vec2 w;void main(){w=a.zw;vec2 s=a.xy+uJolt;gl_Position=vec4(s.x/uV.x*2.-1.,1.-s.y/uV.y*2.,0.,1.);}`;
const FS_C = `in vec2 w;out vec4 o;void main(){float k=w.x,f=fwidth(k);float core=smoothstep(-.35-f,-.35+f,k)*(1.-smoothstep(.75-f,.75+f,k));float a=w.y*mix(.8,1.,core)*clamp((1.-abs(k))/f,0.,1.);o=vec4(mix(vec3(.106,.1,.126),vec3(1.),core)*a,a);}`;

const F = A.shards = { on: false, amount: 0, broken: 0, list: [], dpr: 1.75 };
const R = (a, b) => a + Math.random() * (b - a);

F.init = () => {
  const canvas = A.$('#frost'), gl = G.ctx(canvas);
  if (!gl) { canvas.remove(); return; }
  let prog, rime, crk;
  try { prog = G.prog(gl, VS, FS); rime = G.prog(gl, G.QUAD, FS_R); crk = G.prog(gl, VS_C, FS_C); } catch (e) { console.warn('ice off', e); canvas.remove(); return; }
  const noise = A.noiseTex(gl), empty = gl.createVertexArray();
  const tv = new Float32Array(TRI.length * 3 * 9);
  TRI.forEach((t, i) => { for (let c = 0; c < 3; c++) tv.set([t[c], t[3], 0, t[4], t[5], t[6], +(c === 0), +(c === 1), +(c === 2)], (i * 3 + c) * 9); });
  const vao = gl.createVertexArray(); gl.bindVertexArray(vao);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, tv, gl.STATIC_DRAW);
  for (let k = 0; k < 3; k++) { gl.enableVertexAttribArray(k); gl.vertexAttribPointer(k, 3, gl.FLOAT, false, 36, k * 12); }
  const inst = new Float32Array(MAX * 12), ib = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, ib); gl.bufferData(gl.ARRAY_BUFFER, inst.byteLength, gl.DYNAMIC_DRAW);
  for (let k = 0; k < 3; k++) { gl.enableVertexAttribArray(3 + k); gl.vertexAttribPointer(3 + k, 4, gl.FLOAT, false, 48, k * 16); gl.vertexAttribDivisor(3 + k, 1); }
  const cvao = gl.createVertexArray(), cb = gl.createBuffer(), cd = new Float32Array(4096 * 4); gl.bindVertexArray(cvao); gl.bindBuffer(gl.ARRAY_BUFFER, cb); gl.bufferData(gl.ARRAY_BUFFER, cd.byteLength, gl.DYNAMIC_DRAW);
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 4, gl.FLOAT, false, 0, 0); gl.bindVertexArray(null);

  let vw = 0, vh = 0, list = [], debris = [], cracks = [], lost = false, jolt = 0, flash = 0, beat = 0, wave = 0, still = 0, clean = true;
  canvas.addEventListener('webglcontextlost', e => { e.preventDefault(); lost = true; canvas.style.display = 'none'; });

  /* Where crystals can grow. Same rules for every screen: clusters along three edges, the big ones in the corners. */
  const grow = () => {
    vw = innerWidth; vh = innerHeight; list = []; const S = Math.min(vw, vh), small = vw < 700;
    const cluster = (x, y, nx, ny, size, late) => {
      const lean = Math.atan2(vh * .46 - y, vw * .5 - x), base = Math.atan2(ny, nx), n = small ? 3 : 4;
      let turn = lean - base; turn = Math.atan2(Math.sin(turn), Math.cos(turn)) * .5;
      for (let i = 0; i <= n; i++) {
        const big = i === 0, f = big ? 0 : (i / n - .5) * 2 + R(-.18, .18), L = Math.max(small ? 30 : 44, S * size * (big ? R(.95, 1.2) : R(.42, .82) * (1 - Math.abs(f) * .25)));
        const off = f * S * size * .5, a = base + turn + f * .8 + R(-.12, .12);
        list.push({ x: x - ny * off - Math.cos(a) * 14, y: y + nx * off - Math.sin(a) * 14, a, L: L + 14, w: Math.max(small ? 5.5 : 7.5, L * R(.095, .15)), seed: Math.random(), at: big ? late : A.clamp(late * R(.25, 1.05)), g: 0, v: 0, up: 0, wait: 0, lit: 0, rest: 0 });
      }
    };
    const top = 54, sideN = Math.round((vh - top) / (small ? 104 : 128)), botN = Math.round(vw / (small ? 92 : 150));
    for (const sx of [0, 1]) for (let i = 0; i < sideN; i++) {
      const y = top + (i + R(.25, .75)) / sideN * (vh - top), k = Math.abs(y / vh - .52) * 2;     // shorter halfway down, where people read
      cluster(sx * vw, y, sx ? -1 : 1, 0, R(.8, 1.2) * A.lerp(small ? .15 : .1, small ? .3 : .23, k * k), A.lerp(.5, .3, k) + R(-.15, .3));
    }
    for (let i = 0; i < botN; i++) { const x = (i + R(.3, .7)) / botN * vw, k = Math.abs(x / vw - .5) * 2; cluster(x, vh, 0, -1, R(.8, 1.2) * A.lerp(small ? .13 : .085, small ? .3 : .2, k * k * k), A.lerp(.6, .3, k) + R(-.12, .25)); }
    for (const [x, y, nx, ny] of [[0, vh, .74, -.67], [vw, vh, -.74, -.67], [0, top, .8, .6], [vw, top, -.8, .6]]) cluster(x, y, nx, ny, small ? (y > top ? R(.44, .54) : R(.27, .35)) : R(.36, .45), y > top ? .78 : .86);   // these wait for the drop
    list.sort((p, q) => q.L - p.L); if (list.length > MAX - 170) list.length = MAX - 170; F.list = list;
  };
  grow();
  // The address bar sliding in and out on phones is not a new screen.
  let rz; addEventListener('resize', () => { clearTimeout(rz); rz = setTimeout(() => { if (Math.abs(innerWidth - vw) > 4 || Math.abs(innerHeight - vh) > 140) { grow(); wave = .25; } }, 160); });

  const chip = (x, y, a, L, w, seed, vx, vy) => { if (debris.length < 165) debris.push({ x, y, a, L, w, seed, vx, vy, va: R(-7, 7), t: 0 }); };
  const smash = (c, vx = 0, vy = 0, loud = 1) => {
    const L = c.L * c.g, n = Math.max(1, Math.min(4, Math.round(L / 60))), dx = Math.cos(c.a), dy = Math.sin(c.a);
    for (let i = 0; i < n; i++) { const u = (i + .1) / n * L, l = L / n * R(.9, 1.35); chip(c.x + dx * u, c.y + dy * u, c.a + R(-.25, .25), l, c.w * (1 - i / n * .45), Math.random(), vx * R(.2, .5) + R(-90, 90) + dx * 60, vy * R(.15, .4) + R(-210, 20)); }
    for (let i = 0; i < 2 + L / 45; i++) { const u = R(.1, 1) * L; chip(c.x + dx * u, c.y + dy * u, R(0, 6.3), R(7, 24), R(2, 5), Math.random(), vx * R(.2, .7) + R(-240, 240), vy * R(.2, .6) + R(-360, 60)); }
    c.g = 0; c.v = 0; c.up = 0; c.wait = 0; F.broken++;
    if (loud) A.sound?.crack(A.clamp(L / 260, .15, 1), (c.x / vw - .5) * 1.4);
  };
  const crack = (x, y, a, len, w = vw < 700 ? 2.2 : 3, depth = 0) => {
    const pts = [[x, y]]; let left = len;
    while (left > 0) { const s = R(14, 80); a += R(-.75, .75); x += Math.cos(a) * s; y += Math.sin(a) * s; pts.push([x, y]); left -= s; if (depth < 2 && Math.random() < .42) crack(x, y, a + (Math.random() < .5 ? -1 : 1) * R(.5, 1.1), left * R(.35, .7), w * .66, depth + 1); }
    if (cracks.length < 60) cracks.push({ pts, w, t: -depth * .05 });
  };

  /* Which crystals should be standing right now. Called on every beat, so they arrive in time with the song. */
  const muster = (hard = 0) => {
    let i = 0;
    for (const c of list) {
      const want = c.at <= F.amount && A.now > c.rest;
      if (want && !c.up) { c.up = 1; c.wait = hard ? R(0, .16) : R(0, .3); }
      else if (c.up && c.at > F.amount + .06) { if (A.playing && F.zone === 1 && i++ < 26) smash(c, 0, 0, 0); else c.up = 0; }
    }
  };
  A.onHit((kind, v) => {
    if (lost) return;
    if (kind === 'start') { flash = 1; jolt = 9; wave = .001; still = 0; A.sound?.freeze(); }
    else if (kind === 'drop') {
      F.surge = 2.6; flash = 1; jolt = 16; beat = 1.4;
      if (!A.reduced) for (const [x, y] of [[0, vh], [vw, vh], [0, vh * .2], [vw, vh * .25]]) for (let i = 0; i < 2; i++) crack(x, y, Math.atan2(vh * .5 - y, vw * .5 - x) + R(-.5, .5), Math.hypot(vw, vh) * R(.24, .42));
      list.forEach(c => { c.lit = .8; });
    } else { beat = Math.max(beat, kind === 'kick' ? 1 : .55); if (kind === 'kick') jolt = Math.max(jolt, 3.5 * v); }
    if (kind === 'stop') { let n = 0; for (const c of list) if (c.up || c.g > .05) { c.fall = R(0, .55); n++; } if (n) jolt = 6; return; }
    settle(1); muster(kind === 'drop' || kind === 'start');
  });

  F.zone = 1; F.surge = 0;
  const settle = (dt, snap) => {
    // Full force where there is something to look at, half where there is something to read.
    const full = A.$$('#home,#photos').some(e => { const r = e.getBoundingClientRect(); return r.top < innerHeight * .5 && r.bottom > innerHeight * .5; });
    F.zone = full ? 1 : vw < 700 ? .52 : .66;
    const goal = A.playing ? (F.surge > 0 ? 1 : .3 + .66 * A.level) * F.zone * (A.reduced ? .6 : 1) : 0;
    F.amount = goal;
  };

  A.onTick(dt => {
    if (lost) return;
    const P = A.pointer; let live = 0;
    F.surge = Math.max(0, F.surge - dt); beat *= Math.exp(-dt * 7); flash = flash > .01 ? flash * Math.exp(-dt * 7) : 0; jolt = jolt > .2 ? jolt * Math.exp(-dt * 11) : 0;
    if (A.playing) { still += dt; if (A.sinceHit > .9 && still > .5) { still = 0; settle(); muster(); } } else F.amount = 0;
    const seen = P.seen && A.now - P.t < .12, tx = P.x - P.px, ty = P.y - P.py, reach = A.touch ? 22 : 7, vx = tx / Math.max(dt, .008), vy = ty / Math.max(dt, .008);
    let n = 0; const put = (x, y, a, L, w, seed, g, lit, root, rm) => { if (n < MAX) inst.set([x, y, a, L, w, seed, g, lit, root, rm, 0, 0], n++ * 12); };
    for (const c of list) {
      if (c.fall != null) { c.fall -= dt; if (c.fall < 0) { c.fall = null; if (c.g > .15) smash(c, 0, 0, Math.random() < .3); c.up = 0; c.g = 0; } }
      if (c.up && c.wait > 0) { c.wait -= dt; if (c.wait <= 0) c.lit = Math.max(c.lit, .55); }
      const goal = c.up && c.wait <= 0 ? 1 : 0;
      if (goal) { if (A.reduced) c.g = A.damp(c.g, 1, 4, dt); else for (let i = 0; i < 3; i++) { const h = dt / 3; c.v += ((1 - c.g) * 980 - c.v * 36) * h; c.g += c.v * h; } }   // out like a spring, slightly too far, then still
      else if (c.g > 0) { c.g = Math.max(0, c.g - dt * 5); c.v = 0; }
      c.lit *= Math.exp(-dt * 6);
      if (c.g < .02) continue; live++;
      const g = c.g * (1 + beat * .035), L = c.L * g;
      if (goal && seen && c.g > .4) {
        const dx = Math.cos(c.a), dy = Math.sin(c.a); let hit = false;
        for (let s = 0; s <= 1 && !hit; s += .25) { const px = P.px + tx * s - c.x, py = P.py + ty * s - c.y, u = A.clamp(px * dx + py * dy, 0, L); hit = Math.hypot(px - dx * u, py - dy * u) < c.w + reach; }
        if (hit) { smash(c, A.clamp(vx, -1600, 1600), A.clamp(vy, -1600, 1600)); c.rest = A.now + R(3.5, 7); continue; }
      }
      put(c.x, c.y, c.a, c.L, c.w, c.seed, g, c.lit, 1, 1);
    }
    for (const d of debris) { d.t += dt; d.vy += 2300 * dt; d.x += d.vx * dt; d.y += d.vy * dt; d.a += d.va * dt; if (d.y > vh + d.L + 20) d.dead = 1; else put(d.x, d.y, d.a, d.L, d.w, d.seed, 1, Math.max(0, .5 - d.t * 3), 0, 0); }
    if (debris.length) debris = debris.filter(d => !d.dead);
    for (const c of cracks) c.t += dt; cracks = cracks.filter(c => c.t < 1.25);
    F.live = live; F.debris = debris.length;
    if (!n && !cracks.length && !flash) { if (!clean) { clean = true; gl.viewport(0, 0, canvas.width, canvas.height); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); } return; }
    clean = false; A.fitCanvas(canvas, F.dpr);
    // The canvas is as tall as the screen with the address bar away; the crystals stand on what is visible.
    const dpr = canvas.width / Math.max(1, canvas.clientWidth), V = [canvas.width / dpr, canvas.height / dpr], jx = Math.sin(A.now * 83) * jolt, jy = Math.cos(A.now * 71) * jolt * .7, ph = A.reduced ? [0, 0] : [jx, jy];
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, canvas.width, canvas.height); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    F.rime = A.damp(F.rime || 0, live ? Math.min(1, F.amount + .15) : 0, 6, dt);
    if (F.rime > .01 || flash) { gl.useProgram(rime.p); const u = rime.u; G.bind(gl, 0, noise, u.uNoise); gl.uniform2f(u.uV, vw, vh); gl.uniform1f(u.uAmt, F.rime); gl.uniform1f(u.uNight, A.night ? 1 : 0); gl.uniform1f(u.uFlash, A.reduced ? 0 : flash * .55); const hh = Math.round(vh * dpr), y0 = canvas.height - hh, w = canvas.width; gl.viewport(0, y0, w, hh); gl.bindVertexArray(empty);
      if (flash && !A.reduced) gl.drawArrays(gl.TRIANGLES, 0, 3);
      else { const b = Math.ceil((5 + Math.min(vw, vh) * .03 * F.rime) * F.rime * 5.9 * dpr); gl.enable(gl.SCISSOR_TEST); for (const [x, y, sw, sh] of [[0, y0, w, b], [0, y0 + b, b, hh - b], [w - b, y0 + b, b, hh - b]]) { gl.scissor(x, y, sw, sh); gl.drawArrays(gl.TRIANGLES, 0, 3); } gl.disable(gl.SCISSOR_TEST); }
      gl.viewport(0, 0, w, canvas.height); }
    if (cracks.length) {
      let k = 0; const runs = [];
      for (const c of cracks) {
        const show = Math.min(1, Math.max(0, c.t) / .13) * (c.pts.length - 1), al = 1 - A.ss(.35, 1.25, c.t), from = k; if (show <= 0) continue;
        for (let i = 0; i < c.pts.length && k < 4094; i++) { if (i > show + 1) break; let [x, y] = c.pts[i]; const q = c.pts[Math.max(0, i - 1)], r = c.pts[Math.min(c.pts.length - 1, i + 1)], l = Math.hypot(r[0] - q[0], r[1] - q[1]) || 1, w = Math.max(c.w * (1 - i / c.pts.length * .8), 1.5 / dpr); if (i > show) { const f = 1 - (i - show); x = q[0] + (x - q[0]) * f; y = q[1] + (y - q[1]) * f; } const ox = -(r[1] - q[1]) / l * w, oy = (r[0] - q[0]) / l * w; cd.set([x + ox, y + oy, 1, al, x - ox, y - oy, -1, al], k * 4); k += 2; }
        runs.push([from, k - from]);
      }
      gl.useProgram(crk.p); gl.uniform2f(crk.u.uV, ...V); gl.uniform2f(crk.u.uJolt, ...ph); gl.bindVertexArray(cvao); gl.bindBuffer(gl.ARRAY_BUFFER, cb); gl.bufferSubData(gl.ARRAY_BUFFER, 0, cd, 0, k * 4); for (const [a, b] of runs) if (b > 2) gl.drawArrays(gl.TRIANGLE_STRIP, a, b);
    }
    if (n) {
      gl.useProgram(prog.p); const u = prog.u; G.bind(gl, 0, noise, u.uNoise); gl.uniform2f(u.uV, ...V); gl.uniform2f(u.uJolt, ...ph); gl.uniform2f(u.uPtr, P.x, P.y); gl.uniform1f(u.uNight, A.night ? 1 : 0); gl.uniform1f(u.uBeat, beat); gl.uniform1f(u.uDpr, dpr);
      gl.bindVertexArray(vao); gl.bindBuffer(gl.ARRAY_BUFFER, ib); gl.bufferSubData(gl.ARRAY_BUFFER, 0, inst, 0, n * 12); gl.drawArraysInstanced(gl.TRIANGLES, 0, TRI.length * 3, n);
    }
    gl.bindVertexArray(null);
  });
  F.on = true;
};
})();
