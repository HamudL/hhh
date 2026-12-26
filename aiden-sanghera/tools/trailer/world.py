"""The dark ice hall the screen floats in: crystals that punch out of its rim on the drums, chips, floor, cave."""
from shots import *; from stage import *
import pickle
G = np.array([0, 0, -3.1])
def rotn(q, v):
    """rotate many vectors by one quaternion or by many"""
    q = np.asarray(q, float); v = np.asarray(v, float); u = q[..., :3]; w = q[..., 3:4]; t = 2 * np.cross(u, v); return v + w * t + np.cross(u, t)
def protos(key, make):
    f = D + f'cache/p_{key}.pkl'
    if os.path.exists(f): return pickle.load(open(f, 'rb'))
    p = make(); os.makedirs(D + 'cache', exist_ok=True); pickle.dump(p, open(f, 'wb')); return p
def springs(t, w=27., z=.30):
    t = np.maximum(t, 0); wd = w * math.sqrt(1 - z * z); return 1 - np.exp(-z * w * t) * (np.cos(wd * t) + z * w / wd * np.sin(wd * t))

class Chips:
    """Pieces thrown at t0, falling, landing on a floor and staying there."""
    def __init__(s, e, p, v, size, t0, seed=1, floor=None, g=G):
        r = np.random.default_rng(seed); n = len(p); s.n = n; pr = protos('rock2', lambda: [rock(np.random.default_rng(900 + i), 1. + (i % 4) * .5) for i in range(20)] + [crystal(np.random.default_rng(950 + i), 1., .14) for i in range(8)])
        s.B = Bodies(e, pr, [int(x) for x in r.integers(0, 28, n)]); s.p, s.v, s.size, s.t0, s.floor, s.g = map(lambda x: x if x is None else np.asarray(x, float), (p, v, size, t0, floor, g)); ax = r.normal(size=(n, 3)); s.ax = ax / np.linalg.norm(ax, axis=1)[:, None]; s.w = r.uniform(2, 10, n) * r.choice([-1, 1], n); s.q0 = quats(s.ax[::-1], r.uniform(0, 6, n)); s.m = np.c_[r.random(n), r.uniform(0, .35, n), np.zeros(n), np.ones(n)]
        s.rest = r.uniform(.12, .42, n)
    def at(s, t, slow=None):
        u = np.maximum(t - s.t0, 0); tt = u[:, None]; pos = s.p + s.v * tt + .5 * s.g * tt * tt; ang = s.w * u
        if s.floor is not None:
            f = s.floor + s.size * .18; a = -.5 * s.g[2]; h = np.maximum(s.p[:, 2] - f, 0); vz = s.v[:, 2]; t1 = (vz + np.sqrt(np.maximum(vz * vz + 4 * a * h, 0))) / (2 * a); vb = s.rest * np.abs(vz - 2 * a * t1); t2 = vb / a; d = u - t1; hit = d > 0; k = np.clip(d, 0, t2); slide = np.where(d > t2, t2 + .25 * (1 - np.exp(-(d - t2) * 4)), k) * .55
            for i in (0, 1): pos[:, i] = np.where(hit, s.p[:, i] + s.v[:, i] * (t1 + slide), pos[:, i])
            pos[:, 2] = np.where(hit, f + vb * k - a * k * k, pos[:, 2]); ang = np.where(hit, s.w * (t1 + slide * .8), ang)
        m = s.m.copy(); m[:, 3] = t > s.t0; m[:, 2] = .8 * np.exp(-u * 9) * (t > s.t0); return pos, qmul(quats(s.ax, ang), s.q0), s.size, m
    def draw(s, t, near=.45, **u):
        p, q, z, m = s.at(t)
        if not m[:, 3].any(): return
        m[:, 3] *= np.linalg.norm(p - s.B.e.eye, axis=1) > near + z * .5; s.B.draw(p, q, z, m, **u)

class Rim:
    """Crystals standing on the rim of the screen. birth: list of times, one per group; the big ones wait for the later groups."""
    def __init__(s, e, slab, n=84, seed=5, birth=(0., .05), big=1., fwd=.45, spread=1.):
        r = np.random.default_rng(seed); s.e, s.slab, s.n = e, slab, n; hx, hz = slab.edge; s.B = Bodies(e, protos('crys2', lambda: [crystal(np.random.default_rng(700 + i), 1., [.085, .11, .14, .18][i % 4]) for i in range(24)]), [int(x) for x in r.integers(0, 24, n)]); s.r = r
        P, Q_, Z, at = [], [], [], []; per = 4 * (hx + hz); L = [2 * hx, 2 * hz, 2 * hx, 2 * hz]; S = min(hx, hz) * 2
        for i in range(n):
            a = ((i + r.uniform(.1, .9)) / n * per) % per; k = 0
            while a > L[k]: a -= L[k]; k += 1
            p, nn, tg = [((-hx + a, -hz), (0, -1), (1, 0)), ((hx, -hz + a), (1, 0), (0, 1)), ((hx - a, hz), (0, 1), (-1, 0)), ((-hx, hz - a), (-1, 0), (0, -1))][k]
            c = (abs(p[0]) / hx * abs(p[1]) / hz) ** 5; lead = r.random() < .30 + .4 * c; f = r.normal(0, .30); d = norm([nn[0] + tg[0] * f + p[0] / hx * c * .8, -fwd * r.uniform(.1, 1.5) + r.normal(0, .25), nn[1] + tg[1] * f + p[1] / hz * c * .8]); l = S * big * (.10 + .34 * lead * r.uniform(.6, 1.2) + .52 * c * r.uniform(.5, 1.15)) * (1 if spread == 1 else spread)
            y = r.uniform(-.4, .4) * slab.th; P.append([p[0] - d[0] * .03, y - d[1] * .03, p[1] - d[2] * .03]); Q_.append(qmul(qfrom([0, 0, 1], d), quat([0, 0, 1], r.uniform(0, 6)))); Z.append(l); at.append(min(len(birth) - 1, int(len(birth) * clamp(.15 + .55 * c + .45 * lead * r.random() + r.uniform(-.1, .25), 0, .999))))
        s.P, s.Q, s.Z = np.array(P), np.array(Q_), np.array(Z); s.tb = np.array([birth[a] for a in at]) + r.uniform(0, .07, n); s.D = rotn(s.Q, np.tile([0, 0, 1.], (n, 1))); s.m = np.c_[r.random(n), r.uniform(.0, .26, n), np.zeros(n), np.ones(n)]; s.tx = np.full(n, 1e9); s.chips = None
    def world(s): sl = s.slab; return sl.t + rotn(sl.q, s.P), qmul(np.tile(sl.q, (s.n, 1)), s.Q)
    def cut(s, path, reach, floor=None, seed=2, extra_=70, push=2.2):
        """path(t) -> css position of the finger for t in [t0, t1]; whatever it touches breaks. extra_: pieces out of the screen itself"""
        sl = s.slab; r = np.random.default_rng(seed); t0, t1, f = path; T_ = np.linspace(t0, t1, 260); X = np.array([f(t) for t in T_]); X = np.stack([(X[:, 0] - .5) * sl.w, (.5 - X[:, 1]) * sl.h], 1); V = np.gradient(X, T_, axis=0)
        p, v, z, t = [], [], [], []
        for i in range(s.n):
            tip = s.P[i, [0, 2]] + s.D[i, [0, 2]] * s.Z[i] * .3; d = np.minimum(np.linalg.norm(X - s.P[i, [0, 2]], axis=1), np.linalg.norm(X - tip, axis=1)); j = int(np.argmin(d))
            if d[j] < reach + .16 * s.Z[i]:
                s.tx[i] = T_[j] + r.uniform(0, .03); m = 4 + int(s.Z[i] * 7)
                for k in range(m): a = (k + r.random()) / m; p.append(s.P[i] + s.D[i] * s.Z[i] * a); v.append(s.D[i] * r.uniform(.2, 1.3) + np.array([V[j, 0] * .30, -push * r.uniform(.15, 1.4), V[j, 1] * .30]) + r.normal(0, .45, 3)); z.append(s.Z[i] * r.uniform(.12, .34)); t.append(s.tx[i])
        for k in range(extra_): j = r.integers(4, 256); p.append([X[j, 0] + r.normal(0, .035), -sl.th / 2 - .01, X[j, 1] + r.normal(0, .035)]); v.append([V[j, 0] * .35 + r.normal(0, .5), -push * r.uniform(.4, 2.0), V[j, 1] * .35 + r.normal(0, .5) + .5]); z.append(.015 + .10 * r.random() ** 2.5); t.append(T_[j])
        p, v = np.array(p), np.array(v); s.chips = Chips(s.e, sl.t + rotn(sl.q, p), rotn(sl.q, v), z, t, seed, floor); return s
    def drop(s, t0, floor, seed=3, stagger=.5):
        """everything lets go at t0, falls and breaks on the floor"""
        r = np.random.default_rng(seed); s.floor = floor; p, q = s.world(); s.fp, s.fq = p, q; s.tf = t0 + stagger * r.random(s.n) ** 1.3 + .10; s.fv = np.stack([r.normal(0, .12, s.n), r.normal(-.15, .15, s.n), r.uniform(-.1, .1, s.n)], 1); ax = r.normal(size=(s.n, 3)); s.fa = ax / np.linalg.norm(ax, axis=1)[:, None]; s.fw = r.uniform(.3, 2.2, s.n); g = -G[2]; h = np.maximum(p[:, 2] - floor, .02); vz = s.fv[:, 2]; s.tl = (vz + np.sqrt(vz * vz + 2 * g * h)) / g
        P, V, Z, T_ = [], [], [], []
        for i in range(s.n):
            m = 3 + int(s.Z[i] * 9); hit = p[i] + s.fv[i] * s.tl[i]; hit[2] = floor + .02; sp = g * s.tl[i]
            for k in range(m): a = r.uniform(0, 6.283); P.append(hit + [r.normal(0, .5) * s.Z[i] * .5, r.normal(0, .5) * s.Z[i] * .3, .02]); V.append([math.cos(a) * r.uniform(.2, .9) * sp * .35, math.sin(a) * r.uniform(.2, .9) * sp * .35, sp * r.uniform(.05, .38)]); Z.append(s.Z[i] * r.uniform(.10, .34)); T_.append(s.tf[i] + s.tl[i])
        s.land = np.array(T_); s.chips = Chips(s.e, P, V, Z, T_, seed + 1, floor); return s
    def draw(s, t, beat=0., split=None, near=.35, glow=0., grow=None, **u):
        p, q = s.world(); g = springs(t - s.tb) if grow is None else grow; z = s.Z * g * (1 + beat * .045); m = s.m.copy(); m[:, 2] = .9 * np.exp(-np.maximum(t - s.tb, 0) * 8) * (t > s.tb) + glow; vis = (g > .02) & (t < s.tx)
        if hasattr(s, 'tf'):
            d = t - s.tf; f = d > 0; dd = np.maximum(d, 0)[:, None]; p = np.where(f[:, None], s.fp + s.fv * dd + .5 * G * dd * dd, p); q = np.where(f[:, None], qmul(quats(s.fa, s.fw * dd[:, 0]), s.fq), q); vis &= d < s.tl
        m[:, 3] = vis & (np.linalg.norm(p + rotn(q, np.array([0, 0, .5])) * z[:, None] - s.e.eye, axis=1) > near)
        if vis.any(): s.B.draw(p, q, z, m, split=split, **u)
        if s.chips: s.chips.draw(t, **u)

class Cave:
    """Big dark crystals around the edge of the picture, far behind the screen."""
    def __init__(s, e, wide=False, n=30, seed=8, depth=(1.0, 4.2)):
        r = np.random.default_rng(seed); s.e = e; s.B = Bodies(e, protos('cave', lambda: [crystal(np.random.default_rng(300 + i), 1., [.10, .13, .17][i % 3]) for i in range(15)]), [i % 15 for i in range(n)]); ax, az = (2.5, 1.35) if wide else (1.15, 1.95); p, q, z = [], [], []
        for i in range(n):
            a = (i + r.random()) / n * 6.283; y = r.uniform(*depth); k = 1 + y * .20; R = r.uniform(1.05, 1.35); o = np.array([math.cos(a) * ax * k * R, y, math.sin(a) * az * k * R]); c = np.array([r.normal(0, .5), y - r.uniform(.2, 1.6), r.normal(0, .5)]); d = norm(c - o + r.normal(0, .5, 3)); l = r.uniform(.8, 1.9) * k; p.append(o - d * l * .45); q.append(qmul(qfrom([0, 0, 1], d), quat([0, 0, 1], r.uniform(0, 6)))); z.append(l)
        s.p, s.q, s.z = np.array(p), np.array(q), np.array(z); s.m = np.c_[r.random(n), r.uniform(.15, .7, n), np.zeros(n), np.ones(n)]
    def draw(s, k=.45, shift=(0, 0, 0), **u): s.B.draw(s.p + np.array(shift), s.q, s.z, s.m, uBack=9., uEnvK=k, uBounce=3, uAbs=.7, uWhite=.25, **u)

FLOOR_VS = COMMON + '''in vec2 a;uniform mat4 uVP;uniform float uZ;out vec3 wp;void main(){wp=vec3(a.x*9.,a.y*9.+4.,uZ);gl_Position=uVP*vec4(wp,1.);}'''
FLOOR_FS = COMMON + ENVF + '''in vec3 wp;out vec4 o;uniform sampler2D uM;uniform vec3 uCam;uniform vec2 uRes;uniform float uEnvK=1.,uK=1.;uniform vec4 uHeat=vec4(0);
void main(){vec3 V=normalize(uCam-wp);float a=n3(wp*.23),b=n3(wp*1.1),c=texture(uNoise,wp.xy*2.3).b;vec3 N=normalize(vec3((texture(uNoise,wp.xy*.9).rg-.5)*.16+(texture(uNoise,wp.xy*3.7).rg-.5)*.05,1.));
  float snow=smoothstep(.50,.66,a*.65+b*.4),nv=max(dot(N,V),.001),F=.04+.96*pow(1.-nv,5.);vec2 u=gl_FragCoord.xy/uRes;vec2 du=N.xy*vec2(.10,.30);
  vec3 m=textureLod(uM,vec2(u.x,u.y)+du,1.2+snow*2.5).rgb;vec3 col=m*(F*1.1+.10)*(1.-snow*.55);
  float ck=smoothstep(.018,.0,abs(texture(uNoise,wp.xy*.31+.2).g-.5))*smoothstep(.45,.6,b);col+=vec3(.6,.85,1.)*ck*.07*uEnvK;
  col+=vec3(.55,.78,.95)*snow*(.028+.05*c)*uEnvK*(.4+textureLod(uM,vec2(u.x,u.y),5.).rgb*2.2);
  if(uHeat.w>0.){vec3 L=uHeat.xyz-wp;float d2=dot(L,L);vec3 H=normalize(normalize(L)+V);col+=vec3(1.,.24,.05)*uHeat.w*(.03/(d2+.05)*(.3+snow)+pow(max(dot(N,H),0.),120.)*F*2./(d2+.1));}
  float f=exp(-max(0.,wp.y-1.)*.45);col=mix(textureLod(uM,vec2(u.x,u.y),4.).rgb*.5,col,f);o=vec4(col*uK,1.);}'''
class Floor:
    """Frozen lake with a true mirror picture."""
    def __init__(s, e, z):
        s.e, s.z = e, z
        if 'floor' not in e.P: e.prog('floor', FLOOR_VS, FLOOR_FS)
        w, h = e.W // 2, e.H // 2; s.t = e.tex(None, (w, h), 4, 'f2', mip=True); s.d = e.c.depth_texture((w, h)); s.f = e.c.framebuffer([s.t], s.d); q = e.c.buffer(np.array([[-1, -1], [1, -1], [-1, 1], [1, 1]], 'f4').tobytes()); s.va = e.c.vertex_array(e.P['floor'], [(q, '2f', 'a')])
    def mirror(s, fn):
        """draws the scene upside down below the floor (only what fn draws)"""
        e = s.e; keep = e.scene, dict(e.camu), e.VP, e.eye, e.W, e.H; M = np.eye(4); M[2, 2] = -1; M[2, 3] = 2 * s.z; e.VP = keep[2] @ M; e.eye = keep[3] * [1, 1, -1] + [0, 0, 2 * s.z]; e.camu = dict(uVP=e.VP, uCam=e.eye); e.scene = s.f; e.W, e.H = s.t.size; e.c.front_face = 'cw'; s.f.use(); e.c.disable(moderngl.BLEND); s.f.clear(0, 0, 0, 1, depth=1.)
        try: fn()
        finally: e.scene, e.camu, e.VP, e.eye, e.W, e.H = keep; e.c.front_face = 'ccw'
        s.t.build_mipmaps(max_level=6)
    def draw(s, **u):
        e = s.e; p = e.P['floor']; e.scene.use(); e.c.enable(moderngl.DEPTH_TEST); e.bind(p, uM=s.t, uEnv=e.env, uNoise=e.noise); e.setu(p, **e.camu, uZ=s.z, uRes=(e.W, e.H), **u); s.va.render(moderngl.TRIANGLE_STRIP)
class Snow:
    def __init__(s, n=900, seed=4, box=(2.6, 3.2, 2.6), size=1.):
        r = np.random.default_rng(seed); s.n = n; s.b = np.array(box); s.p = r.random((n, 3)); s.v = np.stack([r.normal(.04, .05, n), r.normal(-.03, .04, n), -r.uniform(.03, .16, n)], 1); s.s = (.0016 + .006 * r.random(n) ** 6) * size; s.k = (r.random(n) ** 2 * 2.6 + .3)[:, None]; s.ph = r.uniform(0, 6, n)
    def draw(s, e, t, fov, k=1., col=(.75, .91, 1.), focus=4., ap=.02, c=(0, -.8, 0), wind=(0, 0, 0)):
        p = (s.p + (s.v + np.array(wind)) * t / (2 * s.b)) % 1.; p = (p * 2 - 1) * s.b + np.array(c); p[:, 0] += .03 * np.sin(t * .9 + s.ph); dust(e, p, s.s, np.array(col) * s.k * k, fov, focus, ap)
