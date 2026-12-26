"""Brings the big path-traced pictures to life: every lamp has its own fader, cracks run through the ice."""
from world import *
STILL = COMMON + '''in vec2 v;out vec4 o;uniform sampler2DArray uL;uniform sampler2D uCk,uNoise,uIn;uniform int uN;uniform int uI[24];uniform vec3 uW[24];uniform vec2 uC=vec2(.5),uS=vec2(1.);uniform float uRo=0.,uCt=-1.,uShift=.012,uCkI=1.,uDep=.9,uAsp=1.,uHole=0.,uInK=1.,uWob=0.,uTm=0.;uniform vec2 uInC=vec2(.5),uInS=vec2(1.);
vec3 pic(vec2 u){vec3 c=vec3(0);for(int i=0;i<uN;i++)c+=texture(uL,vec3(u,float(uI[i]))).rgb*uW[i];return c;}
void main(){vec2 p=(v-.5)*uS;float cr=cos(uRo),sr=sin(uRo);p=vec2(p.x*uAsp,p.y);p=mat2(cr,-sr,sr,cr)*p;p.x/=uAsp;vec2 u=uC+p;
  if(uWob>0.)u+=(texture(uNoise,u*vec2(.8,1.1)+uTm*vec2(.02,.05)).rg-.5)*uWob;
  float li=0.,ed=0.;vec4 k=vec4(9.);
  if(uCt>0.){k=texture(uCk,u);float act=smoothstep(0.,.05,uCt-k.a);float id=k.b*97.;vec2 sh=(vec2(h11(id),h11(id+3.7))-.5)*uShift*act;u+=sh;float on=smoothstep(0.,.015,uCt-k.r);li=on*exp(-k.g/.0011);ed=on*exp(-k.g/.006)*(.35+.65*h11(id+9.1));}
  vec3 c=pic(clamp(u,.0005,.9995));vec2 q=abs(u-.5);c*=smoothstep(.5,.495,max(q.x,q.y));
  if(uCt>0.){float fresh=exp(-max(0.,uCt-k.r)*5.);c=c*(1.+ed*1.3)+(vec3(.55,.82,1.)*(.10+1.6*fresh)*uCkI+c*4.)*li+vec3(.4,.75,1.)*ed*fresh*.25*uCkI;}
  o=vec4(c,1.);gl_FragDepth=uDep;}'''
class Still:
    def __init__(s, e, name):
        s.e = e; s.name = name
        if 'still' not in e.P: e.prog('still', FULL, STILL)
        z = np.load(D + f'still/{name}.npz'); s.names = [str(x) for x in z['names']]; d = z['data']; s.h, s.w = d.shape[1:3]; f = np.zeros((len(d), s.h, s.w, 4), 'f2'); f[..., :3] = d[:, ::-1]; f[..., 3] = 1; s.tex = e.c.texture_array((s.w, s.h, len(d)), 4, f.tobytes(), dtype='f2'); s.tex.build_mipmaps(max_level=3); s.tex.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR); s.tex.repeat_x = s.tex.repeat_y = False; s.z = np.asarray(z['z'])[::-1]; s.asp = s.w / s.h; s.ck = None
        j = D + f'r/{name}.json'; s.info = __import__('json').load(open(j)) if os.path.exists(j) else None
    def draw(s, w, c=(.5, .5), zoom=1., ro=0., fbo=None, dep=None, **u):
        """w: lamp -> strength or colour. c: point of the picture in the middle of the frame (0..1 from the left / from the bottom)"""
        e = s.e; p = e.P['still']; it = [(s.names.index(k), v) for k, v in w.items() if k in s.names and np.max(v) > 1e-4]; idx = np.zeros(24, 'i4'); W = np.zeros((24, 3), 'f4')
        for i, (a, v) in enumerate(it): idx[i] = a; W[i] = v
        p['uI'].write(idx.tobytes()); p['uW'].write(W.tobytes()); a = e.asp / s.asp; S = np.array([a, 1.]) if a <= 1 else np.array([1., 1 / a]); e.c.enable(moderngl.DEPTH_TEST); d = .05; f = 80.; z = dep or 6.; dp = ((f + d) / (f - d) - 2 * f * d / ((f - d) * z)) * .5 + .5
        name = 'still'; t = dict(uL=s.tex, uNoise=e.noise)
        if s.ck is not None: t['uCk'] = s.ck
        if name not in e.va: e.va[name] = e.c.vertex_array(p, [])
        (fbo or e.scene).use(); e.c.depth_func = '1'; e.bind(p, **t); e.setu(p, uN=len(it), uC=c, uS=tuple(S / zoom), uRo=ro, uAsp=e.asp, uDep=dp, **{'uCt': -1., **u}); e.va[name].render(moderngl.TRIANGLES, 3); e.c.depth_func = '<'
    def cracks(s, cam, seed=12, wide=False):
        """The same break lines the burst uses, seen by the camera that took the picture. cam: (eye z distance, look height, half height)"""
        key = D + f'cache/ck_{s.name}_{seed}.npy'
        if os.path.exists(key): K = np.load(key)
        else: K = crackmap(s.w, s.h, cam, seed); np.save(key, K)
        s.ck = s.e.tex(K[::-1], (K.shape[1], K.shape[0]), 4, 'f2'); return s
def wall_cells(seed=12):
    """points of the cracked wall, exactly as in Burst"""
    r = np.random.default_rng(seed); n = 210; a = r.uniform(0, 2 * np.pi, n); R = 2.6 * r.random(n) ** .78 + .05; P = np.stack([np.cos(a) * R, np.sin(a) * R * .75 - .05], 1); return P[(np.abs(P[:, 0]) < 2.5) & (np.abs(P[:, 1]) < 1.75)]
def crackmap(W, H, cam, seed, sc=.6):
    import heapq
    w, h = int(W * sc), int(H * sc); dist, zc, half = cam; P = wall_cells(seed); M = np.concatenate([P, P * [-1, 1] + [5.2, 0], P * [-1, 1] - [5.2, 0], P * [1, -1] + [0, 3.7], P * [1, -1] - [0, 3.7]]); V = Voronoi(M); vt = V.vertices; r = np.random.RandomState(3)
    E = [(a, b) for a, b in V.ridge_vertices if a >= 0 and b >= 0 and max(np.abs(vt[a]).max(), np.abs(vt[b]).max()) < 4]; adj = {}
    for a, b in E: l = np.linalg.norm(vt[a] - vt[b]) * (.6 + .9 * r.rand()); adj.setdefault(a, []).append((b, l)); adj.setdefault(b, []).append((a, l))
    src = min(adj, key=lambda k: np.linalg.norm(vt[k] - [0, -.05])); Dm = {src: 0.}; hq = [(0., src)]
    while hq:
        d, a = heapq.heappop(hq)
        if d > Dm.get(a, 9e9): continue
        for b, l in adj[a]:
            if d + l < Dm.get(b, 9e9): Dm[b] = d + l; heapq.heappush(hq, (d + l, b))
    mx = 3.0; k = 1 / (dist - 1.02) / half * .5
    def px(q): return ((q[..., 0] * k * h + w / 2), (h / 2 - (q[..., 1] - zc) * k * h))
    T = np.full((h, w), 9., np.float32); L = np.zeros((h, w), 'u1')
    for a, b in E:
        if a not in Dm or b not in Dm: continue
        n = max(2, int(np.linalg.norm(vt[a] - vt[b]) * 28)); t = np.linspace(0, 1, n + 1); q = vt[a] + (vt[b] - vt[a]) * t[:, None]; nn = np.array([-(vt[b] - vt[a])[1], (vt[b] - vt[a])[0]]); nn = nn / (np.linalg.norm(nn) + 1e-9); q[1:-1] += nn * (r.normal(0, .010, n - 1))[:, None]; x, y = px(q); tt = Dm[a] + (Dm[b] - Dm[a]) * t
        for i in range(n):
            c = (tt[i] + tt[i + 1]) / 2 / mx; pt = [(int(x[j] * 8), int(y[j] * 8)) for j in (i, i + 1)]; m = np.zeros(0)
            x0, x1, y0, y1 = [int(v) for v in (max(0, min(x[i], x[i + 1]) - 3), min(w, max(x[i], x[i + 1]) + 4), max(0, min(y[i], y[i + 1]) - 3), min(h, max(y[i], y[i + 1]) + 4))]
            if x0 >= x1 or y0 >= y1: continue
            cv2.line(L, pt[0], pt[1], 255, 1, cv2.LINE_8, 3); sub = T[y0:y1, x0:x1]; z = np.zeros(sub.shape, 'u1'); cv2.line(z, (pt[0][0] - x0 * 8, pt[0][1] - y0 * 8), (pt[1][0] - x0 * 8, pt[1][1] - y0 * 8), 1, 1, cv2.LINE_8, 3); sub[z > 0] = np.minimum(sub[z > 0], c)
    d, (iy, ix) = edt(L == 0, return_indices=True); T = T[iy, ix]; d = cv2.GaussianBlur(d.astype(np.float32), (0, 0), .7)
    yy, xx = np.mgrid[0:h, 0:w]; wx = (xx - w / 2) / (k * h); wz = zc - (yy - h / 2) / (k * h); from scipy.spatial import cKDTree
    _, ci = cKDTree(P).query(np.stack([wx.ravel(), wz.ravel()], 1)); ci = ci.reshape(h, w); act = np.array([np.linalg.norm(p - [0, -.05]) for p in P]) / mx * 1.02
    return np.stack([T, d / h, r.rand(len(P))[ci], act[ci]], -1).astype(np.float16)
