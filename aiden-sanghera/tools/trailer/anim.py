"""Path-traced shots as moving pictures.  python anim.py <shot> <v|h> <short side in pixels> <samples> [seconds it may take] [only every n-th picture]
Title shots: one finished picture per frame. Ice shots: a picture every few frames, every lamp stored on its own; film.py fills the gaps and does the lighting. Pictures that exist are skipped."""
import sys, os, runpy, time, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np; from paths import D, HERE; import moves
from moves import PT, OVER
shot, fmt, px, spp = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); bud = float(sys.argv[5]) if len(sys.argv) > 5 else 1e9; every = int(sys.argv[6]) if len(sys.argv) > 6 else 1; t00 = time.time(); wide = fmt == 'h'
W, H = (px * 16 // 9 // 2 * 2, px) if wide else (px, px * 16 // 9 // 2 * 2); kind, a, b, step = PT[shot]; N = int(round((b - a) * 60)); O = D + f'pt/{fmt}/{shot}/'; os.makedirs(O, exist_ok=True); ext = 'exr' if kind == 'title' else 'npz'
todo = [i for i in range(0, N + (step if step > 1 else 0), step * every) if not os.path.exists(O + f'{i:04d}.{ext}')]
if not todo: print(shot, fmt, 'complete'); sys.exit()
if not os.path.exists(D + 'tiger.npz'): __import__('subprocess').run([sys.executable, HERE + 'mesh.py'], check=True)
key = (f'{shot}_{fmt}' if kind == 'title' else ('wideh' if wide else 'wide')); sys.argv = [kind + '.py', key, str(W), str(H), str(spp), f'anim_{shot}_{fmt}']
import warnings; warnings.filterwarnings('ignore'); ns = runpy.run_path(HERE + kind + '.py', run_name='scene'); import bpy; from mathutils import Matrix
sc = bpy.context.scene; co = sc.camera; cam = co.data; sc.render.use_persistent_data = True; sc.render.fps = 60; cam.sensor_fit = 'VERTICAL'; cam.sensor_height = 24; cam.clip_start = .02
def place(c, f=None):
    eye, tgt, half, roll, foc, fst = c; eye = np.array(eye, float); d = np.array(tgt, float) - eye; d /= np.linalg.norm(d); r = np.cross(d, [0, 0, 1.]); r /= np.linalg.norm(r); u = np.cross(r, d); cr, sr = math.cos(roll), math.sin(roll); r, u = r * cr + u * sr, u * cr - r * sr
    co.location = eye; co.rotation_mode = 'QUATERNION'; q = Matrix(np.stack([r, u, -d], 1).tolist()).to_quaternion(); q0 = getattr(place, 'q', None)
    if q0 is not None and q.dot(q0) < 0: q.negate()
    place.q = q; co.rotation_quaternion = q; cam.lens = 12 / (half * OVER); cam.dof.focus_distance = foc; cam.dof.aperture_fstop = fst
    if f is not None:
        for o, k in ((co, 'location'), (co, 'rotation_quaternion'), (cam, 'lens'), (cam.dof, 'focus_distance'), (cam.dof, 'aperture_fstop')): o.keyframe_insert(k, frame=f)
def rec(c): return [list(map(float, c[0])), list(map(float, c[1])), *map(float, c[2:])]
if kind == 'title':
    g = ns['GEO']; vl = sc.view_layers[0]; n = len(g['letters']); f_ = moves.cold_lamps if shot == 'cold' else moves.name_lamps; lamps = [(o, o.data, o.data.energy) for o in bpy.data.objects if o.type == 'LIGHT' and o.lightgroup]; em = [x for m in bpy.data.materials if m.name == 'iris' for x in m.node_tree.nodes if x.type == 'EMISSION'][0]; cams = []
    for i in range(-1, N + 2):
        T = a + i / 60; place(moves.title_cam(shot, T, g), i + 10); w = f_(T, n); cams.append(rec(moves.title_cam(shot, T, g)))
        for o, l, e in lamps: l.energy = e * w[o.lightgroup]; l.keyframe_insert('energy', frame=i + 10)
        em.inputs[1].default_value = 3 * w['iris']; em.inputs[1].keyframe_insert('default_value', frame=i + 10)
    json.dump(dict(first=-1, cams=cams, geo={k: v for k, v in g.items()}), open(O + 'cams.json', 'w'))
    for lg in list(vl.lightgroups): pass
    for o in bpy.data.objects:
        if o.lightgroup: o.lightgroup = ''
    vl.use_pass_z = False; vl.cycles.denoising_store_passes = False; c = sc.cycles; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.denoising_prefilter = 'ACCURATE'; c.denoising_use_gpu = True
    sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = .55; im = sc.render.image_settings; im.media_type = 'IMAGE'; im.file_format = 'OPEN_EXR'; im.color_mode = 'RGB'; im.color_depth = '16'; im.exr_codec = 'DWAA'
else: json.dump(dict(step=step, cams=[rec(moves.ice_cam(shot, a + i / 60, wide)) for i in range(N + step + 1)]), open(O + 'cams.json', 'w')); import dn
done = 0; t0 = time.time()
for i in todo:
    if done and time.time() - t00 + (time.time() - t0) / done * 1.25 > bud: break
    if kind == 'title': sc.frame_set(i + 10); sc.render.filepath = O + 'tmp.exr'; bpy.ops.render.render(write_still=True); os.replace(O + 'tmp.exr', O + f'{i:04d}.exr')
    else:
        place(moves.ice_cam(shot, a + i / 60, wide)); sc.render.filepath = O + 'tmp.exr'; bpy.ops.render.render(write_still=True); G = dn.groups(O + 'tmp.exr'); G.pop('_z'); nm = sorted(G); np.savez(O + 'tmp.npz', names=np.array(nm), data=np.stack([np.minimum(G[x], 600).astype(np.float16) for x in nm])); os.replace(O + 'tmp.npz', O + f'{i:04d}.npz')
    done += 1
print(shot, fmt, f'{done} of {len(todo)} pictures, {(time.time() - t0) / max(done, 1):.2f} s each, start-up {t0 - t00:.1f} s', 'complete' if done == len(todo) else 'MORE', flush=True)
