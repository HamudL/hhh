"""Small offline renderer for the trailer (OpenGL on the CPU through Mesa).
World: x right, y away from the camera, z up, metres. Everything is linear light until the last pass."""
import moderngl, numpy as np, cv2, math, os
from paths import D, SITE, HERE, YEARS, font_file

# ------------------------------------------------------------------ maths
def norm(v): v = np.asarray(v, float); return v / np.linalg.norm(v)
def ss(a, b, x): x = min(1., max(0., (x - a) / (b - a))) if a != b else float(x >= a); return x * x * (3 - 2 * x)
def lerp(a, b, t): return a + (b - a) * t
def clamp(x, a=0., b=1.): return a if x < a else b if x > b else x
def eout(x, p=3): return 1 - (1 - clamp(x)) ** p
def ein(x, p=3): return clamp(x) ** p
def eio(x, p=3): x = clamp(x); return .5 * (2 * x) ** p if x < .5 else 1 - .5 * (2 - 2 * x) ** p
def back(x, s=1.7): x = clamp(x) - 1; return x * x * ((s + 1) * x + s) + 1
def kick(t, k=7.): return math.exp(-k * t) if t >= 0 else 0.
def spring(t, w=22., z=.38):
    """0 -> 1 with overshoot"""
    if t <= 0: return 0.
    wd = w * math.sqrt(1 - z * z); return 1 - math.exp(-z * w * t) * (math.cos(wd * t) + z * w / wd * math.sin(wd * t))
def look(eye, tgt, roll=0.):
    eye = np.asarray(eye, float); f = norm(np.asarray(tgt, float) - eye); r = norm(np.cross(f, [0, 0, 1.])); u = np.cross(r, f)
    if roll: c, s = math.cos(roll), math.sin(roll); r, u = r * c + u * s, u * c - r * s
    m = np.eye(4); m[0, :3] = r; m[1, :3] = u; m[2, :3] = -f; m[:3, 3] = -m[:3, :3] @ eye; return m
def persp(fovy, asp, n=.05, f=80.):
    t = 1 / math.tan(fovy / 2); m = np.zeros((4, 4)); m[0, 0] = t / asp; m[1, 1] = t; m[2, 2] = (f + n) / (n - f); m[2, 3] = 2 * f * n / (n - f); m[3, 2] = -1; return m
def quat(ax, a): ax = norm(ax); return np.array([*(ax * math.sin(a / 2)), math.cos(a / 2)])
def qmul(a, b):
    x1, y1, z1, w1 = a[..., 0], a[..., 1], a[..., 2], a[..., 3]; x2, y2, z2, w2 = b[..., 0], b[..., 1], b[..., 2], b[..., 3]
    return np.stack([w1*x2+x1*w2+y1*z2-z1*y2, w1*y2-x1*z2+y1*w2+z1*x2, w1*z2+x1*y2-y1*x2+z1*w2, w1*w2-x1*x2-y1*y2-z1*z2], -1)
def quats(ax, a):
    """many axis/angle pairs at once"""
    s = np.sin(a / 2)[:, None]; return np.concatenate([ax * s, np.cos(a / 2)[:, None]], 1)
def qfrom(a, b):
    """rotation that takes direction a to direction b"""
    a, b = norm(a), norm(b); c = np.cross(a, b); w = 1 + a @ b
    if w < 1e-6: return np.array([1., 0, 0, 0])
    q = np.array([*c, w]); return q / np.linalg.norm(q)

# ------------------------------------------------------------------ solids: convex, described by their planes
def solid(planes):
    """planes (k,4): n.x <= w. Returns triangles (n,3 points), plane index per triangle, planes that really bound the body."""
    P = np.asarray(planes, float); P = P / np.linalg.norm(P[:, :3], axis=1)[:, None]; pts = []
    k = len(P)
    for i in range(k):
        for j in range(i + 1, k):
            for l in range(j + 1, k):
                m = P[[i, j, l], :3]
                if abs(np.linalg.det(m)) < 1e-6: continue
                x = np.linalg.solve(m, P[[i, j, l], 3])
                if np.all(P[:, :3] @ x <= P[:, 3] + 1e-6): pts.append(x)
    pts = np.array(pts); T = []; F = []; keep = []
    for i in range(k):
        on = pts[np.abs(pts @ P[i, :3] - P[i, 3]) < 1e-5]
        if len(on) < 3: continue
        on = np.unique(on.round(6), axis=0)
        if len(on) < 3: continue
        c = on.mean(0); u = norm(np.cross(P[i, :3], [.31, .77, .55])); v = np.cross(P[i, :3], u); a = np.arctan2((on - c) @ v, (on - c) @ u); on = on[np.argsort(a)]
        idx = len(keep); keep.append(P[i])
        for q in range(1, len(on) - 1): T.append([on[0], on[q], on[q + 1]]); F.append(idx)
    return np.array(T), np.array(F), np.array(keep)
def rock(r, flat=1., k=11):
    """splinter of ice, about 1 across"""
    n = r.normal(size=(k, 3)); n /= np.linalg.norm(n, axis=1)[:, None]; w = r.uniform(.26, .52, k); n[:, 1] /= flat
    return solid(np.concatenate([np.c_[n, w], [[1, 0, 0, .62], [-1, 0, 0, .62], [0, 1, 0, .62], [0, -1, 0, .62], [0, 0, 1, .62], [0, 0, -1, .62]]]))
def crystal(r, L=1., w=.13, sides=6):
    """prism along +z with a crooked tip, root at z = 0"""
    P = []; off = r.uniform(0, 6.28)
    for i in range(sides):
        a = off + (i + r.uniform(-.22, .22)) / sides * 6.2832; P.append([math.cos(a), math.sin(a), r.uniform(-.055, .015), w * r.uniform(.72, 1.1)])
    for i in range(r.integers(3, 6)):
        a = r.uniform(0, 6.28); s = r.uniform(.25, .62); d = np.array([math.cos(a), math.sin(a), s]); d /= np.linalg.norm(d); tip = np.array([r.uniform(-.25, .25) * w, r.uniform(-.25, .25) * w, L * r.uniform(.94, 1.03)]); P.append([*d, d @ tip])
    P.append([0, 0, -1, 0.]); P.append([0, 0, 1, L * 1.05]); return solid(np.array(P))

class Bodies:
    """A set of solids drawn in one go. Every instance has its own place, turn, size and looks."""
    def __init__(s, e, protos, which):
        s.e, s.n = e, len(which); K = 18; pl = np.zeros((len(protos), K, 4), 'f4'); pl[..., 3] = 1e6; V = []
        for i, (T, F, P) in enumerate(protos): assert len(P) <= K, len(P); pl[i, :len(P)] = P
        for inst, p in enumerate(which):
            T, F, P = protos[p]; m = len(T); v = np.zeros((m, 3, 6), 'f4'); v[..., :3] = T; v[..., 3] = F[:, None]; v[..., 4] = p; v[..., 5] = inst; V.append(v.reshape(-1, 6))
        V = np.concatenate(V); s.count = len(V); s.planes = e.c.texture((K, len(protos)), 4, pl.tobytes(), dtype='f4'); s.planes.filter = (moderngl.NEAREST,) * 2
        s.tr = e.c.texture((3, s.n), 4, dtype='f4'); s.tr.filter = (moderngl.NEAREST,) * 2; s.vb = e.c.buffer(V.tobytes()); s.va = e.c.vertex_array(e.P['ice'], [(s.vb, '3f 3f', 'a', 'b')]); s.vz = e.c.vertex_array(e.P['icez'], [(s.vb, '3f 3f', 'a', 'b')])
    def draw(s, pos, q, size, misc, split=None, **u):
        """pos (n,3) q (n,4) size (n) misc (n,4): seed, frost, glow, visible. split: distance; ice nearer than that also bends the ice behind it"""
        e = s.e
        if split is not None:
            near = np.linalg.norm(np.asarray(pos) - e.eye, axis=1) < split
            for sel in (~near, near):
                if (misc[:, 3] * sel).any(): m = np.array(misc, float); m[:, 3] *= sel; s.draw(pos, q, size, m, **u)
            return
        d = np.zeros((s.n, 3, 4), 'f4'); d[:, 0, :3] = pos; d[:, 0, 3] = size; d[:, 1] = q; d[:, 2] = misc; s.tr.write(d.tobytes()); e.grab(); c = e.c
        c.enable(moderngl.DEPTH_TEST | moderngl.CULL_FACE); c.depth_func = '<'; e.scene.use(); z = e.P['icez']; e.bind(z, uTr=s.tr); e.setu(z, uVP=e.VP); e.scene.color_mask = (False,) * 4; s.vz.render(moderngl.TRIANGLES); e.scene.color_mask = (True,) * 4
        c.depth_func = '<='; e.bind(e.P['ice'], uPl=s.planes, uTr=s.tr, uCopy=e.copy, uEnv=e.env, uNoise=e.noise); e.setu(e.P['ice'], **e.camu, **u); s.va.render(moderngl.TRIANGLES); c.depth_func = '<'; c.disable(moderngl.CULL_FACE)

# ------------------------------------------------------------------ shaders
COMMON = '''#version 450
#define PI 3.14159265
float h11(float p){p=fract(p*.1031);p*=p+33.33;p*=p+p;return fract(p);}
float h21(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
vec3 rot(vec4 q,vec3 v){return v+2.*cross(q.xyz,cross(q.xyz,v)+q.w*v);}
vec3 irot(vec4 q,vec3 v){return rot(vec4(-q.xyz,q.w),v);}
float lum(vec3 c){return dot(c,vec3(.2126,.7152,.0722));}
vec3 aces(vec3 x){return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);}
vec3 unaces(vec3 y){y=clamp(y,0.,.985);vec3 a=2.43*y-2.51,b=.59*y-.03,c=.14*y;return (-b-sqrt(max(b*b-4.*a*c,0.)))/(2.*a);}
vec3 lin(vec3 c){return pow(max(c,0.),vec3(2.2));}
vec3 paper(vec3 srgb){return unaces(lin(srgb));}        // a colour that must come out exactly like this
'''
FULL = COMMON + 'out vec2 v;void main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);v=p;gl_Position=vec4(p*2.-1.,0.,1.);}'
ENVF = '''uniform sampler2D uEnv,uNoise;
vec3 env(vec3 d,float l){return textureLod(uEnv,vec2(atan(d.x,-d.y)/(2.*PI)+.5,asin(clamp(d.z,-1.,1.))/PI+.5),l).rgb;}
float n3(vec3 p){return (texture(uNoise,p.xy+p.z*vec2(.37,.17)).r+texture(uNoise,p.yz*1.03+p.x*vec2(.21,.43)).g+texture(uNoise,p.zx*.97+p.y*vec2(.31,.11)).r)/3.;}
'''
ICE_VS = COMMON + '''in vec3 a;in vec3 b;uniform sampler2D uTr;uniform mat4 uVP;out vec3 lp;out vec3 wp;flat out ivec3 id;flat out vec4 q,ps,mi;invariant gl_Position;
void main(){id=ivec3(b+.5);ps=texelFetch(uTr,ivec2(0,id.z),0);q=texelFetch(uTr,ivec2(1,id.z),0);mi=texelFetch(uTr,ivec2(2,id.z),0);lp=a;wp=ps.xyz+rot(q,a*ps.w);gl_Position=mi.w>0.?uVP*vec4(wp,1.):vec4(2.,2.,2.,1.);}'''
ICE_FS = COMMON + ENVF + '''in vec3 lp;in vec3 wp;flat in ivec3 id;flat in vec4 q,ps,mi;out vec4 o;
uniform sampler2D uPl,uCopy;uniform int uBounce=5;uniform vec3 uCam;uniform mat4 uVP;uniform float uBack=.25,uEnvK=1.,uAbs=1.,uNight=0.,uLod=0.,uWhite=.42;uniform vec4 uHeat=vec4(0,0,0,0);uniform vec3 uHeatC=vec3(1.,.25,.05);uniform float uFogA=0.;uniform vec3 uFogC=vec3(0);
vec4 pl[18];int np;
vec3 behind(vec3 p,vec3 d,float l){           // what a ray that leaves the ice sees
  vec3 e=env(d,l+uLod)*uEnvK;
  if(d.y>.03){float t=(uBack-p.y)/d.y;if(t>0.){vec4 c=uVP*vec4(p+d*t,1.);vec2 u=c.xy/c.w*.5+.5;vec2 k=smoothstep(vec2(-.12),vec2(.04),u)*smoothstep(vec2(1.12),vec2(.96),u);float m=c.w>0.?k.x*k.y*smoothstep(.03,.2,d.y):0.;return mix(e,textureLod(uCopy,clamp(u,.002,.998),l).rgb,m);}}
  return e;}
void main(){
  np=0;for(int i=0;i<18;i++){pl[i]=texelFetch(uPl,ivec2(i,id.y),0);if(pl[i].w<1e5)np=i+1;}
  float sd=mi.x,px=length(fwidth(lp));
  vec3 V=normalize(wp-uCam),d=irot(q,V),n=pl[id.x].xyz;
  // worn edges: near an edge the surface turns into the neighbour
  float e=1e9;int ne=0;for(int j=0;j<np;j++){if(j==id.x)continue;float c=dot(n,pl[j].xyz);float k=(pl[j].w-dot(pl[j].xyz,lp))/sqrt(max(1e-4,1.-c*c));if(k<e){e=k;ne=j;}}
  float bw=max(.016,px*1.1),bv=smoothstep(bw,0.,e);
  vec3 gn=vec3(n3(lp*.35+sd),n3(lp*.35+sd+.33),n3(lp*.35+sd+.71))-.5,fnz=vec3(n3(lp*2.1+sd),n3(lp*2.3+sd+.5),n3(lp*1.9+sd+.2))-.5;
  float face=h11(float(id.x)*7.7+sd*91.),frost=clamp(mi.y+smoothstep(.70,.95,face)*.45,0.,1.)*smoothstep(.36,.60,n3(lp*.8+sd*3.)+.10*face);
  vec3 N=normalize(mix(n,normalize(n+pl[ne].xyz),bv*.9)+gn*.16+fnz*.10*(frost+.25));
  float ci=max(.02,-dot(d,N)),F=.022+.978*pow(1.-ci,5.);
  vec3 col=env(rot(q,reflect(d,N)),frost*4.5+1.*bv)*F*uEnvK*1.35;
  // into the ice
  vec3 r=refract(d,N,1./1.31),p=lp,thr=vec3(1.-F),sum=vec3(0);float path=0.,lod=frost*4.2;
  for(int b=0;b<uBounce;b++){
    float t=1e9;int k=0;for(int j=0;j<np;j++){float c=dot(pl[j].xyz,r);if(c>1e-4){float tt=(pl[j].w-dot(pl[j].xyz,p))/c;if(tt<t){t=tt;k=j;}}}
    t=max(t,0.);
    // old fractures inside catch the light
    for(int c=0;c<2;c++){vec3 cn=normalize(vec3(h11(sd*37.+float(c)*3.1),h11(sd*53.+float(c)*5.7),h11(sd*71.+float(c)*9.3))-.5);float cw=(h11(sd*17.+float(c)*2.3)-.5)*.32,ct=(cw-dot(cn,p))/dot(cn,r);
      if(ct>0.&&ct<t){vec3 cp=p+r*ct;float m=smoothstep(.50,.66,n3(cp*1.15+sd*5.))*.62*smoothstep(.7,.15,length(cp));vec3 cw_=rot(q,cn*sign(-dot(cn,r)));sum+=thr*m*(env(cw_,5.)*1.2+env(rot(q,reflect(r,cn)),2.5)*.5)*uEnvK*uWhite;thr*=1.-m*.75;}}
    path+=t;p+=r*t;vec3 en=-pl[k].xyz;float co=max(0.,-dot(r,en)),s2=1.31*1.31*(1.-co*co);
    float Fr=1.;if(s2<1.){float ct=sqrt(1.-s2);float a_=(1.31*co-ct)/(1.31*co+ct),b_=(co-1.31*ct)/(co+1.31*ct);Fr=.5*(a_*a_+b_*b_);
      vec3 w=wp+rot(q,(p-lp)*ps.w);vec3 g;
      if(b<2){vec3 x0=refract(r,en,1.303),x1=refract(r,en,1.31),x2=refract(r,en,1.319);if(dot(x0,x0)<.1)x0=x1;if(dot(x2,x2)<.1)x2=x1;g=vec3(behind(w,rot(q,x0),lod).r,behind(w,rot(q,x1),lod).g,behind(w,rot(q,x2),lod).b);}
      else g=behind(w,rot(q,refract(r,en,1.31)),lod+1.);
      sum+=thr*(1.-Fr)*g*exp(-path*ps.w*vec3(1.9,.52,.20)*uAbs);}
    thr*=Fr;if(max(thr.r,thr.b)<.04)break;r=reflect(r,en);
  }
  sum+=thr*env(rot(q,r),4.)*.6*uEnvK*exp(-path*ps.w*vec3(1.9,.52,.20)*uAbs);
  col+=sum;
  vec3 Nw=rot(q,N),snow=vec3(.80,.92,1.)*(env(Nw,6.)*1.3+env(Nw,3.5)*.5)*uEnvK*uWhite;
  col=mix(col,snow,frost*.55);
  col+=bv*(.15+.9*n3(lp*3.+sd))*(env(Nw,2.)*.55+snow*.5);
  col+=mi.z*vec3(.75,.92,1.)*(.35+1.4*bv+.5*F);
  if(uHeat.w>0.){vec3 h=uHeat.xyz-wp;float dd=dot(h,h);float w=max(0.,dot(Nw,normalize(h))*.6+.4);col+=uHeatC*uHeat.w*w/(.05+dd)*(.25+1.4*bv+2.*F+frost);}
  col=mix(col,uFogC,uFogA*smoothstep(1.,9.,length(wp-uCam)));
  o=vec4(min(col,60.),1.);}'''
DEFORM = '''
uniform float uJaw=.98,uSnarl=.35,uBrow=.85,uNod=0.,uPunch=0.,uFlat=1.;uniform vec2 uLook=vec2(0);uniform vec3 uTg=vec3(0);uniform vec4 uTq=vec4(0,0,0,1);uniform float uTs=1.;
vec3 deform(vec3 a){vec2 p=a.xy,o=p;
  float jx=1.-smoothstep(290.,560.,abs(p.x-1138.)),jy=smoothstep(1360.,1840.,p.y)*(1.-.62*smoothstep(1950.,2240.,p.y));
  o.y+=(uJaw-1.)*215.*jx*jy;o.x-=(p.x-1138.)*(uJaw-1.)*.07*jx*jy;
  vec2 m=(p-vec2(1140.,1190.))/vec2(330.,190.);o.y-=uSnarl*44.*exp(-dot(m,m));
  m=vec2((abs(p.x-1138.)-250.)/130.,(p.y-1330.)/150.);o+=vec2(sign(p.x-1138.)*22.,-12.)*uSnarl*exp(-dot(m,m));
  m=(p-vec2(1160.,745.))/vec2(290.,125.);o.y+=uBrow*46.*exp(-dot(m,m));
  m=vec2((abs(p.x-1160.)-430.)/170.,(p.y-690.)/110.);o.y-=uBrow*13.*exp(-dot(m,m));
  vec2 q=(p-vec2(1145.,1140.))/vec2(1010.,980.);float z=sqrt(max(0.,1.-dot(q,q)));m=(p-vec2(1140.,1170.))/vec2(330.,280.);z+=.5*exp(-dot(m,m));
  o+=uLook*z*vec2(92.,64.);o.x-=uLook.x*q.x*q.x*sign(q.x)*46.;
  float neck=1.-smoothstep(1720.,2230.,p.y);o=mix(o,vec2(1145.,1500.)+(o-vec2(1145.,1500.))*(1.+uPunch),neck);o.y+=uNod*neck*(.6+z*.5);
  float dz=a.z-200.*uFlat;dz+=(uJaw-1.)*260.*jx*jy*uFlat;
  return vec3((o.x-1145.)/1000.,-dz*max(uFlat,.002)/1000.-.2*uFlat,(1200.-o.y)/1000.);}
vec3 world(vec3 a){vec3 p=deform(a);vec3 c=vec3(0.,-.2,0.);return uTg+c+rot(uTq,(p-c)*uTs);}
'''
TIG_VS = COMMON + '''in vec3 a;in vec3 b;in float c;uniform mat4 uVP;out vec3 wp,wn,dp;out float ed;''' + DEFORM + '''
void main(){wp=world(a);wn=rot(uTq,normalize(vec3(b.x,-b.z,-b.y)));dp=a;ed=c;gl_Position=uVP*vec4(wp,1.);}'''
TIG_FS = COMMON + ENVF + '''in vec3 wp,wn,dp;in float ed;out vec4 o;uniform vec3 uCam;uniform float uEnvK=1.,uEmber=1.,uInk=0.,uRim=1.,uFogA=0.,uEcho=0.;uniform vec3 uFogC=vec3(.1,.26,.4),uInkC=vec3(.106,.1,.126);uniform vec3 uE0,uE1;
float ggx(vec3 n,vec3 h,float a){float d=max(dot(n,h),0.);a*=a;float k=d*d*(a*a-1.)+1.;return a*a/(PI*k*k);}
void main(){vec3 V=normalize(uCam-wp),N=normalize(wn);
  vec3 w=vec3(n3(dp*.0021),n3(dp*.0023+.3),n3(dp*.0019+.6))-.5,w2=vec3(n3(dp*.009),n3(dp*.0083+.3),n3(dp*.0097+.6))-.5;N=normalize(N+w*.34+w2*.20);if(dot(N,V)<0.)N=normalize(N-1.02*dot(N,V)*V);
  float nv=max(dot(N,V),0.),F=.045+.955*pow(1.-nv,5.);vec3 R=reflect(-V,N);
  float wear=smoothstep(.52,.72,n3(dp*.0046+.2));
  float occ=mix(.35,1.,smoothstep(-.2,.7,-N.y));                       // light from behind has to get past the head
  vec3 c=vec3(.004,.004,.006)*env(N,6.)*2.;
  c+=(env(R,1.2)*F*.75+env(R,3.6)*F*.55)*mix(1.,.45,wear)*uEnvK;
  c+=pow(1.-nv,3.)*env(-V+N*.4,3.)*.35*uRim*occ;
  for(int i=0;i<2;i++){vec3 L=(i==0?uE0:uE1)-wp;float d2=dot(L,L);L/=sqrt(d2);vec3 H=normalize(L+V);float nl=max(dot(N,L),0.);float FH=.045+.955*pow(1.-max(dot(H,V),0.),5.);
    c+=vec3(1.,.23,.05)*uEmber*.085*nl/(d2+.004)*(.03+ggx(N,H,.30)*FH*1.6+ggx(N,H,.10)*FH*.5);}
  c=mix(c,uFogC,uFogA*smoothstep(-.75,.15,wp.y));
  c=mix(c,paper(uInkC+.05*wear+.02*w2.x),uInk);
  if(uEcho>0.){o=vec4(vec3(.9,.97,1.)*uEcho,uEcho);return;}
  o=vec4(c,1.);}'''
IRIS_VS = COMMON + '''in vec2 a;uniform mat4 uVP;uniform vec3 uC;uniform float uR,uSide;uniform vec2 uGaze=vec2(0);out vec2 u;''' + DEFORM + '''
void main(){u=a;gl_Position=uVP*vec4(world(vec3(uC.xy+vec2(a.x,-a.y)*uR+uGaze,uC.z)),1.);}'''
IRIS_FS = COMMON + ENVF + '''in vec2 u;out vec4 o;uniform float uSide,uGlow=1.,uPup=.34,uLid=1.,uInk=0.;
void main(){float r=length(u);if(r>1.||u.y>mix(1.4,.50-.42*u.x*uSide,uLid))discard;
  float a=atan(u.y,u.x);vec2 k=vec2(cos(a),sin(a));
  float f=texture(uNoise,k*.16+r*.05).r*1.1+texture(uNoise,k*.55+r*.09).g*.9;f=pow(f*.56,2.4)*3.2+.08;
  vec3 c=r<.55?mix(vec3(1.,.52,.13),vec3(1.,.26,.035),smoothstep(uPup,.55,r)):mix(vec3(1.,.26,.035),vec3(1.,.06,.008),smoothstep(.55,.92,r));
  c*=f*smoothstep(uPup-.02,uPup+.05,r)*(1.-smoothstep(.82,1.,r)*.92);
  c+=vec3(1.,.8,.6)*smoothstep(.17,.10,length(u-vec2(-.42,.18)))*.8;
  o=vec4(mix(c*uGlow*3.4,paper(mix(vec3(1.,.24,.1),vec3(1.,.8,.52),.75*smoothstep(1.,.5,r))*step(uPup,r)),uInk),1.);}'''
BLIT = COMMON + 'in vec2 v;out vec4 o;uniform sampler2D uT;uniform float uK=1.;void main(){o=texture(uT,v)*uK;}'
DOWN = COMMON + '''in vec2 v;out vec4 o;uniform sampler2D uT;uniform vec2 uP;uniform float uKnee=-1.;
void main(){vec3 c=texture(uT,v).rgb*4.;for(int i=0;i<4;i++){vec2 d=vec2(i<2?-1.:1.,i%2==0?-1.:1.);c+=texture(uT,v+d*uP).rgb*2.+texture(uT,v+vec2(d.x,0.)*uP*(i%2==0?1.:-1.)*1.6).rgb;}c/=16.;
if(uKnee>=0.){c=min(c,40.);float l=max(c.r,max(c.g,c.b));c*=max(0.,l-uKnee)/max(l,1e-4);}o=vec4(c,1.);}'''
UP = COMMON + '''in vec2 v;out vec4 o;uniform sampler2D uT,uB;uniform vec2 uP;uniform float uW;
void main(){vec3 c=texture(uT,v).rgb*4.;c+=(texture(uT,v+vec2(uP.x,0.)).rgb+texture(uT,v-vec2(uP.x,0.)).rgb+texture(uT,v+vec2(0.,uP.y)).rgb+texture(uT,v-vec2(0.,uP.y)).rgb)*2.;c+=texture(uT,v+uP).rgb+texture(uT,v-uP).rgb+texture(uT,v+vec2(uP.x,-uP.y)).rgb+texture(uT,v+vec2(-uP.x,uP.y)).rgb;o=vec4(texture(uB,v).rgb+c/16.*uW,1.);}'''
RAYS = COMMON + '''in vec2 v;out vec4 o;uniform sampler2D uT;uniform vec2 uC;uniform float uLen=.5;uniform float uJ;
void main(){vec2 d=(uC-v)*uLen/40.,p=v+d*h21(gl_FragCoord.xy+uJ);vec3 s=vec3(0);float w=1.,t=0.;for(int i=0;i<40;i++){s+=texture(uT,p).rgb*w;t+=w;w*=.955;p+=d;}o=vec4(s/t,1.);}'''
FINAL = COMMON + '''in vec2 v;out vec4 o;uniform sampler2D uT,uB,uR,uNoise,uDirt;uniform vec2 uRes;uniform float uBloom=.10,uRays=0.,uCA=.0,uVig=.35,uGrain=.035,uExp=1.,uSeed=0.,uFlash=0.,uFade=1.,uSat=1.,uContrast=1.,uHal=.05,uWarp=0.,uClean=0.;uniform vec3 uTint=vec3(1.),uRayC=vec3(.7,.9,1.),uLift=vec3(0.);uniform vec4 uAna=vec4(0.);
vec3 S(vec2 u){return texture(uT,u).rgb;}
void main(){vec2 c=v-.5;float r2=dot(c*vec2(uRes.x/uRes.y,1.)*1.2,c*vec2(uRes.x/uRes.y,1.)*1.2);
  vec2 u=v+c*uWarp*r2;vec2 k=c*uCA*(.25+r2*2.2);
  vec3 x=vec3(S(u+k).r,S(u).g,S(u-k).b);
  vec3 b=texture(uB,u).rgb;x=x+b*uBloom;x.r+=b.r*uHal;x.g+=b.g*uHal*.22;
  x+=texture(uR,u).rgb*uRayC*uRays;
  x*=uExp*uTint;x+=uFlash*vec3(.86,.95,1.)*3.;
  x=aces(max(x,0.));
  x=mix(vec3(lum(x)),x,uSat);x=mix(x,x*x*(3.-2.*x),uContrast-1.);x+=uLift*(1.-x)*(1.-x);
  x*=1.-uVig*smoothstep(.12,1.15,r2*1.7);
  x=pow(max(x,0.),vec3(1./2.2));
  float g=h21(gl_FragCoord.xy+uSeed*vec2(17.3,31.7))-.5,g2=h21(floor(gl_FragCoord.xy*.5)+uSeed*vec2(7.1,3.9))-.5;x+=(g*.7+g2*.5)*uGrain*(1.-.55*lum(x));
  x*=uFade;o=vec4(x+(h21(gl_FragCoord.yx+uSeed)-.5)/255.,1.);}'''

class Eng:
    def __init__(s, W, H, scale=1.):
        s.W, s.H = int(W * scale) // 2 * 2, int(H * scale) // 2 * 2; s.asp = s.W / s.H; s.c = c = moderngl.create_context(standalone=True, require=450, **({'backend': 'egl'} if os.name == 'posix' else {})); s.P = {}; s.va = {}; s.tcache = {}
        s.scene_t = s.tex(None, (s.W, s.H), 4, 'f2'); s.depth = c.depth_texture((s.W, s.H)); s.scene = c.framebuffer([s.scene_t], s.depth)
        s.copy = s.tex(None, (s.W, s.H), 4, 'f2', mip=True); s.copyf = c.framebuffer([s.copy]); s.acc = s.tex(None, (s.W, s.H), 4, 'f4'); s.accf = c.framebuffer([s.acc]); s.out_t = c.texture((s.W, s.H), 4, dtype='f1'); s.outf = c.framebuffer([s.out_t])
        s.b = []; w, h = s.W, s.H
        for _ in range(7): w, h = max(2, w // 2), max(2, h // 2); a, b = s.tex(None, (w, h), 3, 'f2'), s.tex(None, (w, h), 3, 'f2'); s.b.append((a, c.framebuffer([a]), b, c.framebuffer([b]), (w, h)))
        w, h = s.W // 2, s.H // 2; s.ray = s.tex(None, (w, h), 3, 'f2'); s.rayf = c.framebuffer([s.ray]); s.ray2 = s.tex(None, (w, h), 3, 'f2'); s.ray2f = c.framebuffer([s.ray2])
        s.noise = s.tex(noise(512), (512, 512), 4, 'f1', mip=True, rep=True)
        s.prog('ice', ICE_VS, ICE_FS); s.prog('icez', ICE_VS, '#version 450\nvoid main(){}'); s.prog('tig', TIG_VS, TIG_FS); s.prog('iris', IRIS_VS, IRIS_FS)
        for n, f in (('blit', BLIT), ('down', DOWN), ('up', UP), ('rays', RAYS), ('final', FINAL)): s.prog(n, FULL, f)
        s.env = None; s.camu = {}; s.jit = (0, 0)
    # -- plumbing
    def tex(s, data, size, ch=4, dt='f1', mip=False, rep=False):
        t = s.c.texture(size, ch, None if data is None else np.ascontiguousarray(data).tobytes(), dtype=dt); t.repeat_x = t.repeat_y = rep
        if mip: t.build_mipmaps(); t.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
        else: t.filter = (moderngl.LINEAR, moderngl.LINEAR)
        return t
    def prog(s, n, vs, fs): s.P[n] = s.c.program(vertex_shader=vs, fragment_shader=fs); return s.P[n]
    def setu(s, p, **u):
        for k, v in u.items():
            if k in p:
                if isinstance(v, np.ndarray) and v.shape == (4, 4): p[k].write(v.T.astype('f4').tobytes())
                elif isinstance(v, (list, tuple, np.ndarray)): p[k].value = tuple(float(x) for x in v)
                else: p[k].value = v
    def bind(s, p, **t):
        for i, (k, v) in enumerate(t.items()):
            if k in p: v.use(i); p[k].value = i
    def full(s, name, fbo, tex={}, **u):
        p = s.P[name]
        if name not in s.va: s.va[name] = s.c.vertex_array(p, [])
        fbo.use(); s.c.disable(moderngl.DEPTH_TEST); s.bind(p, **tex); s.setu(p, **u); s.va[name].render(moderngl.TRIANGLES, 3)
    def image(s, path, key=None, mip=True):
        """picture from disk as a texture (kept until another one takes the key)"""
        key = key or path
        if key in s.tcache and s.tcache[key][0] == path: return s.tcache[key][1]
        im = cv2.imread(path, cv2.IMREAD_UNCHANGED); assert im is not None, path
        if im.ndim == 2: im = np.repeat(im[..., None], 3, 2)
        im = cv2.cvtColor(im, cv2.COLOR_BGRA2RGBA if im.shape[2] == 4 else cv2.COLOR_BGR2RGBA); im = np.flipud(im)
        old = s.tcache.get(key)
        if old and old[1].size == (im.shape[1], im.shape[0]): t = old[1]; t.write(np.ascontiguousarray(im).tobytes()); mip and t.build_mipmaps()
        else:
            if old: old[1].release()
            t = s.tex(im, (im.shape[1], im.shape[0]), 4, 'f1', mip=mip)
        s.tcache[key] = (path, t); return t
    # -- camera, frame
    def cam(s, eye, tgt, fovy, roll=0., shake=(0, 0)):
        """fovy: vertical field of view in radians"""
        P = persp(fovy, s.asp); P[0, 2] += (s.jit[0] * 2) / s.W + shake[0]; P[1, 2] += (s.jit[1] * 2) / s.H + shake[1]
        s.V = look(eye, tgt, roll); s.VP = P @ s.V; s.eye = np.asarray(eye, float); s.camu = dict(uVP=s.VP, uCam=s.eye); return s.VP
    def project(s, p): v = s.VP @ np.array([*p, 1.]); return v[:2] / v[3] * .5 + .5
    def clear(s, col=(0, 0, 0)): s.scene.use(); s.c.disable(moderngl.BLEND); s.scene.clear(*col, 1., depth=1.)
    def grab(s): s.full('blit', s.copyf, dict(uT=s.scene_t), uK=1.); s.copy.build_mipmaps(max_level=7)
    def begin(s): s.accf.clear()
    def add(s, w):
        s.c.enable(moderngl.BLEND); s.c.blend_func = moderngl.ONE, moderngl.ONE; s.full('blit', s.accf, dict(uT=s.scene_t), uK=w); s.c.disable(moderngl.BLEND)
    def finish(s, knee=.85, rays=None, raylen=.55, seed=0, spread=(1., .9, .8, .75, .7, .65), **u):
        w, h = s.W, s.H; src = s.acc
        for i, (a, af, b, bf, sz) in enumerate(s.b): s.full('down', af, dict(uT=src), uP=(1 / w, 1 / h), uKnee=knee if i == 0 else -1.); src = a; w, h = sz
        up = s.b[-1][0]
        for i in range(5, -1, -1): a, af, b, bf, sz = s.b[i]; s.full('up', bf, dict(uT=up, uB=a), uP=(1 / s.b[i + 1][4][0], 1 / s.b[i + 1][4][1]), uW=spread[i]); up = b
        if rays is not None: s.full('rays', s.rayf, dict(uT=s.b[0][0]), uC=tuple(rays), uLen=raylen, uJ=float(seed)); s.full('rays', s.ray2f, dict(uT=s.ray), uC=tuple(rays), uLen=raylen * .12, uJ=float(seed) + 3.)
        elif u.get('uRays'): u['uRays'] = 0.
        s.full('final', s.outf, dict(uT=s.acc, uB=up, uR=s.ray2, uNoise=s.noise), uRes=(s.W, s.H), uSeed=float(seed % 977), **u)
        return np.flipud(np.frombuffer(s.outf.read(components=3), 'u1').reshape(s.H, s.W, 3))
    # -- the tiger
    def load_tiger(s):
        if os.path.exists(D + 'tigc.npz'):
            z = np.load(D + 'tigc.npz'); s._tig(z['v'], z['t'], z['w']); return
        z = np.load(D + 'tiger.npz'); V, T, E = z['V'], z['T'], z['D']; n = np.zeros_like(V); f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
        for k in range(3): np.add.at(n, T[:, k], f)
        n /= np.linalg.norm(n, axis=1)[:, None] + 1e-9
        if n[E > 25][:, 2].mean() < 0: n = -n                       # front faces look at the viewer (+z)
        # whiskers and lids as tubes in drawing space
        tubes = []
        def tube(pts, rad):
            pts = np.array(pts, float); m = len(pts); t = np.gradient(pts, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; u = np.cross(t, [0, 0, 1.]); u /= np.linalg.norm(u, axis=1)[:, None]; w = np.cross(t, u); K = 10; ang = np.linspace(0, 2 * np.pi, K, endpoint=False)
            N_ = u[:, None] * np.cos(ang)[None, :, None] + w[:, None] * np.sin(ang)[None, :, None]; P_ = pts[:, None] + N_ * np.array(rad)[:, None, None]; tr = []
            for i in range(m - 1):
                for j in range(K): a_, b_, c_, d_ = (i, j), (i, (j + 1) % K), (i + 1, j), (i + 1, (j + 1) % K); tr += [a_, c_, b_, b_, c_, d_]
            for i, j in tr: tubes.append([*P_[i, j], *N_[i, j], 9.])
        def res(pts, k):
            pts = np.array(pts, float); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]; q = np.linspace(0, l[-1], k); r = np.stack([np.interp(q, l, pts[:, i]) for i in range(pts.shape[1])], 1)
            for _ in range(3): r[1:-1] = (r[:-2] + 2 * r[1:-1] + r[2:]) / 4
            return r
        for w in WHISK: p = res(w, 26); k = np.linspace(0, 1, 26); z_ = 700 - 430 * k + 120 * np.sin(k * 3); tube(np.c_[p, z_], 9.5 * (1 - .72 * k))
        for x, y, r, sd in EYES: k = np.linspace(-1.75, 1.75, 15); tube(np.c_[x + k * r, y - (.56 - .42 * k * sd) * r - 6 * (1 - abs(k) / 1.75), np.full(15, 424.)], 13.5 * (1 - .32 * (k / 1.75) ** 2))
        v, t, w = np.c_[V, n, E].astype('f4'), T.astype('i4'), np.array(tubes, 'f4'); np.savez(D + 'tigc.npz', v=v, t=t, w=w); s._tig(v, t, w)
    def _tig(s, v, t, w):
        s.tig = s.c.vertex_array(s.P['tig'], [(s.c.buffer(v.tobytes()), '3f 3f 1f', 'a', 'b', 'c')], s.c.buffer(t.tobytes())); s.tub = s.c.vertex_array(s.P['tig'], [(s.c.buffer(w.tobytes()), '3f 3f 1f', 'a', 'b', 'c')])
        a = np.linspace(0, 2 * np.pi, 97); d = np.concatenate([[[0, 0]], np.c_[np.cos(a), np.sin(a)]]).astype('f4'); s.iris = s.c.vertex_array(s.P['iris'], [(s.c.buffer(d.tobytes()), '2f', 'a')])
    def tiger(s, pose, eyes=1., gaze=(0, 0), pup=.34, ink=0., **u):
        """pose: uJaw, uSnarl, uBrow, uNod, uPunch, uFlat, uTg, uTq, uTs"""
        p = s.P['tig']; e = [deform((x, y, 560.), pose) for x, y, r, sd in EYES]
        s.scene.use(); s.c.enable(moderngl.DEPTH_TEST); s.bind(p, uEnv=s.env, uNoise=s.noise); s.setu(p, **s.camu, **pose, uE0=e[0], uE1=e[1], uInk=ink, uEcho=0., **u); s.tig.render(); s.tub.render()
        if eyes > 0:
            p = s.P['iris']; s.bind(p, uNoise=s.noise)
            for x, y, r, sd in EYES: s.setu(p, uVP=s.VP, **pose, uC=(x, y, 408.), uR=r * 1.1, uSide=float(sd), uGlow=eyes, uGaze=gaze, uPup=pup, uInk=ink); s.iris.render(moderngl.TRIANGLE_FAN)
        return e

EYES = [(866, 881, 47, 1), (1468, 879, 54, -1)]
WHISK = [[[890,1125],[700,1060],[560,1022],[390,990],[200,935]],[[905,1178],[650,1180],[400,1178],[145,1175]],[[945,1218],[800,1245],[650,1275],[520,1297],[300,1340]],[[1400,1140],[1600,1090],[1760,1052],[1960,1012],[2130,987]],[[1445,1182],[1650,1168],[1800,1146],[1950,1132],[2100,1132],[2215,1146]],[[1385,1228],[1600,1238],[1790,1255],[1900,1270],[2000,1305],[2120,1355]]]
def rotv(q, v): q = np.asarray(q, float); v = np.asarray(v, float); return v + 2 * np.cross(q[:3], np.cross(q[:3], v) + q[3] * v)
def deform(a, pose):
    """where a point of the drawing is in the world (enough of the shader's version for lights)"""
    fl = pose.get('uFlat', 1.); x, y, z = a; p = np.array([(x - 1145) / 1000, -(z - 200 * fl) * fl / 1000 - .2 * fl, (1200 - y - pose.get('uNod', 0.) * .9) / 1000]); c = np.array([0, -.2, 0]); return np.asarray(pose.get('uTg', (0, 0, 0)), float) + c + rotv(pose.get('uTq', (0, 0, 0, 1)), (p - c) * pose.get('uTs', 1.))

def noise(n):
    """tileable: r,g soft clouds, b fine grain, a white noise"""
    r = np.random.RandomState(5)
    def fb(o, f0, g=.55):
        out = np.zeros((n, n)); a = 1.; tot = 0
        for k in range(o):
            f = f0 * 2 ** k
            if f > n // 2: break
            q = r.rand(f, f); q = np.pad(q, 2, mode='wrap'); big = cv2.resize(q, ((f + 4) * (n // f),) * 2, interpolation=cv2.INTER_CUBIC); m = 2 * (n // f); out += a * big[m:m + n, m:m + n]; tot += a; a *= g
        out = (out - out.mean()) / out.std() * .17 + .5; return np.clip(out, 0, 1)
    return (np.stack([fb(7, 4), fb(7, 4), fb(4, 32), r.rand(n, n)], -1) * 255).astype('u1')

def make_env(e, back=6., top=10., side=8., ember=2.5, amb=1., size=(1024, 512), backc=(.55, .82, 1.), cards=()):
    """Light around the scene: a cold glow behind, soft boxes in front, a little fire from below."""
    import hashlib; key = D + 'cache/env_' + hashlib.md5(repr((back, top, side, ember, amb, size, backc, cards, 2)).encode()).hexdigest()[:12] + '.npz'
    if os.path.exists(key):
        L = np.load(key); return env_tex(e, [L[f'l{i}'] for i in range(9)], size)
    w, h = size; u = (np.arange(w) + .5) / w; v = (np.arange(h) + .5) / h; az = (u - .5) * 2 * np.pi; el = (v - .5) * np.pi; AZ, EL = np.meshgrid(az, el)   # az 0 = towards the camera (-y)
    d = np.stack([np.cos(EL) * np.sin(AZ), -np.cos(EL) * np.cos(AZ), np.sin(EL)], -1); I = np.zeros((h, w, 3))
    I += amb * (np.array([.010, .020, .034]) + np.array([.020, .042, .068]) * np.exp(-(EL / .5) ** 2)[..., None] + np.array([.012, .024, .036]) * np.clip(d[..., 2:3], 0, 1))
    def box(ca, ce, wa, we, col, soft=.05):
        a = (AZ - ca + np.pi) % (2 * np.pi) - np.pi; m = 1 / (1 + np.exp((np.abs(a) - wa) / soft)) / (1 + np.exp((np.abs(EL - ce) - we) / soft)); return m[..., None] * np.array(col)
    b = np.arccos(np.clip(d @ np.array([0, 1., .05]) / np.linalg.norm([0, 1, .05]), -1, 1)); I += back * (np.exp(-(b / .55) ** 2) + .25 * np.exp(-(b / 1.1) ** 2))[..., None] * np.array(backc)
    I += top * box(0., 1.05, .5, .05, (.80, .94, 1)); I += side * (box(-1.15, .15, .035, .5, (.72, .9, 1), .02) + box(1.22, .1, .028, .55, (.85, .95, 1), .02) + .5 * box(2.35, .25, .06, .4, (.5, .8, 1)) + .5 * box(-2.3, .3, .06, .4, (.5, .8, 1)))
    I += ember * box(.25, -.75, .35, .12, (1, .22, .04), .08)
    for ca, ce, wa, we, col in cards: I += box(ca, ce, wa, we, col)
    r = np.random.RandomState(3)
    for _ in range(46): I += box(r.uniform(-3.1, 3.1), r.uniform(-.5, 1.2), .012, .012, np.array([.8, .93, 1]) * r.uniform(4, 22), .006)
    I = np.minimum(I, 40).astype(np.float32); L = [I]                 # smooth levels, not the boxy ones the driver makes
    for l in range(1, 9):
        ww, hh = max(1, w >> l), max(1, h >> l); k = 2 ** l * .75; f = 1 if l < 3 else 2 ** (l - 2); J = I if f == 1 else cv2.resize(I, (w // f, h // f), interpolation=cv2.INTER_AREA); kk = k / f; pad = min(J.shape[1] // 2, int(kk * 4) + 2)
        x = np.concatenate([J[:, -pad:], J, J[:, :pad]], 1); x = cv2.GaussianBlur(x, (0, 0), kk, borderType=cv2.BORDER_REPLICATE)[:, pad:-pad]; L.append(cv2.resize(x, (ww, hh), interpolation=cv2.INTER_AREA))
    L = [l.astype('f2') for l in L]; os.makedirs(D + 'cache', exist_ok=True); np.savez(key, **{f'l{i}': l for i, l in enumerate(L)}); return env_tex(e, L, size)
def env_tex(e, L, size):
    t = e.c.texture(size, 3, L[0].tobytes(), dtype='f2'); t.build_mipmaps(max_level=8); t.repeat_x = True; t.repeat_y = False; t.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
    for i, l in enumerate(L[1:], 1): t.write(l.tobytes(), level=i)
    return t
