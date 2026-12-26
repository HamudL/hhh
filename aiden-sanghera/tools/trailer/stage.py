"""Things that stand in front of the camera besides ice: the screen with the site on it, the glowing finger, lettering, depth of field."""
from eng import *
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt as edt

SLAB_VS = COMMON + '''in vec3 a;in vec3 b;in float c;uniform mat4 uVP;uniform vec3 uT;uniform vec4 uQ;out vec3 lp,wp,wn;flat out int part;void main(){lp=a;wp=uT+rot(uQ,a);wn=rot(uQ,b);part=int(c+.5);gl_Position=uVP*vec4(wp,1.);}'''
SLAB_FS = COMMON + ENVF + '''in vec3 lp,wp,wn;flat in int part;out vec4 o;uniform sampler2D uS,uS2;uniform vec3 uCam;uniform vec2 uScr;uniform float uRad,uGain=1.,uMix=0.,uEnvK=1.,uFrost=0.,uCrk=0.,uGlass=1.,uOn=1.,uFade=0.;uniform vec4 uHeat=vec4(0),uUV=vec4(0,0,1,1),uBox=vec4(0);uniform vec3 uFrame=vec3(.50,.53,.58);
float rr(vec2 p,vec2 h,float r){vec2 q=abs(p)-h+r;return length(max(q,0.))+min(max(q.x,q.y),0.)-r;}
void main(){vec3 V=normalize(uCam-wp),N=normalize(wn);float nv=max(dot(N,V),0.001);vec3 R=reflect(-V,N);
  if(part==0){
    float d=rr(lp.xz,uScr,uRad),px=length(fwidth(lp.xz));float in_=smoothstep(px,-px,d);
    vec2 u=lp.xz/uScr*.5+.5;u=uUV.xy+u*uUV.zw;
    vec3 s=texture(uS,u).rgb;if(uBox.z>0.){vec2 b=(u-uBox.xy)/(uBox.zw-uBox.xy);if(b.x>0.&&b.y>0.&&b.x<1.&&b.y<1.)s=texture(uS2,b).rgb;}else if(uMix>0.)s=mix(s,texture(uS2,u).rgb,uMix);
    vec3 c=paper(s)*uGain*uOn*in_;
    c*=mix(1.,pow(nv,.25),.55);                                                      // a screen gets darker from the side
    float F=.04+.96*pow(1.-nv,5.);
    float sm=smoothstep(.45,.75,n3(vec3(lp.xz*.8,.2)))*.5+.1;
    c+=env(R,sm*2.)*F*uEnvK*uGlass*.9;
    // frost creeping in from the rim
    float fr=smoothstep(.0,1.,uFrost*1.35-(-d/min(uScr.x,uScr.y))*1.1+(n3(vec3(lp.xz*1.6,.7))-.5)*1.3)*smoothstep(.38,.62,n3(vec3(lp.xz*5.,.4))+uFrost*.12);
    c=mix(c,vec3(.75,.9,1.)*(env(N,6.)*2.2+.05)*uEnvK,fr*.8);
    if(uHeat.w>0.){vec3 L=uHeat.xyz-wp;float d2=dot(L,L);vec3 H=normalize(normalize(L)+V);float nl=max(dot(N,normalize(L)),0.);c+=vec3(1.,.24,.05)*uHeat.w*(pow(max(dot(N,H),0.),900.)*1.6+pow(max(dot(N,H),0.),60.)*.10+.018*nl/(.02+d2)*(.15+fr*3.));}
    o=vec4(c*(1.-uFade),1.);return;}
  vec3 f0=part==1?uFrame:vec3(.03);float rough=part==1?1.9:.8;vec3 F=f0+(1.-f0)*pow(1.-nv,5.);
  vec3 c=(env(R,rough)*.7+env(R,rough+2.)*.5)*F*uEnvK;
  if(uHeat.w>0.){vec3 L=uHeat.xyz-wp;float d2=dot(L,L);vec3 H=normalize(normalize(L)+V);c+=vec3(1.,.24,.05)*uHeat.w*F*(pow(max(dot(N,H),0.),90.)*1.2/(.1+d2));}
  o=vec4(c*(1.-uFade),1.);}'''
SPR_VS = COMMON + '''in vec2 a;uniform mat4 uVP;uniform vec3 uP,uRi,uUp;uniform float uR,uA=0.,uPull=0.;uniform vec3 uCam;out vec2 u;void main(){u=a;float c=cos(uA),s=sin(uA);vec2 q=mat2(c,-s,s,c)*a;vec3 p=uP+(uRi*q.x+uUp*q.y)*uR;p+=normalize(uCam-uP)*uPull;gl_Position=uVP*vec4(p,1.);}'''
SPR_FS = COMMON + '''in vec2 u;out vec4 o;uniform vec3 uC=vec3(1.,.28,.06);uniform float uI=1.,uCore=.06,uStar=0.,uAng=.1,uHalo=1.;uniform int uMode=0;
void main(){float r=length(u);if(r>1.)discard;float w=(1.-r);w*=w;vec3 c;
  if(uMode==0){float k=smoothstep(uCore,uCore*.55,r);c=mix(uC,vec3(1.,.80,.52),k*.9)*(k*9.+uHalo*(.030/(r*r+.012)+.35*exp(-r*7.)))*w;}
  else{c=vec3(0);for(int i=0;i<4;i++){float an=uAng+float(i)*PI/4.;vec2 k=vec2(cos(an),sin(an));float x=abs(dot(u,k)),y=dot(u,vec2(-k.y,k.x));bool mj=i%2==0;float L=mj?.26:.12,g=.0035+x*.013;
      float ln=exp(-y*y*52000.)+.6*exp(-pow((abs(y)-g*2.),2.)*56000.)+.05*exp(-y*y*1500.);float f=ln*exp(-x/L)*(mj?1.:.55);vec3 q=.55+.45*cos(x*vec3(58.,66.,80.));c+=f*q*vec3(1.,.86,.68);}
    c+=uC*(3.*exp(-r*r*1100.)+.7*exp(-r*30.)+.07*exp(-r*7.));c*=w*w*2.2;}
  o=vec4(c*uI,0.);}'''
TXT_VS = COMMON + '''in vec3 a;in vec4 b;in vec2 c;uniform mat4 uVP;out vec2 uv;out float yr,al,gl;void main(){uv=b.xy;yr=b.z;al=b.w;gl=c.x;gl_Position=uVP*vec4(a,1.);}'''
TXT_FS = COMMON + '''in vec2 uv;in float yr,al,gl;out vec4 o;uniform sampler2D uA,uNoise;uniform vec2 uGrid;uniform vec3 uC=vec3(.914,.922,.902);uniform float uK=1.,uSoft=0.,uGrain=.12,uFlat=0.;
float g(float row){vec2 c=(vec2(floor(uv.x),row)+vec2(clamp(fract(uv.x),.004,.996),clamp(uv.y,.004,.996)))/uGrid;return texture(uA,c).r;}
void main(){if(al<=0.)discard;float y=clamp(yr,0.,uGrid.y-1.),r=floor(y);float d=mix(g(r),g(min(r+1.,uGrid.y-1.)),y-r)-.5;float w=max(fwidth(d)*.75,.002)+uSoft;
  float a=smoothstep(-w,w,d)*al;if(a<.01)discard;float n=texture(uNoise,uv*vec2(.31,.29)).b,n2=texture(uNoise,uv*.11).r;
  vec3 c=paper(uC*(1.-uGrain*(1.-n)-uGrain*.7*(1.-n2)))*uK;c+=vec3(.7,.9,1.)*gl*(.5+2.*smoothstep(.10,.0,d));o=vec4(c*a,a);}'''
DOF_FS = COMMON + '''in vec2 v;out vec4 o;uniform sampler2D uT,uZ;uniform vec2 uP;uniform float uN,uF,uFocus,uAp,uMax;
float lz(vec2 u){float d=texture(uZ,u).r*2.-1.;return 2.*uN*uF/(uF+uN-d*(uF-uN));}
float coc(float z){return clamp(uAp*abs(1./uFocus-1./z),0.,1.)*uMax;}
void main(){float z=lz(v),cs=coc(z);vec3 col=min(texture(uT,v).rgb,30.);float tot=1.,r=.9,big=cs;float a=h21(gl_FragCoord.xy)*6.28;
  for(int i=0;i<110;i++){if(r>uMax)break;a+=2.39996;vec2 u=v+vec2(cos(a),sin(a))*r*uP;vec3 s=min(texture(uT,u).rgb,30.);float sz=lz(u),sc=coc(sz);if(sz>z)sc=clamp(sc,0.,cs*2.);float m=smoothstep(r-.7,r+.7,sc);col+=mix(col/tot,s,m);tot+=1.;big=max(big,sc*m);r+=1.05/r;}
  o=vec4(col/tot,clamp(big/1.6,0.,1.));}'''
DMIX_FS = COMMON + '''in vec2 v;out vec4 o;uniform sampler2D uT,uB;void main(){vec4 b=texture(uB,v);o=vec4(mix(texture(uT,v).rgb,b.rgb,smoothstep(.15,1.,b.a)),1.);}'''

def setup(e):
    if 'slab' in e.P: return
    e.prog('slab', SLAB_VS, SLAB_FS); e.prog('spr', SPR_VS, SPR_FS); e.prog('txt', TXT_VS, TXT_FS); e.prog('dof', FULL, DOF_FS); e.prog('dmix', FULL, DMIX_FS)
    q = e.c.buffer(np.array([[-1, -1], [1, -1], [-1, 1], [1, 1]], 'f4').tobytes()); e.sva = e.c.vertex_array(e.P['spr'], [(q, '2f', 'a')]); e.tvb = e.c.buffer(reserve=6 * 400 * 36); e.tva = e.c.vertex_array(e.P['txt'], [(e.tvb, '3f 4f 2f', 'a', 'b', 'c')])
    w, h = e.W // 2, e.H // 2; e.dof_t = e.tex(None, (w, h), 4, 'f2'); e.dof_f = e.c.framebuffer([e.dof_t]); e.dm_t = e.tex(None, (e.W, e.H), 4, 'f2'); e.dm_f = e.c.framebuffer([e.dm_t]); e.depth.compare_func = ''; e.depth.filter = (moderngl.NEAREST,) * 2

def dof(e, focus, ap, mx=.012):
    """focus: distance in the scene, ap: how much things away from it blur, mx: biggest blur as part of the picture height. Result replaces the collected light."""
    R = max(2., mx * e.H / 2); e.full('dof', e.dof_f, dict(uT=e.acc, uZ=e.depth), uP=(2 / e.W, 2 / e.H), uN=.05, uF=80., uFocus=focus, uAp=ap, uMax=R); e.full('dmix', e.dm_f, dict(uT=e.acc, uB=e.dof_t)); e.full('blit', e.accf, dict(uT=e.dm_t), uK=1.)

def slab_mesh(w, h, r, th, bev, n=16, m=7):
    """rounded box standing upright, front towards -y. w,h,th full sizes"""
    c = []; hw, hh = w / 2, h / 2
    for cx, cz, a0 in ((hw - r, hh - r, 0), (-hw + r, hh - r, 90), (-hw + r, -hh + r, 180), (hw - r, -hh + r, 270)):
        for i in range(n + 1): a = math.radians(a0 + 90 * i / n); c.append((cx, cz, math.cos(a), math.sin(a)))
    c = np.array(c); K = len(c); rings = []
    for s, y0 in ((-1, -th / 2 + bev), (1, th / 2 - bev)):
        for j in range(m + 1): t = (j / m if s < 0 else 1 - j / m) * math.pi / 2; rings.append((bev * (1 - math.sin(t)), y0 + s * bev * math.cos(t), math.sin(t), s * math.cos(t)))
    P, N = [], []
    for ins, y, nr, ny in rings: rr = r - ins; P.append(np.stack([c[:, 0] + c[:, 2] * rr, np.full(K, y), c[:, 1] + c[:, 3] * rr], 1)); N.append(np.stack([c[:, 2] * nr, np.full(K, ny), c[:, 3] * nr], 1))
    V = []
    def tri(a, b, d, part): V.extend([[*p, *q, part] for p, q in (a, b, d)])
    for j in range(len(rings) - 1):
        for i in range(K): k = (i + 1) % K; A, B_, C, D_ = ((P[j][i], N[j][i]), (P[j][k], N[j][k]), (P[j + 1][i], N[j + 1][i]), (P[j + 1][k], N[j + 1][k])); tri(A, C, B_, 1); tri(B_, C, D_, 1)
    for ring, ny, part in ((0, -1, 0), (len(rings) - 1, 1, 2)):
        o = np.array([0, P[ring][0][1], 0]); nn = np.array([0, ny, 0])
        for i in range(K): tri((o, nn), (P[ring][i], nn), (P[ring][(i + 1) % K], nn), part)
    return np.array(V, 'f4')

class Slab:
    """The screen the site runs on. phone: 390 x 844, desktop: 1280 x 720 css pixels. Units: css pixels * U."""
    def __init__(s, e, kind='p'):
        setup(e); s.e = e; s.kind = kind; p = kind == 'p'; s.cw, s.ch = (390, 844) if p else (1280, 720); s.U = 1 / 420 if p else 1 / 560; s.w, s.h = s.cw * s.U, s.ch * s.U; b = .021 if p else .030; s.rad = .098 if p else .030; s.th = .068 if p else .050
        v = slab_mesh(s.w + 2 * b + .02, s.h + 2 * b + .02, s.rad + b + .01, s.th, .024 if p else .018); s.parts = [e.c.vertex_array(e.P['slab'], [(e.c.buffer(v.tobytes()), '3f 3f 1f', 'a', 'b', 'c')])]
        if p:
            for x, z, l in ((1, .42, .24), (-1, .52, .13), (-1, .33, .13)): q = slab_mesh(.022, l, .010, .030, .009, 6, 4); q[:, 0] += x * (s.w / 2 + b + .012); q[:, 2] += z; q[:, 6] = 1; s.parts.append(e.c.vertex_array(e.P['slab'], [(e.c.buffer(q.tobytes()), '3f 3f 1f', 'a', 'b', 'c')]))
        s.t = np.zeros(3); s.q = np.array([0, 0, 0, 1.]); s.edge = (s.w / 2 + b + .01, s.h / 2 + b + .01)
    def place(s, t, q): s.t, s.q = np.asarray(t, float), np.asarray(q, float)
    def local(s, x, y, lift=0.):
        """css position (0..1 across, 0..1 down) -> point in the world, lift units in front of the glass"""
        return s.t + rotv(s.q, [(x - .5) * s.w, -s.th / 2 - lift, (.5 - y) * s.h])
    def dir(s, v): return rotv(s.q, v)
    def draw(s, tex, tex2=None, **u):
        e = s.e; p = e.P['slab']; e.scene.use(); e.c.enable(moderngl.DEPTH_TEST); e.bind(p, uS=tex, uS2=tex2 or tex, uEnv=e.env, uNoise=e.noise); e.setu(p, **e.camu, uT=s.t, uQ=s.q, uScr=(s.w / 2, s.h / 2), uRad=s.rad, **u)
        for v in s.parts: v.render(moderngl.TRIANGLES)

def sprite(e, P, r, I=1., col=(1., .28, .06), mode=0, test=True, core=.06, ang=.1, rot_=0., pull=0., halo=1.):
    p = e.P['spr']; c = e.c; e.scene.use(); c.enable(moderngl.BLEND); (c.enable if test else c.disable)(moderngl.DEPTH_TEST); e.scene.depth_mask = False; c.blend_func = moderngl.ONE, moderngl.ONE
    e.setu(p, uVP=e.VP, uCam=e.eye, uP=P, uRi=e.V[0, :3], uUp=e.V[1, :3], uR=r, uI=I, uC=col, uMode=mode, uCore=core, uAng=ang, uA=rot_, uPull=pull, uHalo=halo); e.sva.render(moderngl.TRIANGLE_STRIP); e.scene.depth_mask = True; c.disable(moderngl.BLEND)

# ------------------------------------------------------------------ lettering
class Font:
    """Signed distance pictures of every letter in every melting state."""
    def __init__(s, e, kind, chars, cell=160, steps=None):
        setup(e); s.e = e; s.chars = chars; s.steps = steps or (YEARS if kind == 'cc' else [700]); cw = cell; f = D + f'cache/sdf_{kind}_{cell}_{len(chars)}_{sum(map(ord, chars))}_{len(s.steps)}.npz'
        if os.path.exists(f): z = np.load(f); A, s.adv = z['a'], z['adv']
        else:
            Q = 4; big = cw * Q; A = np.zeros((cw * len(s.steps), cw * len(chars)), 'u1'); s.adv = np.zeros((len(s.steps), len(chars))); size = int(big * .60)
            for j, y in enumerate(s.steps):
                ft = ImageFont.truetype(font_file(kind, y), size)
                for i, ch in enumerate(chars):
                    im = Image.new('L', (big, big)); a = ft.getlength(ch); s.adv[j, i] = a / size; ImageDraw.Draw(im).text((big / 2 - a / 2, big * .74), ch, 255, font=ft, anchor='ls'); m = np.asarray(im) > 127
                    d = (edt(m) - edt(~m)) / Q; d = d[Q // 2::Q, Q // 2::Q]; A[j * cw:(j + 1) * cw, i * cw:(i + 1) * cw] = np.clip(d / 26 * 127 + 127.5, 0, 255)
            np.savez(f, a=A, adv=s.adv)
        s.tex = e.tex(A, (A.shape[1], A.shape[0]), 1, 'f1', mip=False); s.grid = (len(chars), len(s.steps))
    def layout(s, text, size, x=0., align=.5, track=0., step=0):
        """list of (index, x centre) for a line whose capital letters come from a font of the given size"""
        w = [s.adv[step, s.chars.index(c)] if c != ' ' else .32 for c in text]; tot = sum(w) + track * (len(text) - 1); p = x - tot * size * align; out = []
        for c, a in zip(text, w):
            if c != ' ': out.append((s.chars.index(c), p + a * size / 2))
            p += (a + track) * size
        return out, tot * size
    def width(s, text, track=0., step=0): return s.layout(text, 1., track=track, step=step)[1]
    def draw(s, L, VP=None, test=True, **u):
        """L: list of dicts: i (letter), o (origin on the baseline, 3), X, Y (axes for one font size), yr (0..steps-1), al, gl"""
        e = s.e; V = []; k = 1 / .60
        for l in L:
            if l.get('al', 1) <= 0: continue
            o, X, Y = (np.asarray(l[q], float) for q in 'oXY'); c = []
            for u_, v_ in ((0, 0), (1, 0), (0, 1), (1, 1)): p = o + X * (u_ - .5) * k + Y * (v_ - .26) * k; c.append([*p, l['i'] + min(max(u_, .0001), .9999), 1 - v_, l.get('yr', 0.), l.get('al', 1.), l.get('gl', 0.), 0])
            V += [c[0], c[1], c[2], c[2], c[1], c[3]]
        if not V: return
        V = np.array(V, 'f4'); e.tvb.write(V.tobytes()); p = e.P['txt']; c = e.c; e.scene.use(); c.enable(moderngl.BLEND); (c.enable if test else c.disable)(moderngl.DEPTH_TEST); c.blend_func = moderngl.ONE, moderngl.ONE_MINUS_SRC_ALPHA; e.bind(p, uA=s.tex, uNoise=e.noise); e.setu(p, uVP=e.VP if VP is None else VP, uGrid=s.grid, **u); e.tva.render(moderngl.TRIANGLES, len(V)); c.disable(moderngl.BLEND)
def ortho(e):
    """flat picture coordinates: x 0..aspect to the right, y 0..1 upwards"""
    m = np.eye(4); m[0, 0] = 2 / e.asp; m[0, 3] = -1; m[1, 1] = 0; m[1, 2] = 2; m[1, 3] = -1; m[2, 2] = 0; return m
