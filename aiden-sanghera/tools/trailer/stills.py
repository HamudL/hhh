"""Renders the big path-traced pictures. python stills.py <scale> [names...]     scale 1 = made for a film in 1080p, 2 = 4K"""
import sys, os, subprocess, time, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from paths import D, HERE
#        script      scene     width height samples
SHOTS = {'wide_v': ('ice.py', 'wide', 1350, 2400, 96), 'name_v': ('title.py', 'name_v', 1350, 2400, 128), 'cold_v': ('title.py', 'cold_v', 1350, 2400, 128), 'eye': ('ice.py', 'eye', 2100, 2100, 96), 'side': ('ice.py', 'side', 2100, 2100, 96),
         'low': ('ice.py', 'low', 2100, 2100, 96), 'wide_h': ('ice.py', 'wideh', 2400, 1350, 96), 'name_h': ('title.py', 'name_h', 2400, 1350, 128), 'cold_h': ('title.py', 'cold_h', 2400, 1350, 128)}
if __name__ == '__main__':
    k = float(sys.argv[1]); q = float(os.environ.get('SPP', 1)); names = sys.argv[2:] or list(SHOTS)
    if not os.path.exists(D + 'tiger.npz'): subprocess.run([sys.executable, HERE + 'mesh.py'], check=True)
    BL = os.environ.get('BLENDER_PY', sys.executable)
    for n in names:
        f, shot, w, h, spp = SHOTS[n]; t = time.time()
        o = subprocess.run([BL, HERE + f, shot, str(int(w * k) // 2 * 2), str(int(h * k) // 2 * 2), str(max(8, int(spp * q))), n], capture_output=True, text=True, errors='replace')
        if not os.path.exists(D + f'r/{n}.exr'): print('FAILED', n, (o.stdout + o.stderr)[-1500:], flush=True); continue
        t1 = time.time(); import dn; G = dn.groups(D + f'r/{n}.exr'); z = G.pop('_z'); g = sorted(G)
        np.savez(D + f'still/{n}.npz', names=np.array(g), data=np.stack([np.minimum(G[x], 600).astype(np.float16) for x in g]), z=np.minimum(z, 60).astype(np.float16)); os.remove(D + f'r/{n}.exr')
        print(n, G[g[0]].shape, len(g), 'lights, render', round(t1 - t, 1), 's, denoise', round(time.time() - t1, 1), 's', [x for x in o.stdout.split('\n') if 'DEVICE' in x][:1], flush=True)
