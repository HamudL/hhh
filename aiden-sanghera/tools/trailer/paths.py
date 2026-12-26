"""Where things are. TRAILER_WORK: folder for everything that gets generated (gigabytes, never committed)."""
import os
HERE = os.path.dirname(os.path.abspath(__file__)).replace('\\', '/') + '/'
SITE = os.path.abspath(HERE + '../..').replace('\\', '/') + '/'
D = os.environ.get('TRAILER_WORK', HERE + 'work').replace('\\', '/').rstrip('/') + '/'
for d in ('cache', 'r', 'still', 'foot', 'seg'): os.makedirs(D + d, exist_ok=True)
YEARS = [1979, 1985, 1991, 1997, 2003, 2009, 2015, 2021, 2027, 2033, 2039, 2045, 2050]
def font_file(kind, year=1979):
    """a fixed cut of one of the site's own variable fonts"""
    f = D + f'cache/{kind}{year}.ttf'
    if not os.path.exists(f):
        from fontTools.ttLib import TTFont; from fontTools.varLib import instancer
        t = TTFont(SITE + ('fonts/climate-crisis.woff2' if kind == 'cc' else 'fonts/familjen-grotesk.woff2')); t.flavor = None; instancer.instantiateVariableFont(t, {'YEAR': year} if kind == 'cc' else {'wght': year}, inplace=True); t.save(f)
    return f
def gpu(scene):
    """use the graphics card if Blender knows one"""
    import bpy
    p = bpy.context.preferences.addons['cycles'].preferences
    for t in ('OPTIX', 'CUDA', 'HIP', 'METAL', 'ONEAPI'):
        try: p.compute_device_type = t
        except TypeError: continue
        p.refresh_devices(); d = [x for x in p.devices if x.type == t]
        if d:
            for x in p.devices: x.use = x.type == t
            scene.cycles.device = 'GPU'; return t
    scene.cycles.device = 'CPU'; return 'CPU'
