/* Frost on the glass. Not a picture of frost: a dendritic solidification model (Kobayashi 1993) running live on
   the GPU. Crystals nucleate at the screen edges once the page drops below 0°, grow branches at 60°, and melt
   wherever the pointer goes. After a wipe they grow back in from the cut edge.
   State texture: r = solid, g = latent heat, b = crystal orientation, a = when this cell froze. */
(() => {
const A = window.A, G = A.gl;
const STEP = `in vec2 v;out vec4 o;uniform sampler2D uS;uniform ivec2 uN;uniform float uCell,uLimit,uClock,uSeedNoise;uniform vec4 uSeeds[6];uniform vec4 uPtr;uniform float uHeat,uAll;
const float DX=.03,DT=.0002,TAU=.0003,ALPHA=.9,GAM=10.;uniform float EPS,DEL,K,uRel;
vec4 S(ivec2 c){return texelFetch(uS,clamp(c,ivec2(0),uN-1),0);}
float hash(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float seg(vec2 p,vec2 a,vec2 b){vec2 d=b-a;float t=clamp(dot(p-a,d)/max(dot(d,d),1e-4),0.,1.);return length(p-a-d*t);}
// eps*eps' and eps^2 for a gradient direction
vec2 aniso(vec2 g,float th){float a=length(g)<1e-6?0.:atan(g.y,g.x)-th;float e=EPS*(1.+DEL*cos(6.*a));float d=-EPS*6.*DEL*sin(6.*a);return vec2(e*d,e*e);}
void main(){
  ivec2 c=ivec2(gl_FragCoord.xy);vec4 s=S(c);
  vec4 E=S(c+ivec2(1,0)),W=S(c-ivec2(1,0)),N=S(c+ivec2(0,1)),Z=S(c-ivec2(0,1));
  vec2 px=(vec2(c)+.5)*uCell;
  float seed=0.;float th=s.b;
  for(int i=0;i<6;i++){if(uSeeds[i].z>0.&&length(px-uSeeds[i].xy)<uSeeds[i].z){seed=1.;th=uSeeds[i].w;}}
  if(s.r+E.r+W.r+N.r+Z.r+s.g+seed<.0005){o=vec4(0.,0.,s.b,s.a);return;}
  vec4 NE=S(c+ivec2(1,1)),NW=S(c+ivec2(-1,1)),SE=S(c+ivec2(1,-1)),SW=S(c-ivec2(1,1));
  float EE=S(c+ivec2(2,0)).r,WW=S(c-ivec2(2,0)).r,NN=S(c+ivec2(0,2)).r,SS=S(c-ivec2(0,2)).r;
  // the growing front inherits its orientation from the solid it grew out of
  if(s.r<.05&&seed<.5){float m=.0;vec4 q[4]=vec4[4](E,W,N,Z);for(int i=0;i<4;i++)if(q[i].r>m){m=q[i].r;th=q[i].b;}}
  float h=.5/DX;
  vec2 gE=vec2(EE-s.r,NE.r-SE.r)*h,gW=vec2(s.r-WW,NW.r-SW.r)*h,gN=vec2(NE.r-NW.r,NN-s.r)*h,gS=vec2(SE.r-SW.r,s.r-SS)*h;
  vec2 g0=vec2(E.r-W.r,N.r-Z.r)*h;
  vec2 aE=aniso(gE,th),aW=aniso(gW,th),aN=aniso(gN,th),aS=aniso(gS,th),a0=aniso(g0,th);
  float t1=(aN.x*gN.x-aS.x*gS.x)*h, t2=(aE.x*gE.y-aW.x*gW.y)*h;
  float lp=(2.*(E.r+W.r+N.r+Z.r)+NE.r+NW.r+SE.r+SW.r-12.*s.r)/(3.*DX*DX);
  float lt=(2.*(E.g+W.g+N.g+Z.g)+NE.g+NW.g+SE.g+SW.g-12.*s.g)/(3.*DX*DX);
  vec2 ge=vec2(aE.y-aW.y,aN.y-aS.y)*h;
  // how far in from the edge the cold reaches, uneven like a real window
  vec2 full=vec2(uN)*uCell;vec2 e=min(px,full-px);float edge=min(e.x,e.y);
  float wob=.62+.5*sin(px.x*.011+uSeedNoise)*sin(px.y*.013-uSeedNoise*1.7)+.22*sin((px.x-px.y)*.027);
  float lim=uLimit*wob*(.55+.75*fract(th*37.7));            // every crystal gets its own reach
  // and frays into needles along whichever of its axes points inward
  vec2 nr=e.x<e.y?vec2(1.,0.):vec2(0.,1.),ax=nr;float best=0.;
  for(int i=0;i<3;i++){float a=th+float(i)*1.0472;vec2 q=vec2(cos(a),sin(a));float k=abs(dot(q,nr));if(k>best){best=k;ax=q;}}
  float cc=dot(px,vec2(-ax.y,ax.x))/15.+th*9.;float tooth=1.-abs(fract(cc)*2.-1.);
  lim+=(tooth*tooth*(.35+hash(vec2(floor(cc),floor(th*40.))))*1.1-.4)*min(uLimit*.55,95.);
  float warm=smoothstep(lim-46.,lim+16.,edge)*.66+uAll;
  float hd=seg(px,uPtr.xy,uPtr.zw);float hot=uHeat*(1.-smoothstep(16.,64.,hd));
  float m=ALPHA/3.14159*atan(GAM*(1.-s.g))-warm-hot*2.;
  float r=s.r,n=(hash(vec2(c)+fract(uClock*.0137)*91.)-.5);
  float dp=(t1-t2+a0.y*lp+dot(ge,g0)+r*(1.-r)*(r-.5+m+n*.10))/TAU;
  float p=clamp(r+DT*dp,0.,1.);
  p=max(0.,p-hot*.09-uAll*.02*step(p,.98)-warm*.0035);
  if(seed>.5)p=1.;
  float T=s.g+DT*lt+K*(p-r);
  T=max(0.,T*(1.-uRel)-hot*.05);
  float born=s.a;if(s.r<.35&&p>=.35)born=mod(uClock/16.,128.);
  o=vec4(p,T,th,born);
}`;
const SHOW = `in vec2 v;out vec4 o;uniform sampler2D uS,uNoise;uniform ivec2 uN;uniform vec2 uRes,uPtr;uniform float uDpr,uNight;
vec4 S(ivec2 c){return texelFetch(uS,clamp(c,ivec2(0),uN-1),0);}
float D(float a,float b){return mod(a-b+64.,128.)-64.;}
vec4 R(ivec2 c){vec4 m=S(c),e=S(c+ivec2(1,0)),w=S(c-ivec2(1,0)),n=S(c+ivec2(0,1)),s=S(c-ivec2(0,1));
  vec2 g=vec2(D(e.a,m.a)*min(e.r,m.r)-D(w.a,m.a)*min(w.r,m.r),D(n.a,m.a)*min(n.r,m.r)-D(s.a,m.a)*min(s.r,m.r))*.5;
  return vec4(clamp(g,-3.,3.),vec2(e.r-w.r,n.r-s.r)*.5);}
void main(){
  vec2 f=v*vec2(uN)-.5;ivec2 c=ivec2(floor(f));vec2 w=fract(f);
  vec4 a=S(c),b=S(c+ivec2(1,0)),d=S(c+ivec2(0,1)),e=S(c+ivec2(1,1));
  float p=mix(mix(a.r,b.r,w.x),mix(d.r,e.r,w.x),w.y),T=mix(mix(a.g,b.g,w.x),mix(d.g,e.g,w.x),w.y);
  if(p+T<.004){o=vec4(0.);return;}
  // ridge relief from the order in which cells froze, smoothed between cells
  vec4 r0=mix(mix(R(c),R(c+ivec2(1,0)),w.x),mix(R(c+ivec2(0,1)),R(c+ivec2(1,1)),w.x),w.y);
  vec2 g=r0.xy,gp=r0.zw;
  float gl=length(g);vec2 gn=gl>1e-4?g/gl*min(gl*1.7,1.):vec2(0.);
  vec2 px=vec2(gl_FragCoord.x,uRes.y-gl_FragCoord.y)/uDpr;
  float tex=texture(uNoise,px*.012).b-.5;
  vec3 n=normalize(vec3(-gn*1.15-gp*1.5+tex*.25,1.));
  vec2 to=uPtr-px;to.y=-to.y;vec3 L=normalize(vec3(to/(140.+length(to)),.75));
  float dif=max(dot(n,normalize(vec3(-.5,.7,.6))),0.);float sp=pow(max(dot(n,normalize(L+vec3(0.,0.,1.))),0.),26.);
  float body=smoothstep(.18,.62,p);
  float th=a.b*7.;vec3 ice=mix(vec3(.50,.70,.83),vec3(.93,.975,1.),dif)+.05*sin(th);
  ice=mix(ice,vec3(1.),sp*.85);
  float al=body*(.40+.38*dif+.35*sp+.10*min(gl,1.));
  float haze=smoothstep(.02,.9,T)*.17*(1.-body*.6);
  float A=clamp(al+haze,0.,.93);vec3 col=mix(vec3(.86,.94,.98),ice,body);
  col*=mix(1.,.72,uNight);
  o=vec4(col*A,A);
}`;

const F = A.frostGlass = { on: false, amount: 0, eps: .01, del: .05, K: 3, rel: .0012 };
F.init = () => {
  const canvas = A.$('#frost'), gl = G.ctx(canvas, { powerPreference: 'default' });
  if (!gl || !(gl.getExtension('EXT_color_buffer_float') || gl.getExtension('EXT_color_buffer_half_float'))) { canvas.remove(); return; }
  let step, show;
  try { step = G.prog(gl, G.QUAD, STEP); show = G.prog(gl, G.QUAD, SHOW); } catch (e) { console.warn('frost off', e); canvas.remove(); return; }
  const noise = A.noiseTex(gl), va = gl.createVertexArray(), seedNoise = Math.random() * 6.28;
  let t = [], f = [], nw = 0, nh = 0, cell = 2, clock = 0, cur = 0, alive = false, lost = false, vw = 0, vh = 0;
  const alloc = () => {
    vw = innerWidth; vh = canvas.clientHeight; cell = Math.max(2, Math.sqrt(vw * vh / 250000)); nw = Math.ceil(vw / cell); nh = Math.ceil(vh / cell);
    t.forEach(x => gl.deleteTexture(x)); f.forEach(x => gl.deleteFramebuffer(x));
    // Heat diffuses in steps too small for 16-bit floats, so ask for 32 and only settle for 16 where a GPU can't draw to it.
    for (const [i, ty] of [[gl.RGBA32F, gl.FLOAT], [gl.RGBA16F, gl.HALF_FLOAT]]) {
      t = [0, 1].map(() => G.tex(gl, null, { w: nw, h: nh, i, t: ty, filter: gl.NEAREST })); f = t.map(x => G.fbo(gl, x));
      if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) === gl.FRAMEBUFFER_COMPLETE) break;
    }
    f.forEach(x => { gl.bindFramebuffer(gl.FRAMEBUFFER, x); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); });
    if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE) { lost = true; canvas.remove(); }
    alive = false;
  };
  alloc();
  canvas.addEventListener('webglcontextlost', e => { e.preventDefault(); lost = true; canvas.style.display = 'none'; });
  // Ignore the address bar sliding in and out on phones.
  let rz; addEventListener('resize', () => { clearTimeout(rz); rz = setTimeout(() => { if (Math.abs(innerWidth - vw) > 4 || Math.abs(canvas.clientHeight - vh) > 140) alloc(); }, 200); });

  let seedT = 0, sy = scrollY, rush = 0, idle = 0;
  const seeds = new Float32Array(24);
  const plant = () => {
    const per = 2 * (vw + vh); let q = Math.random() * per, x, y;
    if (q < vw) { x = q; y = 0; } else if ((q -= vw) < vw) { x = q; y = vh; } else if ((q -= vw) < vh) { x = 0; y = q; } else { x = vw; y = q - vh; }
    return [x, y, cell * 2.6, Math.random() * 1.047];
  };
  A.onTick(dt => {
    if (lost) return;
    const P = A.pointer, target = A.reduced ? Math.min(A.frost, .35) : A.frost;
    rush = Math.max(0, rush - dt * .9); const ds = Math.abs(scrollY - sy); sy = scrollY; rush = Math.min(.55, rush + ds / 2600);
    F.amount = A.damp(F.amount, target, 1.2, dt);
    const growing = F.amount > .02;
    if (!growing && !alive) return;
    if (!growing) { idle += dt; if (idle > 9) { alive = false; idle = 0; gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, canvas.width, canvas.height); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); f.forEach(x => { gl.bindFramebuffer(gl.FRAMEBUFFER, x); gl.clear(gl.COLOR_BUFFER_BIT); }); return; } } else { idle = 0; alive = true; }
    A.fitCanvas(canvas, 1.5);
    const limit = growing ? Math.min(vw, vh) * A.lerp(.07, vw < 700 ? .3 : .36, F.amount) * (1 - rush) : 0;
    seeds.fill(0);
    seedT -= dt * (.4 + F.amount * 2.2) * (growing ? 1 : 0);
    if (seedT < 0) { seedT = .16; for (let i = 0; i < 3; i++) seeds.set(plant(), i * 4); }
    gl.disable(gl.BLEND); gl.bindVertexArray(va); gl.useProgram(step.p); const u = step.u;
    gl.viewport(0, 0, nw, nh); gl.uniform2i(u.uN, nw, nh); gl.uniform1f(u.uCell, cell); gl.uniform1f(u.uLimit, limit); gl.uniform1f(u.uSeedNoise, seedNoise); gl.uniform1f(u.EPS, F.eps); gl.uniform1f(u.DEL, F.del); gl.uniform1f(u.K, F.K); gl.uniform1f(u.uRel, F.rel);
    gl.uniform4f(u.uPtr, P.x, vh - P.y, P.px || P.x, vh - (P.py || P.y)); gl.uniform1f(u.uAll, growing ? 0 : .6);
    const heat = P.seen && A.now - P.t < (A.touch ? .15 : 4) ? 1 : 0; gl.uniform1f(u.uHeat, heat);
    const flip = seeds.slice(); for (let i = 0; i < 6; i++) flip[i * 4 + 1] = vh - flip[i * 4 + 1];
    const steps = Math.max(1, Math.round((1.4 + F.amount * 1.8) * dt * 60 * (F.boost || 1)));
    for (let k = 0; k < Math.min(steps, F.boost ? 60 : 5); k++) {
      gl.uniform4fv(u.uSeeds, k ? new Float32Array(24) : flip); gl.uniform1f(u.uClock, ++clock);
      G.bind(gl, 0, t[cur], u.uS); gl.bindFramebuffer(gl.FRAMEBUFFER, f[1 - cur]); gl.drawArrays(gl.TRIANGLES, 0, 3); cur = 1 - cur;
    }
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, canvas.width, canvas.height); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
    gl.useProgram(show.p); const s = show.u; G.bind(gl, 0, t[cur], s.uS); G.bind(gl, 1, noise, s.uNoise);
    gl.uniform2i(s.uN, nw, nh); gl.uniform2f(s.uRes, canvas.width, canvas.height); gl.uniform1f(s.uDpr, canvas.width / vw); gl.uniform2f(s.uPtr, P.x, P.y); gl.uniform1f(s.uNight, A.night ? 1 : 0);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  });
  F.on = true;
};
})();
