"""Time table, camera moves and lamp faders of the path-traced shots. T = seconds of the trailer. No other module needed, so Blender can read it too."""
import math
import numpy as np
B = 60 / 70                                                   # one beat; the song's grid runs through T = 14.5714 (the drop)
def ss(a, b, x): x = min(1., max(0., (x - a) / (b - a))) if a != b else float(x >= a); return x * x * (3 - 2 * x)
def lerp(a, b, t): return a + (b - a) * t
def clamp(x, a=0., b=1.): return a if x < a else b if x > b else x
def eout(x, p=3): return 1 - (1 - clamp(x)) ** p
def eio(x, p=3): x = clamp(x); return .5 * (2 * x) ** p if x < .5 else 1 - .5 * (2 - 2 * x) ** p
def kick(t, k=7.): return math.exp(-k * t) if t >= 0 else 0.
def v3(a, b, t): return tuple(lerp(np.asarray(a, float), np.asarray(b, float), t))
OVER = 1.05                                                   # rendered a little wider than shown, room for shakes

#          scene    from       to         frames between two pictures (1 = every one, light baked in)
PT = {'cold':   ('title', 0.,        5 * B,     1), 'wide_a': ('ice', 5 * B,     6.5 * B,   4), 'fang':   ('ice', 6.5 * B, 8 * B,     4), 'wide_c': ('ice', 8 * B, 9 * B, 4),
      'side':   ('ice', 12 * B,    13 * B,    4), 'low':    ('ice', 13 * B,    15 * B,    4), 'eye':    ('ice', 15 * B,  16 * B,    4), 'wide_d': ('ice', 16 * B, 17 * B, 4),
      'name':   ('title', 38.,     44.,       1)}

def ice_cam(shot, T, wide):
    """eye, target, tan(half the vertical angle), roll, focus distance, f-stop"""
    _, a, b, _ = PT[shot]; x = clamp((T - a) / (b - a)); s = lerp(x, x * x * (3 - 2 * x), .5)
    if shot == 'wide_a':
        if wide: return v3((-1.15, -7.2, -.55), (-.35, -6.5, -.30), s), (0, 0, -.05), .205, -.03 * (1 - s), 6.4, .4
        return v3((-.75, -7.1, -.60), (-.20, -6.45, -.30), s), v3((0, 0, -.02), (0, 0, -.06), s), .207, -.03 * (1 - s), 6.2, .4
    if shot == 'fang': return v3((-1.55, -3.05, -1.55), (-.85, -2.75, -1.30), s), (-.03, -.45, -.33), .150 if not wide else .112, lerp(-.07, -.02, s), 2.45, .5
    if shot == 'wide_c': return v3((.35, -5.9, .0), (.05, -4.7, .20), x * x), v3((.02, 0, .10), (.02, -.3, .27), s), .200, .02 * (1 - s), lerp(5.6, 4.3, x * x), .4
    if shot == 'side': return v3((-3.5, -3.9, -.75), (-2.75, -4.65, -.20), s), (.05, -.35, -.02), .200 if not wide else .150, lerp(.05, .0, s), 5.05, .48
    if shot == 'low': return v3((1.05, -4.0, -2.35), (.10, -3.85, -2.65), s), (.02, -.35, lerp(-.10, -.02, s)), .180 if not wide else .135, lerp(-.10, .05, s), 4.05, .5
    if shot == 'eye': return v3((.52, -3.0, .22), (.30, -2.55, .36), s), v3((.325, -.42, .30), (.325, -.42, .325), s), .128 if not wide else .100, lerp(.06, -.01, s), lerp(2.6, 2.15, s), .5
    if shot == 'wide_d':                                       # lands exactly where the burst takes over
        k = eout(x / .55, 2.2); e1 = (0, -6.62, -.03) if not wide else (0, -6.02, -.03)
        return v3((-.42, e1[1] - .75, -.45), e1, k), (0, -.42, -.03), (12 / 58 if not wide else .2025), .05 * (1 - k), lerp(6.3, 5.6, k), .5
    raise KeyError(shot)

def title_cam(shot, T, g):
    """g: what title.py knows about its scene (full width, top, dist, half, look, O, eye, eyed)"""
    D0 = g['dist']; H0 = g['half']; base = np.array([0, -D0, .30 * g['top']]); tgt = np.array([0, 0, g['look']])
    if shot == 'cold':
        a, b = 2.60, 4.17; s = clamp((T - a) / (b - a)); q = eio(s, 2.15); creep = lerp(1.10, 1.0, eout(T / 2.6, 1.7)); O = np.array(g['O'], float); E = np.array(g['eye'], float); y1 = E[1] - g['eyed']
        p0 = np.array([lerp(-.28, 0., ss(0, 2.6, T)), -D0 * creep, base[2] * lerp(.55, 1., ss(0, 2.6, T))]); m = ss(.0, .43, s)
        eye = np.array([lerp(p0[0], O[0], m), lerp(p0[1], y1, q) + .16 * max(0., T - b), lerp(p0[2], O[2], m)]); t = lerp(tgt, np.array([O[0], E[1], O[2]]), ss(0., .36, s)); half = lerp(H0, g['half1'], ss(.30, 1., s))
        dl = abs(eye[1]) if eye[1] < -.6 else .6; foc = lerp(max(.6, dl - .2), E[1] - eye[1], ss(.10, .36, s))
        return tuple(eye), tuple(t), half, .10 * math.sin(math.pi * ss(.1, .95, s)), foc, lerp(.6, 1.6, ss(0, .3, s) * (1 - ss(.6, 1., s)))
    x = eout((T - 38.571) / 3.0, 2.6); k = lerp(1.17, 1.0, x) - .018 * max(0., T - 40.5) / 3.5 + (.02 if T < 38.571 else 0)
    return (lerp(.10, 0, x), -D0 * k, base[2]), tuple(tgt), H0, 0., D0 * k - .25, .6

def cold_lamps(T, n):
    """one light after another: he says it, the letters do it"""
    w = {}; h0 = kick(T - .02, 3.4); d = 1 - ss(2.50, 2.66, T)
    for i in range(n):
        on = [1.23 + .045 * i, 1.87 + .05 * i] if i < 4 else [2.14 + .15 * (i - 4)]; f = max(1.5 * kick(T - t, 4.2) for t in on); hold = .26 * ss(on[0], on[0] + .05, T); fl = 1 + .10 * math.sin(T * 47 + i * 2.1) * math.sin(T * 31 + i)
        w[f'L{i:02d}'] = (f + hold * fl) * d + .012
    w['rim'] = (.55 * ss(-.05, .25, T) + 2.4 * h0 + 1.3 * kick(T - 1.23, 5) + 2.0 * kick(T - 1.87, 5)) * lerp(.10, 1., d); w['key'] = .25 * d + 1.2 * kick(T - 1.87, 6) * d
    sw = math.exp(-((T - .98) / .16) ** 2); w['sweepl'] = 3.2 * sw + .1 * d; w['sweepr'] = 3.2 * math.exp(-((T - 1.17) / .15) ** 2) + 2.2 * math.exp(-((T - 1.60) / .12) ** 2); w['ember'] = 0.
    e = ss(2.571, 2.70, T); p = 1.9 * kick(T - 2.571, 5) + .8 * kick(T - 4 * B, 5); fl = 1 + .06 * math.sin(T * 39) * math.sin(T * 23 + 1); w['iris'] = e * (1.15 + p) * fl; w['glow'] = e * (.85 + .8 * p) * fl; w['og'] = e * (.9 + 1.1 * p) * fl
    return w
def name_lamps(T, n):
    t1, t2, t3, t4 = 38.5714, 39.4286, 40.7143, 41.1429; w = {}; end = 1 - ss(43.35, 43.9, T); calm = ss(41.9, 43., T)
    for i in range(n):
        t = t1 + .035 * i if i < 5 else t2 + .035 * (i - 5); f = 1.5 * kick(T - t, 3.2) + .55 * kick(T - t4, 3.); fl = 1 + .07 * math.sin(T * 41 + i * 2.3) * math.sin(T * 27 + i); w[f'L{i:02d}'] = (f + .40 * ss(t, t + .06, T) * fl) * end + .004
    w['rim'] = (.02 + 1.5 * ss(t1, t1 + .05, T) + 3.2 * kick(T - t1, 4) + 2.2 * kick(T - t2, 4) + 3. * kick(T - t4, 3)) * end; w['key'] = (.9 * ss(t1, t1 + .1, T) + 2.4 * kick(T - t4, 3)) * end
    g = math.exp(-((T - 42.35) / .22) ** 2); w['sweepl'] = (1.0 * ss(t1, t1 + .1, T) + 3.5 * kick(T - t1, 5) + 5 * math.exp(-((T - 42.15) / .20) ** 2)) * end; w['sweepr'] = (1.0 * ss(t2, t2 + .1, T) + 3.5 * kick(T - t2, 5) + 5 * g) * end; w['ember'] = 0.
    op = ss(38.0, 38.5, T); eye = (.45 * op + .55 * ss(t3, t3 + .06, T) + 1.6 * kick(T - t3, 2.6) + 1.2 * kick(T - t4, 2.2)) * (1 - .55 * kick(T - t1, 9)) * (1 - ss(43.55, 43.98, T)); fl = 1 + .05 * math.sin(T * 37) * math.sin(T * 21 + 2)
    w['iris'] = 1.5 * eye * fl; w['glow'] = 1.05 * eye * fl; w['tig'] = (.55 * ss(t3, t3 + .1, T) + 1.6 * kick(T - t3, 3) + 2.2 * kick(T - t4, 2.4)) * end; w['tigl'] = (.8 * ss(t3, t3 + .1, T) + 3.5 * kick(T - t4, 2.4)) * end; w['og'] = 0.
    return w
