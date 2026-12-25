/* The photos were all shot at night with a flash, so the room is dark and every click fires one.
   Star filter: bright points in each photo are smeared along eight rays on the GPU (Kawase streaks), the way the
   cross-screen filter did it in the concert shots, and the rays leave the frame and light the wall. */
(() => {
const A = window.A, G = A.gl, $ = A.$;
const BRIGHT = `in vec2 v;out vec4 o;uniform sampler2D uT;
void main(){vec2 u=(v-.5)*2.+.5;if(u.x<0.||u.y<0.||u.x>1.||u.y>1.){o=vec4(0.);return;}u.y=1.-u.y;
  vec3 c=texture(uT,u).rgb;float l=min(c.r,min(c.g*1.03,c.b*1.18));vec3 b=textureLod(uT,u,6.).rgb;float bl=dot(b,vec3(.33));
  float k=smoothstep(.84,.97,l)*(1.-smoothstep(.22,.5,bl));o=vec4(c*k*3.,1.);}`;
const STREAK = `in vec2 v;out vec4 o;uniform sampler2D uT;uniform vec2 uD;uniform float uStep;uniform vec3 uAtt;
void main(){vec3 c=vec3(0.);for(int s=0;s<4;s++){float d=pow(4.,uStep)*float(s);vec2 u=v+uD*d;if(u.x<0.||u.y<0.||u.x>1.||u.y>1.)break;c+=pow(uAtt,vec3(d))*texture(uT,u).rgb;}o=vec4(c*.62,1.);}`;
const SHOW = `in vec2 v;out vec4 o;uniform sampler2D uA,uAs,uB,uNoise;uniform vec4 uRa,uRb;uniform vec2 uRes,uHit;uniform float uTa,uTb,uT,uStar,uHas,uHasB,uSoft,uDpr;
vec2 loc(vec2 f,vec4 r,float th){vec2 d=f-r.xy;float c=cos(th),s=sin(th);d=mat2(c,-s,s,c)*d;return d/r.zw+.5;}
float box(vec2 f,vec4 r,float th){vec2 d=f-r.xy;float c=cos(th),s=sin(th);d=abs(mat2(c,-s,s,c)*d)-r.zw*.5;return length(max(d,0.))+min(max(d.x,d.y),0.);}
float ray(vec2 d,float a){vec2 k=vec2(cos(a),sin(a));float x=abs(dot(d,k)),y=abs(dot(d,vec2(-k.y,k.x)));return exp(-y*y*.09)*exp(-x*.0052)+.35*exp(-y*y*.012)*exp(-x*.013);}
void main(){
  vec2 f=vec2(gl_FragCoord.x,uRes.y-gl_FragCoord.y)/uDpr,full=uRes/uDpr;
  float pop=exp(-uT/.085)*uSoft,blow=exp(-uT/.2)*uSoft,room=exp(-uT/.30)*uSoft;
  float dist=length((f-uRa.xy)/full.y);
  float gr=texture(uNoise,f*.0052).b*.6+texture(uNoise,f*.0019).r*.5;
  vec3 wall=vec3(.42,.415,.41)*(.72+.5*gr);
  float sh=box(f-vec2(0.,14.),uRa,uTa);
  float lit=room*(1.25/(1.+dist*dist*7.))*uHas;
  lit*=mix(.16,1.,smoothstep(-10.,60.,sh));
  vec3 c=vec3(.012,.012,.016)+wall*lit;
  // the last picture, burnt into the retina
  if(uHasB>.5){vec2 q=loc(f,uRb,uTb);if(q.x>-.05&&q.y>-.05&&q.x<1.05&&q.y<1.05){
    vec3 n=textureLod(uB,q,4.5).rgb;float e=smoothstep(-.05,.03,min(min(q.x,q.y),min(1.-q.x,1.-q.y)));
    c+=(vec3(.62,.72,.78)-n*vec3(.62,.72,.78))*e*.20*smoothstep(.12,.32,uT)*exp(-uT/.75)*uSoft;}}
  if(uHas>.5){
    vec2 q=loc(f,uRa,uTa);float d=box(f,uRa,uTa);float m=smoothstep(.7,-.7,d);
    if(m>0.){
      vec3 i=texture(uA,clamp(q,.001,.999)).rgb;
      vec3 x=i*i;x=1.-exp(-x*(1.+9.*blow)*2.2);x=sqrt(x);
      i=mix(i,mix(x,vec3(1.,.985,.96),pop*.85),clamp(blow*1.6,0.,1.));
      i*=smoothstep(-.05,.02,uT);
      c=mix(c,i,m);
    }
    vec2 s=(q-.5)*.5+.5;
    if(s.x>0.&&s.y>0.&&s.x<1.&&s.y<1.){vec3 st=texture(uAs,vec2(s.x,1.-s.y)).rgb;float ed=smoothstep(0.,.12,min(min(s.x,s.y),min(1.-s.x,1.-s.y)));c+=st*ed*uStar*(m>.5?.75:1.);}
    vec2 h=f-uHit;float b=exp(-uT/.11)*uSoft;
    if(b>.01){float a=.12;vec3 y=vec3(0.);for(int k=0;k<4;k++){float an=a+float(k)*.7854;y+=vec3(ray(h,an),ray(h*1.05,an)*.93,ray(h*1.12,an)*.82)*(k%2==0?1.:.55);}y+=vec3(1.,.97,.9)*exp(-length(h)/46.)*1.4;c+=y*b;}
  }
  c+=vec3(1.,.98,.95)*pop*.18*uHas;
  o=vec4(c,1.);
}`;

const F = A.flash = { i: -1, n: 0, t: 99, busy: false };
F.photos = () => A.C.photos;

F.init = () => {
  const box = $('#room'), canvas = $('#room canvas'), pic = $('#room .plain'), cap = $('#cap'), strip = $('#strip');
  const gl = G.ctx(canvas, { alpha: false });
  const float = gl && (gl.getExtension('EXT_color_buffer_float') || gl.getExtension('EXT_color_buffer_half_float'));
  let bright, streak, show, noise, va;
  const cache = new Map();
  let live = !!gl;
  if (gl) try {
    bright = G.prog(gl, G.QUAD, BRIGHT); streak = G.prog(gl, G.QUAD, STREAK); show = G.prog(gl, G.QUAD, SHOW); noise = A.noiseTex(gl); va = gl.createVertexArray();
  } catch (e) { console.warn('flash off', e); live = false; }
  const plain = () => { live = false; box.classList.add('noweb'); };
  if (!live) plain();
  gl && canvas.addEventListener('webglcontextlost', e => { e.preventDefault(); plain(); paint(); });

  const SW = 512;
  const stars = (tex, ar) => {
    const w = ar > 1 ? SW : Math.round(SW * ar), h = ar > 1 ? Math.round(SW / ar) : SW, o = { w, h, i: float ? gl.RGBA16F : gl.RGBA8, t: float ? gl.HALF_FLOAT : gl.UNSIGNED_BYTE };
    const T = [0, 1, 2, 3].map(() => G.tex(gl, null, o)), B = T.map(x => G.fbo(gl, x));   // 0 bright, 1/2 ping-pong, 3 sum
    gl.viewport(0, 0, w, h); gl.disable(gl.BLEND); gl.bindVertexArray(va);
    gl.bindFramebuffer(gl.FRAMEBUFFER, B[3]); gl.clearColor(0, 0, 0, 1); gl.clear(gl.COLOR_BUFFER_BIT);
    gl.bindFramebuffer(gl.FRAMEBUFFER, B[0]); gl.useProgram(bright.p); G.bind(gl, 0, tex, bright.u.uT); gl.drawArrays(gl.TRIANGLES, 0, 3);
    gl.useProgram(streak.p);
    for (let k = 0; k < 8; k++) {
      const a = .1 + k * Math.PI / 4, major = k % 2 === 0; let src = T[0], j = 0;
      const att = major ? [.985, .972, .955] : [.955, .962, .975];             // warm long rays, cyan short ones
      for (let s = 0; s < 4; s++) {
        const last = s === 3, dst = last ? B[3] : B[1 + j];
        gl.bindFramebuffer(gl.FRAMEBUFFER, dst); if (last) { gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE); }
        gl.uniform2f(streak.u.uD, Math.cos(a) / w, Math.sin(a) / h); gl.uniform1f(streak.u.uStep, s); gl.uniform3f(streak.u.uAtt, ...att);
        G.bind(gl, 0, src, streak.u.uT); gl.drawArrays(gl.TRIANGLES, 0, 3); gl.disable(gl.BLEND);
        src = T[1 + j]; j = 1 - j;
      }
    }
    B.forEach(b => gl.deleteFramebuffer(b)); [0, 1, 2].forEach(k => gl.deleteTexture(T[k]));
    return T[3];
  };
  const get = i => {
    const p = F.photos()[i]; if (!p) return Promise.reject();
    if (cache.has(p.src)) return cache.get(p.src);
    const job = A.img(A.mediaURL(p.src)).then(im => {
      const r = { w: im.naturalWidth, h: im.naturalHeight };
      if (live) { r.tex = G.tex(gl, im, { mip: true }); r.star = stars(r.tex, r.w / r.h); }
      return r;
    });
    cache.set(p.src, job); job.catch(() => cache.delete(p.src));
    if (cache.size > 6) { const k = [...cache.keys()].find(k => k !== p.src && k !== F.photos()[F.i]?.src && k !== prev?.src); if (k) { cache.get(k).then(r => { if (r.tex) { gl.deleteTexture(r.tex); gl.deleteTexture(r.star); } }); cache.delete(k); } }
    return job;
  };

  let cur = null, prev = null, hit = [innerWidth / 2, innerHeight / 2], lastFlash = -9;
  const tilt = i => ((i * 7919 % 13) / 13 - .5) * .05;
  const place = r => {
    const w = canvas.clientWidth, h = canvas.clientHeight, small = w < 760, foot = strip.offsetHeight + (small ? 128 : 26), top = small ? 84 : 86;
    const aw = small ? w - 24 : w * .9, ah = h - top - foot, s = Math.min(aw / r.w, ah / r.h, small ? 9 : 1.5);
    const pw = r.w * s, ph = r.h * s, tall = r.h > r.w;
    return [small ? w / 2 : tall ? w * .62 : Math.max(w * .56, Math.min(w - 40 - pw / 2, w * .58)), top + ah / 2, pw, ph];
  };
  const paint = () => {
    const P = F.photos(), p = P[F.i]; if (!p) return;
    pic.src = A.mediaURL(p.src); pic.alt = p.alt || p.title || 'Photo';
    const t = p.title || '';
    cap.hidden = !t; if (t) { const len = t.length; cap.style.setProperty('--fs', len < 10 ? 1 : len < 20 ? .74 : len < 32 ? .56 : .46); A.melt.set(cap, t, { year: () => A.SOLID + 6 }); cap._melt.L.forEach(l => { l.y = 2050; }); }
    $('#shot-live').textContent = `Photo ${F.i + 1} of ${P.length}. ${t ? t + '. ' : ''}${p.alt || ''}`;
    A.$$('#strip button').forEach((b, k) => { b.setAttribute('aria-current', k === F.i); });
    const on = strip.children[F.i]; if (on && strip.scrollWidth > strip.clientWidth + 4) strip.scrollTo({ left: on.offsetLeft - strip.clientWidth / 2 + on.offsetWidth / 2, behavior: 'smooth' });
  };
  F.go = (i, x, y) => {
    const n = F.photos().length; if (!n || F.busy || A.now - lastFlash < .42) return;     // never faster than about two flashes a second
    i = (i + n) % n; F.busy = true;
    get(i).then(r => {
      F.busy = false; prev = cur; cur = { ...r, i, src: F.photos()[i].src }; F.i = i; F.t = 0; lastFlash = A.now;
      const b = canvas.getBoundingClientRect(); hit = x == null ? [b.width * (.5 + Math.random() * .24), b.height * (.3 + Math.random() * .2)] : [x - b.left, y - b.top];
      A.sound.flash(); paint(); get((i + 1) % n).catch(() => {});
    }).catch(() => { F.busy = false; });
  };
  F.reset = () => { F.i = -1; cur = prev = null; F.t = 99; build(); if (seen) F.go(0); };
  const build = () => {
    strip.innerHTML = F.photos().map((p, i) => `<button type="button" data-i="${i}" aria-label="${A.esc(p.title || p.alt || 'Photo ' + (i + 1))}"><img src="${A.esc(A.mediaURL(p.thumb || p.src))}" alt="" loading="lazy" decoding="async"></button>`).join('');
    $('#photos').hidden = !F.photos().length;
  };
  $('#hint').textContent = A.touch ? 'Tap for flash' : 'Click for flash';
  let seen = false; build();

  // click right half: next, left quarter: back
  $('#shutter').addEventListener('click', e => { const r = box.getBoundingClientRect(), back = e.detail && (e.clientX - r.left) < r.width * .22; F.go(F.i + (back ? -1 : 1), e.detail ? e.clientX : null, e.clientY); });
  strip.addEventListener('click', e => { const b = e.target.closest('button'); if (b) F.go(+b.dataset.i); });
  let tx = null; $('#shutter').addEventListener('touchstart', e => { tx = e.touches[0].clientX; }, { passive: true });
  $('#shutter').addEventListener('touchend', e => { const d = e.changedTouches[0].clientX - tx; if (Math.abs(d) > 46) { e.preventDefault(); F.go(F.i + (d < 0 ? 1 : -1)); } });
  addEventListener('keydown', e => {
    if (e.target.closest('input,textarea,select,dialog,#editor') || e.altKey || e.metaKey || e.ctrlKey) return;
    const r = box.getBoundingClientRect(); if (r.top > innerHeight * .5 || r.bottom < innerHeight * .5) return;
    if (e.key === 'ArrowRight') { e.preventDefault(); F.go(F.i + 1); } if (e.key === 'ArrowLeft') { e.preventDefault(); F.go(F.i - 1); }
  });

  let starK = 0;
  A.onTick(dt => {
    const r = box.getBoundingClientRect(), inView = r.bottom > 0 && r.top < innerHeight;
    if (!seen && r.top < innerHeight * 1.6) get(0).catch(() => {});
    if (!seen && r.top < innerHeight * .42 && r.bottom > 0) { seen = true; F.go(0); }
    F.t += dt; if (!inView || !live) return;
    const re = A.fitCanvas(canvas, 1.75);
    starK = A.damp(starK, A.playing ? A.bass * .9 + A.voice * .1 : 0, 14, dt);      // at rest the photo is shown exactly as it is
    if (!re && !A.playing && F.t > 4 && (Math.floor(A.now * 60) & 3)) return;       // nearly still: draw every fourth frame
    const u = show.u, d = canvas.width / canvas.clientWidth;
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, canvas.width, canvas.height); gl.disable(gl.BLEND); gl.bindVertexArray(va); gl.useProgram(show.p);
    gl.uniform2f(u.uRes, canvas.width, canvas.height); gl.uniform1f(u.uDpr, d); gl.uniform1f(u.uT, F.t); gl.uniform2f(u.uHit, ...hit); gl.uniform1f(u.uSoft, A.reduced ? 0 : 1);
    gl.uniform1f(u.uHas, cur ? 1 : 0); gl.uniform1f(u.uHasB, prev ? 1 : 0); gl.uniform1f(u.uStar, starK + (A.reduced ? 0 : 2.8 * Math.exp(-F.t / .5)));
    G.bind(gl, 3, noise, u.uNoise);
    if (cur) { gl.uniform4f(u.uRa, ...place(cur)); gl.uniform1f(u.uTa, tilt(cur.i)); G.bind(gl, 0, cur.tex, u.uA); G.bind(gl, 1, cur.star, u.uAs); } else { G.bind(gl, 0, noise, u.uA); G.bind(gl, 1, noise, u.uAs); gl.uniform4f(u.uRa, 1, 1, 1, 1); }
    if (prev) { gl.uniform4f(u.uRb, ...place(prev)); gl.uniform1f(u.uTb, tilt(prev.i)); G.bind(gl, 2, prev.tex, u.uB); } else G.bind(gl, 2, noise, u.uB);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  });
};
})();
