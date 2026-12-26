"""The 3D shots of the trailer."""
from eng import *
from scipy.spatial import Voronoi
B = 60 / 70                                             # one beat
HITS = [(0, 1.), (1, .55), (2.5, .5), (3, .62)]         # kick, snare, kick, snare inside every bar of the drop

BG = COMMON + '''in vec2 v;out vec4 o;uniform sampler2D uNoise;uniform vec2 uC,uRes;uniform float uT,uI=1.,uR=.55,uPale=0.,uStreak=.8,uCloud=1.;uniform vec3 uIn=vec3(.50,.84,1.),uMid=vec3(.045,.16,.29),uOut=vec3(.003,.008,.016),uSite=vec3(.6,.75,.82);
float fb(vec2 p){return texture(uNoise,p).r*.6+texture(uNoise,p*2.3+.3).g*.4;}
void main(){vec2 a=vec2(uRes.x/uRes.y,1.),p=(v-uC)*a;float r=length(p),an=atan(p.y,p.x);
  vec2 w=vec2(fb(p*.35+uT*.012),fb(p*.35+.5-uT*.01))-.5;float c=fb(p*.55+w*.5+vec2(0.,uT*.02));
  float st=texture(uNoise,vec2(an*.32,uT*.02+r*.03)).r;st=smoothstep(.42,.75,st);
  float d=r/uR+(c-.5)*1.5*uCloud;float k=exp(-d*d*1.1);
  vec3 col=mix(uOut,uMid,smoothstep(1.9,.4,d));col=mix(col,uIn,k*.85);col*=.75+.7*c;col+=uIn*st*uStreak*exp(-r/uR*.8)*.5;col*=uI;
  col=mix(col,paper(uSite*(.97+.06*texture(uNoise,gl_FragCoord.xy*.004).b)),uPale);o=vec4(col,1.);}'''
DUST_VS = COMMON + '''in vec3 a;in vec4 b;uniform mat4 uVP;uniform vec3 uCam;uniform float uH,uFocus=4.5,uAp=.012,uFov;out vec4 k;
void main(){vec4 c=uVP*vec4(a,1.);float d=max(c.w,.05),px=uH/(2.*tan(uFov*.5));float s=b.x*px/d,coc=abs(1.-uFocus/d)*uAp*px/uFocus*2.;float z=sqrt(s*s+coc*coc)+1.2;gl_Position=c;gl_PointSize=min(z,uH*.12);k=vec4(b.yzw,min(1.,(s*s+1.)/(z*z)*1.6)*smoothstep(.08,.5,d));}'''
DUST_FS = COMMON + '''in vec4 k;out vec4 o;void main(){vec2 p=gl_PointCoord*2.-1.;float r=length(p);if(r>1.)discard;float a=smoothstep(1.,.72,r)*(.55+.45*smoothstep(.3,.95,r));o=vec4(k.rgb*k.a*a,0.);}'''
PUFF_VS = COMMON + '''in vec2 a;uniform mat4 uVP;uniform vec3 uP,uRi,uUp;uniform float uS,uA;out vec2 u;void main(){u=a;float c=cos(uA),s=sin(uA);vec2 q=mat2(c,-s,s,c)*a;gl_Position=uVP*vec4(uP+(uRi*q.x+uUp*q.y)*uS,1.);}'''
PUFF_FS = COMMON + '''in vec2 u;out vec4 o;uniform sampler2D uNoise;uniform float uSd,uL,uK=1.;uniform vec3 uC=vec3(.8,.93,1.);void main(){float d=length(u);if(d>1.)discard;vec2 q=u*.16+uSd*vec2(3.7,1.9);vec2 w=texture(uNoise,q*.7+uL*.08).rg-.5;float n=texture(uNoise,q+w*.34).g*.6+texture(uNoise,q*2.7+w*.6).r*.4;float a=smoothstep(.36+uL*.28,.9,n+.42*(1.-d)-.1)*(1.-smoothstep(.35,1.,d));a*=smoothstep(0.,.15,uL)*pow(1.-uL,1.3)*uK;o=vec4(uC*a,a);}'''

def extra(e):
    if 'bg' in e.P: return
    e.prog('bg', FULL, BG); e.prog('dust', DUST_VS, DUST_FS); e.prog('puff', PUFF_VS, PUFF_FS); e.dvb = e.c.buffer(reserve=6000 * 28); e.dva = e.c.vertex_array(e.P['dust'], [(e.dvb, '3f 4f', 'a', 'b')])
    q = e.c.buffer(np.array([[-1, -1], [1, -1], [-1, 1], [1, 1]], 'f4').tobytes()); e.pva = e.c.vertex_array(e.P['puff'], [(q, '2f', 'a')])
def dust(e, pos, size, col, fov, focus=4.5, ap=.012):
    n = len(pos); d = np.concatenate([pos, size[:, None], col], 1).astype('f4'); e.dvb.write(d.tobytes()); p = e.P['dust']; e.setu(p, uVP=e.VP, uCam=e.eye, uH=float(e.H), uFocus=focus, uAp=ap, uFov=fov); e.scene.use(); c = e.c; c.enable(moderngl.DEPTH_TEST | moderngl.BLEND | moderngl.PROGRAM_POINT_SIZE); e.scene.depth_mask = False; c.blend_func = moderngl.ONE, moderngl.ONE; e.dva.render(moderngl.POINTS, n); e.scene.depth_mask = True; c.disable(moderngl.BLEND)
def puff(e, P, S, L, A, sd, k=1., col=(.8, .93, 1.)):
    p = e.P['puff']; e.bind(p, uNoise=e.noise); r, u = e.V[0, :3], e.V[1, :3]; e.scene.use(); c = e.c; c.enable(moderngl.DEPTH_TEST | moderngl.BLEND); e.scene.depth_mask = False; c.blend_func = moderngl.ONE, moderngl.ONE_MINUS_SRC_ALPHA
    for i in range(len(P)):
        if 0 < L[i] < 1: e.setu(p, uVP=e.VP, uP=P[i], uRi=r, uUp=u, uS=float(S[i]), uL=float(L[i]), uA=float(A[i]), uSd=float(sd[i]), uK=k, uC=col); e.pva.render(moderngl.TRIANGLE_STRIP)
    e.scene.depth_mask = True; c.disable(moderngl.BLEND)

def warp(u, base=.055, dec=.085, hits=((0, 3.9), (1, 1.35), (2.5, 1.3), (3, 4.6))):
    """slow motion that jumps ahead on every drum hit"""
    t = base * max(u, 0)
    for h, a in hits:
        x = u - h * B
        if x > 0: t += a * dec * (1 - math.exp(-x / dec)) + (.55 * (x ** 2) if h == 3 else 0)
    return t
def pulse(u, k=9., hits=HITS): return max((a * math.exp(-k * (u - h * B)) for h, a in hits if u >= h * B), default=0.)

class Burst:
    """He breaks out of the ice. u = seconds since the drop."""
    def __init__(s, e, wide=False):
        extra(e); s.e = e; s.wide = wide; r = np.random.default_rng(12); s.r = r; s.imp = np.array([0, -1.02, -.05])
        # the wall, cracked from the point of impact outwards
        n = 210; a = r.uniform(0, 2 * np.pi, n); R = 2.6 * r.random(n) ** .78 + .05; P = np.stack([np.cos(a) * R, np.sin(a) * R * .75 - .05], 1); P = P[(np.abs(P[:, 0]) < 2.5) & (np.abs(P[:, 1]) < 1.75)]
        M = np.concatenate([P, P * [-1, 1] + [5.2, 0], P * [-1, 1] - [5.2, 0], P * [1, -1] + [0, 3.7], P * [1, -1] - [0, 3.7]]); V = Voronoi(M); pr = []; cen = []
        for i in range(len(P)):
            reg = V.regions[V.point_region[i]]; poly = V.vertices[reg]; c = poly.mean(0); ang = np.argsort(np.arctan2(*(poly - c).T[::-1])); poly = poly[ang]; pl = []; th = r.uniform(.05, .13)
            for k in range(len(poly)):
                p, q = poly[k], poly[(k + 1) % len(poly)]; d = q - p
                if np.linalg.norm(d) < .012: continue
                m = np.array([d[1], -d[0]]) / np.linalg.norm(d); m3 = np.array([m[0], r.uniform(-.35, .35), m[1]]); m3 /= np.linalg.norm(m3); pl.append([*m3, m3 @ [p[0] - c[0], 0, p[1] - c[1]] - .0015])
            f = np.array([r.normal(0, .10), -1, r.normal(0, .10)]); f /= np.linalg.norm(f); pl.append([*f, th]); g = np.array([r.normal(0, .28), 1, r.normal(0, .28)]); g /= np.linalg.norm(g); pl.append([*g, th * r.uniform(.9, 1.7)])
            pl = sorted(pl[:-2], key=lambda x: x[3])[:15] + pl[-2:]; pr.append(solid(np.array(pl))); cen.append([c[0], -1.02, c[1]])
        s.nw = len(pr); s.c0 = np.array(cen); small = [rock(r, 1.7) for _ in range(14)] + [crystal(r, 1., .13) for _ in range(6)]; m = 330; pr += small
        s.B = Bodies(e, pr, list(range(s.nw)) + [s.nw + i % 20 for i in range(m)]); N = s.nw + m
        a = r.uniform(0, 6.283, m); R = 1.5 * r.random(m) ** .7; s.c0 = np.concatenate([s.c0, np.stack([np.cos(a) * R, r.uniform(-1.25, -.9, m), np.sin(a) * R * .9 - .05], 1)])
        s.size = np.concatenate([np.ones(s.nw), .035 + .17 * r.random(m) ** 3.2]); d = s.c0 - s.imp; rad = np.linalg.norm(d[:, [0, 2]], axis=1); o = d / (rad[:, None] + .12); near = np.exp(-(rad / .75) ** 2)
        sp = np.concatenate([r.uniform(.8, 1.25, s.nw), r.uniform(.8, 2.9, m)]); s.v = np.stack([o[:, 0] * (1.15 + 1.3 * near) * sp, -(1.15 + 4.1 * near) * sp * r.uniform(.6, 1.15, N), o[:, 2] * (1.15 + 1.3 * near) * sp + .25], 1) + r.normal(0, .16, (N, 3))
        ax = r.normal(size=(N, 3)); s.ax = ax / np.linalg.norm(ax, axis=1)[:, None]; s.w = r.uniform(.8, 4.2, N) * np.where(np.arange(N) < s.nw, .55, 1.7); s.q0 = np.tile([0, 0, 0, 1.], (N, 1)); s.q0[s.nw:] = quats(s.ax[s.nw:][::-1], r.uniform(0, 6, m)); s.misc = np.c_[r.random(N), np.r_[r.uniform(.0, .28, s.nw), r.uniform(0, .5, m)], np.zeros(N), np.ones(N)]
        k = 2600; a = r.uniform(0, 6.283, k); R = 2.4 * r.random(k) ** .6; s.dp = np.stack([np.cos(a) * R, r.uniform(-1.6, .1, k), np.sin(a) * R], 1); dd = s.dp - s.imp - [0, .7, 0]; dd /= np.linalg.norm(dd, axis=1)[:, None]; s.dv = dd * r.uniform(.4, 5.2, k)[:, None] ** 1.1; s.dv[:, 1] -= 1.2; s.ds = .0022 + .011 * r.random(k) ** 5; s.db = np.array([.75, .91, 1.]) * (r.random(k) ** 2 * 5 + .5)[:, None]
        s.pr = r.random((40, 6))
    def cam(s, u, end):
        """from the frozen picture, around him in slow motion, back to the front"""
        k = eio(clamp(u / 1.7), 2.2); back_ = eio(clamp((u - 1.75) / 1.45), 2.6); az = -.50 * k * (1 - back_) ; el = -.13 * k * (1 - back_); dist = lerp(lerp(5.6 if s.wide else 6.2, 3.75 if s.wide else 4.55, eout(u / .9, 2.4)), 6.2, back_); half = 12 / 58 if not s.wide else 36 * 9 / 16 / 2 / 50
        half = lerp(half, .262 if not s.wide else .245, eout(u / .5, 2) * (1 - back_)); t = np.array([.0, -.42, -.03]); eye = t + dist * np.array([math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)])
        if end is not None: q = eio(clamp((u - 2.35) / .95), 2.4); eye = lerp(eye, np.array(end['eye']), q); t = lerp(t, np.array(end['tgt']), q); half = lerp(half, end['half'], q)
        return eye, t, half, back_
    def draw(s, u, end=None, seed=0):
        e = s.e; tau = warp(u); p = pulse(u, 8.); eye, tgt, half, bk = s.cam(u, end); fov = 2 * math.atan(half); sh = (p * .012 * math.sin(u * 91 + 1) + pulse(u, 22.) * .02 * math.sin(u * 160), p * .010 * math.cos(u * 77) + pulse(u, 22.) * .016 * math.cos(u * 143)); fl = eio(clamp((u - 2.72) / .60), 2.); roll = .05 * math.sin(clamp(u / 2.6) * math.pi) * (1 if not s.wide else .7)
        e.cam(eye, tgt, fov, roll, sh)
        lunge = spring(u, 15, .42); jaw = lerp(.98, 1.36, spring(u - .02, 26, .5)); jaw = lerp(jaw + .03 * math.sin(u * 58) * math.exp(-u * .7), .97 + .24 * pulse(u - .0, 5.), ss(1.9, 2.9, u)) if end is not None else jaw
        pose = dict(uJaw=jaw, uSnarl=lerp(1.15, .5, ss(2.2, 3.2, u)), uBrow=1.05, uNod=60 * pulse(u - .03, 7.) * (u > .7), uPunch=.0, uFlat=1 - fl, uTg=(0, -.62 * lunge * (1 - ss(2.1, 3.1, u)), .02 * lunge), uTq=quat([1, 0, 0], .10 * lunge * (1 - ss(2., 3., u)) + .05 * math.sin(u * 3.1) * (1 - fl)), uTs=1., uLook=(0, 0))
        hc = e.project((0, .3, .05)); pale = eio(clamp((u - 2.45) / .75), 2.); I = .20 + .62 * pulse(u, 7.)
        e.clear(); e.full('bg', e.scene, dict(uNoise=e.noise), uC=tuple(hc), uRes=(e.W, e.H), uT=tau * 6 + 3., uI=lerp(I, .9, pale), uR=(.36 + .10 * p) if not s.wide else (.44 + .12 * p), uPale=pale, uSite=end['page'] if end else (.6, .75, .82)); e.scene.use()
        eyes = lerp(1.7 + 3.2 * pulse(u, 5.), 1., fl); e.tiger(pose, eyes=eyes, uEmber=(6. + 26 * pulse(u, 5.)) * (1 - fl), ink=fl, uEnvK=1. + 1.2 * pulse(u, 7.), uRim=1.1 * (1 - .8 * pale), uFogA=.0)
        # roar: breath out of the open jaw
        q = s.pr; L = (u - q[:, 0] * 1.5 - .04) / (1.1 + q[:, 1]); d = np.clip(L, 0, 1); my = -1.0 - .62 * lunge; P = np.stack([(q[:, 2] - .5) * (.35 + 1.5 * d ** .7), my - 1.35 * d ** .7 * (.4 + q[:, 3]), -.42 + (q[:, 4] - .55) * (.3 + .9 * d ** .7)], 1); puff(e, P, .16 + .62 * d ** .6, L, q[:, 5] * 6 + u * .5, q[:, 1], k=.16 * (1 - fl), col=(.55, .78, .95))
        g = np.array([0, 0, -.55]); pos = s.c0 + s.v * tau + g * tau * tau; qq = qmul(quats(s.ax, s.w * tau), s.q0); mi = s.misc.copy(); mi[:, 2] = 1.1 * math.exp(-u * 19) + .10 * p; mi[:, 3] = (np.linalg.norm(pos - eye, axis=1) > .5) & (pos[:, 1] > eye[1] - .4)
        s.B.draw(pos, qq, s.size, mi, uBack=-.15, split=dist_(eye, tgt) - .75, uEnvK=.85 + .9 * pulse(u, 7.), uAbs=1., uHeat=(0, -1. - .5 * lunge, .33, .12 * (1 - fl)), uWhite=.30)
        dust(e, s.dp + s.dv * tau * [1, 1.3, 1] + np.array([0, 0, -.25]) * tau * tau, s.ds, s.db * (1 + 2.5 * p) * (1 - .8 * pale), fov, focus=dist_(eye, tgt), ap=.03)
        return dict(rays=tuple(hc), uRays=(.30 + .55 * pulse(u, 6.)) * (1 - pale), uFlash=.9 * math.exp(-u * 34), uCA=.004 + .022 * pulse(u, 9.), uBloom=.075 * (1 - .5 * pale), uExp=1., uWarp=.10 * pulse(u, 8.), uVig=.42 * (1 - pale), uGrain=.04 * (1 - .7 * pale), uHal=.06 * (1 - pale))
def dist_(a, b): return float(np.linalg.norm(np.asarray(a) - np.asarray(b)))
