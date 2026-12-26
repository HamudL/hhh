"""Reads a Cycles multilayer EXR and denoises every light group on its own with Open Image Denoise, the copy that ships with Blender (runs on the graphics card if there is one)."""
import ctypes as C, numpy as np, os, sys
_l = None
def lib():
    global _l
    if _l: return _l
    import importlib.util
    L = os.environ.get('OIDN_LIB') or os.path.dirname(importlib.util.find_spec('bpy').origin)
    if os.name == 'nt': os.add_dll_directory(L); l = C.CDLL(os.path.join(L, 'OpenImageDenoise.dll'))
    else:
        if os.path.isdir(L + '/lib'): L += '/lib'
        for d in sorted(os.listdir(L)):
            if d.startswith(('libtbb.so.12', 'libOpenImageDenoise_core')):
                try: C.CDLL(L + '/' + d, mode=C.RTLD_GLOBAL)
                except OSError: pass
        l = C.CDLL(L + '/libOpenImageDenoise.so.2')
    V, Z, S = C.c_void_p, C.c_size_t, C.c_char_p
    for f, r, a in (('NewDevice', V, [C.c_int]), ('CommitDevice', None, [V]), ('NewFilter', V, [V, S]), ('NewBuffer', V, [V, Z]), ('WriteBuffer', None, [V, Z, Z, V]), ('ReadBuffer', None, [V, Z, Z, V]), ('SetFilterImage', None, [V, S, V, C.c_int, Z, Z, Z, Z, Z]), ('SetFilterBool', None, [V, S, C.c_bool]), ('CommitFilter', None, [V]), ('ExecuteFilter', None, [V]), ('ReleaseFilter', None, [V]), ('ReleaseBuffer', None, [V]), ('GetDeviceError', C.c_int, [V, C.POINTER(S)])): g = getattr(l, 'oidn' + f); g.restype = r; g.argtypes = a
    l.dev = l.oidnNewDevice(0); l.oidnCommitDevice(l.dev); _l = l; return l
class Denoiser:
    def __init__(s, w, h, alb, nrm):
        s.l = l = lib(); s.n = w * h * 12; s.shape = (h, w, 3); s.b = {k: l.oidnNewBuffer(l.dev, s.n) for k in ('color', 'albedo', 'normal', 'output')}; s.put('albedo', alb); s.put('normal', nrm); s.f = l.oidnNewFilter(l.dev, b'RT')
        for k, b in s.b.items(): l.oidnSetFilterImage(s.f, k.encode(), b, 3, w, h, 0, 0, 0)
        l.oidnSetFilterBool(s.f, b'hdr', True); l.oidnCommitFilter(s.f)
    def put(s, k, a): a = np.ascontiguousarray(a, np.float32); s.l.oidnWriteBuffer(s.b[k], 0, s.n, a.ctypes.data)
    def __call__(s, img):
        s.put('color', img); s.l.oidnExecuteFilter(s.f); o = np.empty(s.shape, np.float32); s.l.oidnReadBuffer(s.b['output'], 0, s.n, o.ctypes.data); m = C.c_char_p()
        if s.l.oidnGetDeviceError(s.l.dev, C.byref(m)): raise RuntimeError(m.value)
        return o
def load(path):
    import OpenEXR
    f = OpenEXR.File(path); return {n: c.pixels for part in f.parts for n, c in part.channels.items()}
def rgb(P, name):
    k = [n for n in P if name in n]
    for n in k:
        if P[n].ndim == 3 and P[n].shape[2] >= 3: return P[n][..., :3].astype(np.float32)
    return np.stack([P[next(x for x in k if x.endswith('.' + c))] for c in ('RGB' if any(x.endswith('.R') for x in k) else 'XYZ')], -1).astype(np.float32)
def groups(path):
    P = load(path); a = np.clip(rgb(P, 'Denoising Albedo'), 0, 1); n = rgb(P, 'Denoising Normal'); G = {}; d = Denoiser(a.shape[1], a.shape[0], a, n)
    for g in sorted({x.split('Combined_')[1].split('.')[0] for x in P if 'Combined_' in x}): G[g] = np.maximum(d(np.nan_to_num(rgb(P, 'Combined_' + g))), 0)
    z = [x for x in P if 'Depth' in x or x.endswith('.Z')]; z = P[z[0]].astype(np.float32); G['_z'] = z[..., 0] if z.ndim == 3 else z; return G
