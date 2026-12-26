/* The tiger from the "colder" cover, taken apart and rigged.
   media/tiger-ink.webp is a distance field of the ink (irises and whiskers removed), so it stays sharp at any size.
   Eyes, jaw, head and whiskers are all driven live. He does not mouth the words: he holds the roar he was drawn with,
   opens wider on long notes, nods to the beat, and his eyes burn while the song plays. */
(() => {
const A = window.A, G = A.gl;
const W = 2400, H = 2372;                       // drawing space all coordinates below live in
const MID = [1145, 1200];
const EYES = [[866, 863, 47], [1468, 861, 54]]; // x, y, iris radius
// whiskers, root (muzzle) to tip
const WHISK = [
  [[890, 1125], [700, 1060], [560, 1022], [390, 990], [200, 935]],
  [[905, 1178], [650, 1180], [400, 1178], [145, 1175]],
  [[945, 1218], [800, 1245], [650, 1275], [520, 1297], [300, 1340]],
  [[1400, 1140], [1600, 1090], [1760, 1052], [1960, 1012], [2130, 987]],
  [[1445, 1182], [1650, 1168], [1800, 1146], [1950, 1132], [2100, 1132], [2215, 1146]],
  [[1385, 1228], [1600, 1238], [1790, 1255], [1900, 1270], [2000, 1305], [2120, 1355]],
];
const N = 16;

const DEFORM = `
uniform vec2 uRes,uOrg,uLook,uShake;uniform float uS,uJaw,uBrow,uSnarl,uNod,uPunch;uniform vec2 uBlink;
vec2 deform(vec2 p){
  vec2 o=p;
  vec2 d=(p-vec2(850.,868.))/vec2(215.,125.);float w=1.-smoothstep(.5,1.,length(d));
  o.y=mix(o.y,884.+(p.y-868.)*.08,w*uBlink.x);
  d=(p-vec2(1478.,868.))/vec2(215.,125.);w=1.-smoothstep(.5,1.,length(d));
  o.y=mix(o.y,884.+(p.y-868.)*.08,w*uBlink.y);
  float jx=1.-smoothstep(290.,560.,abs(p.x-1138.));
  float jy=smoothstep(1360.,1840.,p.y)*(1.-.62*smoothstep(1950.,2240.,p.y));
  o.y+=(uJaw-1.)*215.*jx*jy;
  o.x-=(p.x-1138.)*(uJaw-1.)*.07*jx*jy;
  // snarl: lip and nose pull up, the corners of the mouth pull out
  vec2 m=(p-vec2(1140.,1190.))/vec2(330.,190.);
  o.y-=uSnarl*44.*exp(-dot(m,m));
  m=vec2((abs(p.x-1138.)-250.)/130.,(p.y-1330.)/150.);
  o+=vec2(sign(p.x-1138.)*22.,-12.)*uSnarl*exp(-dot(m,m));
  // brow: down in the middle, up at the ends
  m=(p-vec2(1160.,745.))/vec2(290.,125.);
  o.y+=uBrow*46.*exp(-dot(m,m));
  m=vec2((abs(p.x-1160.)-430.)/170.,(p.y-690.)/110.);
  o.y-=uBrow*13.*exp(-dot(m,m));
  vec2 q=(p-vec2(1145.,1140.))/vec2(1010.,980.);
  float z=sqrt(max(0.,1.-dot(q,q)));
  m=(p-vec2(1140.,1170.))/vec2(330.,280.);
  z+=.5*exp(-dot(m,m));
  o+=uLook*z*vec2(92.,64.);
  o.x-=uLook.x*q.x*q.x*sign(q.x)*46.;
  float neck=1.-smoothstep(1720.,2230.,p.y);
  o=mix(o,vec2(1145.,1500.)+(o-vec2(1145.,1500.))*(1.+uPunch),neck);
  o.y+=uNod*neck*(.6+z*.5);
  return o+uShake*(.4+z);
}
vec4 clip(vec2 o){vec2 s=(o-vec2(${MID[0]}.,${MID[1]}.))*uS+uOrg;return vec4(s.x/uRes.x*2.-1.,1.-s.y/uRes.y*2.,0.,1.);}
`;

const LIGHT = `
uniform float uDark,uFlash;uniform vec2 uPtr;uniform vec2 uRes2;
float light(vec2 f){ if(uDark<.5)return 1.;
  float d=length(f-uPtr)/uRes2.y;float c=length(f-uRes2*vec2(.5,.55))/uRes2.y;
  return .02+.5/(1.+pow(d*5.2,2.4))+uFlash*2.6/(1.+c*c*2.2);}
`;
const INK = 'vec3(.106,.1,.126)';

const VS_HEAD = `layout(location=0)in vec2 a;out vec2 p0;${DEFORM}void main(){p0=a;gl_Position=clip(deform(a));}`;
const FS_HEAD = `in vec2 p0;out vec4 o;uniform sampler2D uInk,uWear,uNoise;uniform vec4 uIris,uTint;uniform float uPupil,uBoil,uGlow,uGlare,uEmber,uFlare;${LIGHT}
void main(){
  vec2 n=texture(uNoise,p0*.0011+uBoil*vec2(.37,.61)).rg-.5;
  vec2 p=p0+n*7.;
  vec2 uv=p/vec2(${W}.,${H}.);
  if(uv.x<0.||uv.y<0.||uv.x>1.||uv.y>1.)discard;
  float d=(texture(uInk,uv).r*255.-128.)/127.*40.;
  float r=texture(uNoise,p0*.009).b-.5;
  float aa=max(fwidth(p0.y),fwidth(p0.x))*.75+.4;
  float ink=smoothstep(-aa,aa,d+r*5.);
  if(uTint.a>0.){o=vec4(uTint.rgb,1.)*ink*uTint.a;return;}
  float L=light(vec2(gl_FragCoord.x,uRes2.y-gl_FragCoord.y));
  float wear=texture(uWear,uv).r;
  vec3 col=${INK}+.17*smoothstep(.25,.75,wear)+.03*r;
  float disc=0.,core=0.,halo=0.;
  for(int i=0;i<2;i++){
    vec2 c=i==0?vec2(866.,863.)+uIris.xy:vec2(1468.,861.)+uIris.zw;float R=i==0?47.:54.;
    float e=length(p0-c+n*4.);
    float white=smoothstep(R+aa,R-aa,e);
    float pup=smoothstep(R*uPupil+aa,R*uPupil-aa,e);
    float dot_=smoothstep(R*.19+aa,R*.19-aa,length(p0-c+vec2(R*.1,R*.12)));
    float w=clamp(white-pup+dot_*step(e,R)*(1.-clamp(uEmber,0.,1.)),0.,1.);
    // the upper lid comes down towards the nose
    vec2 c0=i==0?vec2(866.,863.):vec2(1468.,861.);float in_=i==0?1.:-1.;
    float lid=c0.y-R*mix(1.5,.46,uGlare)+(p0.x-c0.x)*in_*.46*uGlare;w*=smoothstep(-aa,aa,p0.y-lid+n.x*5.);
    core=max(core,w*smoothstep(R,R*.5,e));
    vec2 q=p0-c;halo=max(halo,exp(-e*e/(R*R*4.4))*.5*uEmber+uFlare*exp(-abs(q.y)/(5.+uFlare*5.))*exp(-abs(q.x)/(R*(1.5+uFlare*2.6)))*.95);
    ink=mix(ink,1.-w,white);disc=max(disc,w);
  }
  vec3 paper=vec3(.86,.865,.848);
  vec3 lit=1.-exp(-col*L*1.05);
  if(uDark<.5){
    vec4 b=vec4(col*ink,ink);float em=clamp(uEmber,0.,1.);
    b=mix(b,vec4(mix(vec3(1.,.24,.1),vec3(1.,.80,.52),core*.75+uFlare*.25),1.),disc*em);
    float ha=clamp(halo,0.,1.)*(1.-disc*em);vec3 hc=mix(vec3(1.,.22,.08),vec3(1.,.78,.5),smoothstep(.45,1.,halo));
    o=vec4(b.rgb*(1.-ha)+hc*ha,b.a*(1.-ha)+ha);return;}
  vec3 glow=mix(vec3(1.,.62,.12),vec3(1.,.93,.7),.25)*uGlow;
  float a=max(ink,disc);
  o=vec4(mix(lit,min(paper*L,1.)+glow,disc)*a,a);
}`;
const FS_BG = `in vec2 v;out vec4 o;uniform sampler2D uNoise;${LIGHT}
void main(){vec2 f=vec2(gl_FragCoord.x,uRes2.y-gl_FragCoord.y);float L=light(f);
  float g=texture(uNoise,f*.0061).b*.6+texture(uNoise,f*.0023).g*.4-.5;
  vec3 c=vec3(.86,.865,.848)*(1.+g*.16)*L;c=1.-exp(-c*1.5);c*=mix(vec3(1.,.93,.82),vec3(1.),clamp(uFlash,0.,1.));o=vec4(c,1.);}`;

const VS_WH = `layout(location=0)in vec4 a;out vec3 w;out vec2 q;${DEFORM}void main(){w=vec3(a.z,a.w,0.);q=a.xy;gl_Position=clip(deform(a.xy));}`;
const FS_WH = `in vec3 w;in vec2 q;out vec4 o;uniform sampler2D uNoise;${LIGHT}
void main(){float e=1.-abs(w.x)+(texture(uNoise,q*.006).b-.5)*.7;float a=smoothstep(0.,fwidth(w.x)*1.4+.02,e);
  float L=light(vec2(gl_FragCoord.x,uRes2.y-gl_FragCoord.y));vec3 c=${INK};if(uDark>.5)c=1.-exp(-c*L);o=vec4(c*a,a);}`;

const VS_PUFF = `layout(location=0)in vec4 a;layout(location=1)in vec2 b;out vec2 u;out vec2 lf;uniform vec2 uRes,uOrg;uniform float uS;
void main(){vec2 c=vec2(float(gl_VertexID&1),float(gl_VertexID>>1))*2.-1.;u=c;lf=b;
  float r=b.y*6.28;c=mat2(cos(r),-sin(r),sin(r),cos(r))*c;
  vec2 s=(a.xy+c*a.z-vec2(${MID[0]}.,${MID[1]}.))*uS+uOrg;gl_Position=vec4(s.x/uRes.x*2.-1.,1.-s.y/uRes.y*2.,0.,1.);}`;
const FS_PUFF = `in vec2 u;in vec2 lf;out vec4 o;uniform sampler2D uNoise;${LIGHT}
void main(){float d=length(u);if(d>1.)discard;
  vec2 q=u*.17+lf.y*vec2(3.7,1.9);
  vec2 w=texture(uNoise,q*.7+lf.x*.08).rg-.5;
  float n=texture(uNoise,q+w*.34).g*.6+texture(uNoise,q*2.7+w*.6).r*.4;
  float a=smoothstep(.34+lf.x*.3,.86,n+.42*(1.-d)-.12)*(1.-smoothstep(.35,1.,d));
  a*=smoothstep(0.,.22,lf.x)*pow(1.-lf.x,1.4)*.38;
  float L=uDark>.5?min(1.,light(vec2(gl_FragCoord.x,uRes2.y-gl_FragCoord.y))*1.2):1.;
  o=vec4(vec3(.97,.985,1.)*L*a,a);}`;

/* ---- whisker strings ---- */
const resample = pts => {
  const L = [0]; for (let i = 1; i < pts.length; i++) L.push(L[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
  const T = L[L.length - 1], out = [];
  for (let k = 0; k < N; k++) { const d = k / (N - 1) * T; let i = 1; while (i < L.length - 1 && L[i] < d) i++; const f = (d - L[i - 1]) / (L[i] - L[i - 1]); out.push([A.lerp(pts[i - 1][0], pts[i][0], f), A.lerp(pts[i - 1][1], pts[i][1], f)]); }
  return out;
};
const strings = WHISK.map((w, i) => {
  const p = resample(w), a = p[0], b = p[N - 1], l = Math.hypot(b[0] - a[0], b[1] - a[1]);
  return { i, p, nx: -(b[1] - a[1]) / l, ny: (b[0] - a[0]) / l, tx: (b[0] - a[0]) / l, ty: (b[1] - a[1]) / l, l, a, x: 0, v: 0, y: 0, u: 0, grab: 0, side: 0, hz: 8.5 + (i % 3) * 1.3 };
});
const phi = s => Math.pow(s, 1.7), phi2 = s => s * Math.sin(s * Math.PI * 1.45);

const T = A.tiger = { ok: false, host: null, jaw: .9, look: [0, 0], iris: [0, 0], flash: 0, roar: 0, s: 1, org: [0, 0], strings };

T.toLocal = (cx, cy) => { const r = T.host.getBoundingClientRect(); return [(cx - r.left - T.org[0]) / T.s + MID[0], (cy - r.top - T.org[1]) / T.s + MID[1]]; };
T.toScreen = (x, y) => { const r = T.host.getBoundingClientRect(); return [(x - MID[0]) * T.s + T.org[0] + r.left, (y - MID[1]) * T.s + T.org[1] + r.top]; };
T.over = (cx, cy) => { if (!T.host) return false; const [x, y] = T.toLocal(cx, cy); return ((x - 1140) / 760) ** 2 + ((y - 1180) / 790) ** 2 < 1; };
T.pluck = (i, amp) => { const s = strings[i]; s.x = amp; s.v = 0; s.u += amp * 30; A.sound?.pluck(i, Math.min(1, Math.abs(amp) / 90)); };

const stepStrings = dt => {
  const P = A.pointer, fresh = A.now - P.t < .25;
  const cur = T.host ? T.toLocal(P.x, P.y) : [0, 0], old = T.host ? T.toLocal(P.px, P.py) : cur;
  for (const s of strings) {
    const rel = q => { const dx = q[0] - s.a[0] - T.look[0] * 80, dy = q[1] - s.a[1] - T.look[1] * 56; return [(dx * s.tx + dy * s.ty) / s.l, dx * s.nx + dy * s.ny]; };
    const c = rel(cur), o = rel(old);
    const near = c[0] > .15 && c[0] < 1.02;
    if (s.grab) {
      const reach = 95 * (.35 + c[0]);
      if (!near || Math.abs(c[1]) > reach || !fresh) { s.grab = 0; T.pluck(s.i, A.clamp(s.x, -130, 130)); }
      else { s.x = c[1] / Math.max(.16, phi(c[0])); s.v = 0; }
    } else if (fresh && near && o[1] * c[1] < 0 && (P.x !== P.px || P.y !== P.py)) {
      if (Math.abs(c[1]) > 95 * (.35 + c[0])) T.pluck(s.i, 85 * Math.sign(c[1])); else s.grab = 1;
    }
    if (!s.grab) {
      const w = s.hz * 6.283; let n = 2;
      const drive = (A.playing ? A.voice * 2600 * Math.sin(A.now * 41 + s.i * 2) : 0) + Math.sin(A.now * 1.3 + s.i) * 700;
      while (n--) { const h = dt / 2; s.v += (-w * w * s.x - 5.2 * s.v + drive) * h; s.x += s.v * h; }
    }
    { const w = s.hz * 2.7 * 6.283; let n = 6; const h = dt / 6; while (n--) { s.u += (-w * w * s.y - 9 * s.u) * h; s.y += s.u * h; } s.y = A.clamp(s.y, -40, 40); }
  }
};

/* ---- breath: two hard jets out of the nostrils, like a bull ---- */
const PUFFS = 64, puffs = Array.from({ length: PUFFS }, () => ({ life: 1, dur: 1 })); let pi = 0, snorting = 0, snortV = 1, emit = 0, exhale = 2;
const spawn = (side, k) => {
  const p = puffs[pi = (pi + 1) % PUFFS], a = .42 + (Math.random() - .5) * .3, v = (1500 + Math.random() * 1700) * k;
  p.x = 1172 + side * 92 + T.look[0] * 110; p.y = 1208 + T.look[1] * 70 + nod[0];
  p.vx = side * Math.cos(a) * v; p.vy = Math.sin(a) * v; p.r = 26 + Math.random() * 30; p.gr = (260 + Math.random() * 240) * k; p.life = 0; p.dur = .8 + Math.random() * .8; p.seed = Math.random();
};
T.snort = v => { snorting = .2; snortV = v; };
const stepBreath = dt => {
  if (!A.playing && (exhale -= dt) < 0) { exhale = 4.5 + Math.random() * 3; if (A.cold > .12) { snorting = .42; snortV = .34; } }
  if (snorting > 0) { snorting -= dt; emit += dt * 62; while (emit > 1) { emit--; spawn(-1, snortV); spawn(1, snortV); } }
  for (const p of puffs) if (p.life < 1) { p.life += dt / p.dur; const k = Math.exp(-3.7 * dt); p.vx *= k; p.vy = p.vy * k - 60 * dt; p.x += p.vx * dt; p.y += p.vy * dt; p.r += p.gr * dt * (1 - p.life * .7); }
};

/* ---- pose ---- */
let blink = 0, blinkT = 3, boil = 0, brow = 0, glare = 0, snarl = 0, ember = 0, flare = 0, shake = 0, phrase = 0, hold = 0, ghost = 0, beats = 0;
const nod = [0, 0], punch = [0, 0];                // both are heavy springs: place, speed
const spring = (s, w, z, dt) => { for (let i = 0; i < 3; i++) { const h = dt / 3; s[1] += (-w * w * s[0] - 2 * z * w * s[1]) * h; s[0] += s[1] * h; } };
A.onHit((kind, v) => {
  const calm = A.reduced ? .25 : 1;
  if (kind === 'start' || kind === 'drop') { hold = kind === 'drop' ? 1.5 : .75; shake = calm * (kind === 'drop' ? 1.5 : 1); flare = 1; ghost = calm; punch[1] += 1.5 * calm; nod[1] -= 260 * calm; T.snort(1); strings.forEach(s => { s.v += (s.i % 2 ? -1 : 1) * 1500; }); beats = 0; }
  else if (kind === 'kick') { nod[1] += 880 * calm; punch[1] += .62 * calm; flare = Math.max(flare, .55); ghost = Math.max(ghost, .55 * calm); shake = Math.max(shake, .35 * calm); if (beats++ % 4 === 3) T.snort(.8); }
  else if (kind === 'beat') { nod[1] += (300 + 420 * A.level) * calm; flare = Math.max(flare, .12 + .2 * A.level); strings.forEach(s => { s.v += 380; }); }
});
const pose = (dt, t) => {
  const P = A.pointer, r = T.host.getBoundingClientRect(), idle = !P.seen || t - P.t > (A.touch ? 1.2 : 6), on = A.playing;
  let tx, ty;
  if (T.watch) { const c = T.toScreen(1160, 900); tx = (T.watch[0] - c[0]) / 420; ty = (T.watch[1] - c[1]) / 360; }
  else if (idle) { tx = Math.sin(t * .4) * .14; ty = .06; }                                    // nobody there: he looks straight at you
  else { const c = [r.left + T.org[0], r.top + T.org[1] - 330 * T.s]; tx = (P.x - c[0]) / (innerWidth * .42); ty = (P.y - c[1]) / (innerHeight * .5); }
  const l = Math.hypot(tx, ty); if (l > 1) { tx /= l; ty /= l; }
  const still = on && !T.watch ? .55 : 1;                                                       // busy: follows you with his eyes, hardly with his head
  T.iris[0] = A.damp(T.iris[0], tx * (on ? .8 : 1), 16, dt); T.iris[1] = A.damp(T.iris[1], ty * (on ? .7 : 1), 16, dt);
  T.look[0] = A.damp(T.look[0], tx * .85 * still, 4.2, dt); T.look[1] = A.damp(T.look[1], ty * .75 * still, 5, dt);
  T.roar = Math.max(0, T.roar - dt * 1.25); hold = Math.max(0, hold - dt);
  // Whole phrases, not syllables: opens quickly, closes slowly, never below the way he was drawn.
  phrase = A.damp(phrase, on ? A.voice : 0, A.voice > phrase ? 7 : 1.5, dt);
  const roar = Math.max(hold > 0 ? 1 : 0, Math.min(1, T.roar * 1.8));
  const goal = Math.max(on ? .95 + .2 * phrase : .9 + .018 * Math.sin(t * 1.35), roar * 1.36);
  T.jaw = A.damp(T.jaw, goal, goal > T.jaw ? 20 : 4.5, dt);
  snarl = A.damp(snarl, Math.max(roar * 1.15, on ? .3 + .5 * phrase : 0), 9, dt);
  brow = A.damp(brow, Math.max(roar * 1.1, on ? .8 : .12), 8, dt);
  glare = A.damp(glare, on || roar ? 1 : .3, 10, dt);
  ember = A.damp(ember, on ? .78 + .22 * A.level : roar * .8, on ? 9 : 3, dt);
  flare *= Math.exp(-dt * 5.5); ghost *= Math.exp(-dt * 9); shake = shake > .01 ? shake * Math.exp(-dt * 7) : 0;
  spring(nod, 9.5, .62, dt); spring(punch, 13, .6, dt);
  if ((blinkT -= dt) < 0) { blinkT = 3.5 + Math.random() * 5; if (!on) blink = 1; }
  blink = Math.max(0, blink - dt * 6.5);
  T.flash = T.flash > .002 ? T.flash * Math.exp(-dt * 3.4) : 0;
  boil = A.reduced ? 0 : Math.floor(t * 7) % 9;
};

/* Where the words on the first screen are. Read now and then, not on every frame. */
let seenAt = -9, seen = null;
const measure = (w, h) => {
  if (seen && seen.w === w && seen.h === h && A.now - seenAt < .5) return seen;
  const left = A.$('#home .side'), box = A.$('#home').getBoundingClientRect(), r = document.createRange(); let gap = w;
  A.$$('#home .side').forEach(e => { r.selectNodeContents(e); for (const q of r.getClientRects()) if (q.width) gap = Math.min(gap, e === left ? box.left + w / 2 - q.right : q.left - box.left - w / 2); });
  seenAt = A.now; return seen = { w, h, gap, nameH: A.$('#name').offsetHeight || 120, side: left.offsetTop || h * .64 };
};
T.fit = () => {
  const c = T.canvas, d = c.width / Math.max(1, c.clientWidth), w = c.clientWidth, h = c.clientHeight, small = w < 760;
  if (T.dark) { T.s = Math.min(h * .92 / 1800, w * (small ? 1.15 : .8) / 2080); T.org = [w / 2, h * .52]; }
  else {
    const { nameH, side, gap } = measure(w, h), tall = small || h > w * 1.1, top = small ? 88 : 84; let bottom = tall ? side + 12 : h - nameH * .5;
    T.s = Math.min((bottom - top) / 1800, w * (small ? 1.42 : tall ? 1.16 : .82) / 2080);
    const beside = gap / 720, above = (side - top) / 1400;     // the mane must not run into the words left and right of it
    if (!tall && T.s > beside && T.s > above) { T.s = Math.max(beside, above, .12); bottom = top + 1800 * T.s; }
    T.org = [w / 2, (top + bottom) / 2 - (1298 - MID[1]) * T.s];
  }
  T.d = d;
};

T.init = async () => {
  const canvas = T.canvas = document.createElement('canvas'); canvas.className = 'tiger'; canvas.setAttribute('aria-hidden', 'true');
  const hosts = A.$$('[data-tiger]');
  const gl = G.ctx(canvas);
  const fallback = () => hosts.forEach(h => { if (!h.querySelector('img')) h.insertAdjacentHTML('afterbegin', `<img class="tiger flat" alt="" src="${A.esc(A.asset('media/colder.webp'))}">`); });
  if (!gl) return fallback();
  let ink, wear;
  try {
    [ink, wear] = await Promise.all([A.img(A.asset('media/tiger-ink.webp')), A.img(A.asset('media/tiger-wear.webp'))]);
    gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
    ink = G.tex(gl, ink); wear = G.tex(gl, wear);
  } catch (_) { return fallback(); }
  const noise = A.noiseTex(gl);
  const head = G.prog(gl, VS_HEAD, FS_HEAD), bg = G.prog(gl, G.QUAD, FS_BG), wh = G.prog(gl, VS_WH, FS_WH), pf = G.prog(gl, VS_PUFF, FS_PUFF);

  const n = 130, grid = new Float32Array(n * n * 2), idx = new Uint16Array((n - 1) * (n - 1) * 6);
  for (let y = 0, k = 0; y < n; y++) for (let x = 0; x < n; x++) { grid[k++] = 240 + x / (n - 1) * 1800; grid[k++] = 370 + y / (n - 1) * 1860; }
  for (let y = 0, k = 0; y < n - 1; y++) for (let x = 0; x < n - 1; x++) { const i = y * n + x; idx.set([i, i + 1, i + n, i + 1, i + n + 1, i + n], k); k += 6; }
  const vao = () => { const v = gl.createVertexArray(); gl.bindVertexArray(v); return v; };
  const buf = (t, d, u) => { const b = gl.createBuffer(); gl.bindBuffer(t, b); gl.bufferData(t, d, u); return b; };
  const empty = vao();
  const vHead = vao(); buf(gl.ARRAY_BUFFER, grid, gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0); buf(gl.ELEMENT_ARRAY_BUFFER, idx, gl.STATIC_DRAW);
  const wd = new Float32Array(6 * N * 2 * 4);
  const vWh = vao(), bWh = buf(gl.ARRAY_BUFFER, wd.byteLength, gl.DYNAMIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 4, gl.FLOAT, false, 0, 0);
  const pd = new Float32Array(PUFFS * 6);
  const vPf = vao(), bPf = buf(gl.ARRAY_BUFFER, pd.byteLength, gl.DYNAMIC_DRAW);
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 4, gl.FLOAT, false, 24, 0); gl.vertexAttribDivisor(0, 1);
  gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 2, gl.FLOAT, false, 24, 16); gl.vertexAttribDivisor(1, 1);

  const rig = q => {
    const u = q.u, d = T.d; gl.useProgram(q.p);
    gl.uniform2f(u.uRes, canvas.width, canvas.height); gl.uniform2f(u.uOrg, T.org[0] * d, T.org[1] * d); gl.uniform1f(u.uS, T.s * d);
    if (u.uLook) {
      gl.uniform2f(u.uLook, T.look[0], T.look[1]); gl.uniform1f(u.uJaw, T.jaw); gl.uniform1f(u.uBrow, brow); gl.uniform1f(u.uSnarl, snarl); gl.uniform1f(u.uNod, nod[0]); gl.uniform1f(u.uPunch, punch[0] + (q.grow || 0));
      const b = Math.sin(blink * Math.PI); gl.uniform2f(u.uBlink, b, b);
      const k = A.reduced ? 0 : T.roar * 9 + shake * 20; gl.uniform2f(u.uShake, Math.sin(A.now * 71) * k, Math.cos(A.now * 63) * k * .7);
    }
  };
  const lit = q => {
    const u = q.u, r = T.host.getBoundingClientRect(), d = T.d;
    gl.uniform1f(u.uDark, T.dark ? 1 : 0); gl.uniform1f(u.uFlash, T.flash); gl.uniform2f(u.uRes2, canvas.width, canvas.height);
    gl.uniform2f(u.uPtr, (A.pointer.x - r.left) * d, (A.pointer.y - r.top) * d);
    if (u.uNoise) G.bind(gl, 2, noise, u.uNoise);
  };
  let lost = false;
  canvas.addEventListener('webglcontextlost', e => { e.preventDefault(); lost = true; canvas.remove(); fallback(); });

  A.onTick((dt, t) => {
    if (lost) return;
    const host = hosts.find(A.visible); if (!host) { T.host = null; return; }
    if (T.host !== host) { host.prepend(canvas); T.host = host; T.dark = host.dataset.tiger === 'dark'; }
    A.fitCanvas(canvas, 2); T.fit();
    if (!canvas.width || !canvas.height) return;
    pose(dt, t); stepStrings(dt); stepBreath(dt);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, canvas.width, canvas.height); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    if (T.dark) { gl.useProgram(bg.p); lit(bg); gl.bindVertexArray(empty); gl.drawArrays(gl.TRIANGLES, 0, 3); }
    rig(head); lit(head); G.bind(gl, 0, ink, head.u.uInk); G.bind(gl, 1, wear, head.u.uWear);
    const ix = T.iris[0] * 25, iy = T.iris[1] * 13; gl.uniform4f(head.u.uIris, ix, iy, ix, iy);
    gl.uniform1f(head.u.uPupil, T.dark ? A.lerp(A.lerp(.74, .42, A.clamp(ember)), .4, A.clamp(T.flash * 1.5)) : A.lerp(.55, .36, A.clamp(ember))); gl.uniform1f(head.u.uGlare, T.dark ? glare * .8 : glare); gl.uniform1f(head.u.uEmber, ember * (1 + flare * .5)); gl.uniform1f(head.u.uFlare, flare); gl.uniform1f(head.u.uBoil, boil); gl.uniform1f(head.u.uGlow, T.dark ? .95 * (1 - A.clamp(T.flash * 2)) : 0);
    gl.bindVertexArray(vHead);
    // hard hits leave an echo of him behind
    if (ghost > .04) { for (const [g, a] of [[.11, .3], [.055, .5]]) { head.grow = g * ghost; rig(head); const w = T.dark ? .5 : 1; gl.uniform4f(head.u.uTint, .97 * w, .99 * w, w, a * ghost); gl.drawElements(gl.TRIANGLES, idx.length, gl.UNSIGNED_SHORT, 0); } head.grow = 0; rig(head); }
    gl.uniform4f(head.u.uTint, 0, 0, 0, 0); gl.drawElements(gl.TRIANGLES, idx.length, gl.UNSIGNED_SHORT, 0);
    // whiskers
    let k = 0;
    for (const s of strings) for (let i = 0; i < N; i++) {
      const q = i / (N - 1), a = s.x * phi(q) + s.y * phi2(q), x = s.p[i][0] + s.nx * a, y = s.p[i][1] + s.ny * a, w = A.lerp(10.5, 6.2, q) * (q > .93 ? 1 - (q - .93) * 9 : 1) * (q < .05 ? .8 : 1);
      wd.set([x + s.nx * w, y + s.ny * w, 1, q, x - s.nx * w, y - s.ny * w, -1, q], k); k += 8;
    }
    rig(wh); lit(wh); gl.bindVertexArray(vWh); gl.bindBuffer(gl.ARRAY_BUFFER, bWh); gl.bufferSubData(gl.ARRAY_BUFFER, 0, wd);
    for (let i = 0; i < 6; i++) gl.drawArrays(gl.TRIANGLE_STRIP, i * N * 2, N * 2);
    // breath
    let c = 0; for (const p of puffs) if (p.life < 1) { pd.set([p.x, p.y, p.r, 0, p.life, p.seed], c * 6); c++; }
    if (c) { rig(pf); lit(pf); gl.bindVertexArray(vPf); gl.bindBuffer(gl.ARRAY_BUFFER, bPf); gl.bufferSubData(gl.ARRAY_BUFFER, 0, pd, 0, c * 6); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, c); }
    gl.bindVertexArray(null);
  });
  T.ok = true;
};

/* Tileable noise used for paper grain, ink edges and breath */
A.noiseTex = gl => {
  const n = 256, d = new Uint8Array(n * n * 4), rnd = () => Math.random();
  const layer = cells => { const g = Array.from({ length: cells * cells }, rnd); return (x, y) => { const X = x / n * cells, Y = y / n * cells, i = Math.floor(X), j = Math.floor(Y), f = X - i, h = Y - j, u = f * f * (3 - 2 * f), w = h * h * (3 - 2 * h), q = (a, b) => g[(b % cells) * cells + a % cells]; return (q(i, j) * (1 - u) + q(i + 1, j) * u) * (1 - w) + (q(i, j + 1) * (1 - u) + q(i + 1, j + 1) * u) * w; }; };
  const L = [4, 8, 16, 32, 64].map(layer), M = [4, 8, 16, 32, 64].map(layer), F = [64, 128].map(layer);
  const fbm = (l, x, y) => { let a = .5, s = 0, t = 0; for (const f of l) { s += f(x, y) * a; t += a; a *= .55; } return s / t; };
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const k = (y * n + x) * 4; d[k] = A.clamp((fbm(L, x, y) - .5) * 1.9 + .5) * 255; d[k + 1] = A.clamp((fbm(M, x, y) - .5) * 1.9 + .5) * 255; d[k + 2] = (F[0](x, y) * .5 + F[1](x, y) * .5) * 255; d[k + 3] = rnd() * 255; }
  const t = G.tex(gl, d, { w: n, h: n, mip: true });
  gl.bindTexture(gl.TEXTURE_2D, t); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.REPEAT); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.REPEAT);
  return t;
};
})();
