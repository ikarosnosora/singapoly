"""F, film beats 122-171: the lap. One take: the light runs round the ring, the shoe runs after it, one step per tile, through the silk into the stadium: one blow; a pack of two (the sentence, the bell); the medal; a train. The shoe is alone on the way; the backpack has been at the finish all the time.
Times are beats of the take (0 = film beat 122). Every landing lies on a beat or a half beat. Order of the file: the run (way), the camera (KEYS), the things, the shot."""
import os
from film import *
from fx import event, night as NI
from models import stadium_finish as arena
try: from models import medals
except ImportError: medals = None      # the medal of the film copies a real one with its sponsors and is not part of this project
def no_medal(t, foot, yaw): pass
no_medal.camera = lambda cam, train, t, near: None
import pieces as PC, island
from station import _m as MR
import numpy as np, joints, json
D2R, V3, TOP = math.radians, Vector, L.GROUND + .130
PAIR = True      # the runner is a left and a right foot without their bases; False = one shoe on its base, as everywhere else in the film
END, HOUSE = 49., 65      # HOUSE = how the stadium stands: its mouth looks to the last tile and to the sea
HOURS = [(0, 'night'), (15., 'night'), (21.5, 'dawn'), (28.5, 'morning'), (49, 'day')]
sm = lambda x: (lambda q: q * q * (3 - 2 * q))(clamp(x))
s5 = lambda x: (lambda q: q ** 3 * (q * (6 * q - 15) + 10))(clamp(x))
def hill(t, a, b, c): return sm((t - a) / (b - a)) * (1 - sm((t - b) / (c - b)))
def keys(t, *K):
    if t <= K[0][0]: return K[0][1]
    for a, b in zip(K, K[1:]):
        if t <= b[0]: return a[1] + (b[1] - a[1]) * (b[2] if len(b) > 2 else sm)((t - a[0]) / (b[0] - a[0]))
    return K[-1][1]
# ---------- the run. (beat, tile): three heavy hops, a breath in front of the first card, twenty-five quick steps, a hop and a rest before the morning, thirteen quick ones, and off the last tile through the silk into the stadium
STEPS = [(5., 12), (6., 13), (7., 14), (8., 15), (8.5, 15)] + [(9. + i / 2, 16 + i) for i in range(25)] + [(22., 41), (24., 41)] + [(24.5 + i / 2, 42 + i) for i in range(13)]
FLY, REC = .534, .261      # of a hop, in beats: in the air, and the give of the landing (pieces.pose 'hop')
def way(t):
    """-> tile, extra lift, name of the act, its beat"""
    if t < 5: return 12., 0., 'hop', clamp(t - 5 + 1 - REC)      # the light comes: it hops on the spot, lands on 5
    if t >= 30.5: return 54., 0., 'run', 0.
    for (a, i), (b, j) in zip(STEPS, STEPS[1:]):
        if t < b:
            if i == j: return float(i), 0., 'hop', clamp(t - a + 1 - REC)
            if b - a > .75:
                q = t - b + 1 - REC
                return (i + (j - i) * clamp((q - .205) / FLY), .05 * math.sin(math.pi * clamp((q - .205) / FLY)), 'hop', q) if q >= 0 else (float(i), 0., 'hop', clamp(t - a + 1 - REC))
            u = (t - a) / (b - a); return i + (j - i) * (u - .80 * math.sin(TAU * u) / TAU), .15 * math.sin(math.pi * u) ** 1.4, 'run', u
_G = np.linspace(-2, 40, 1681); _L = np.interp(_G, [a for a, _ in STEPS], [j for _, j in STEPS]); _k = np.exp(-.5 * (np.arange(-60, 61) / 40 / .42) ** 2); _k /= _k.sum(); _S = np.convolve(np.pad(_L, 60, 'edge'), _k, 'valid')
def even(t): return float(np.interp(t, _G, _S))      # the same way without the steps
def rel(t, ahead=0., out=0., z=0., i=None):
    """a point seen from the runner: ahead along the ring (in tiles), out + = towards the sea"""
    x, y, h = ring((even(t) if i is None else i) + ahead); return (x - math.sin(h) * out, y + math.cos(h) * out, z)
# ---------- the stadium and what stands in it
SX, SY, _, SS = L.PLACE['stadium']; _a = D2R(HOUSE)
def home(x, y, z=0.): return (SX + SS * (x * math.cos(_a) - y * math.sin(_a)), SY + SS * (x * math.sin(_a) + y * math.cos(_a)), L.GROUND + .01 + SS * z)      # a point of the stadium's own plan
FIELD, SCREEN = home(0, -.80, .06), home(0, 1.04, .70)
MED = (*ring(54)[:2], 0); _n = V3((math.sin(_a), -math.cos(_a), 0))      # the axis stadium - last tile - sea
def axis(d, z, aside=0.): return (MED[0] + _n.x * d - _n.y * aside, MED[1] + _n.y * d + _n.x * aside, z)
# ---------- the end of the lap: one blow. Off the last tile, flat and long; the toe takes the silk at HIT, and with it come the paper, the noise and the great screen
IN, OUT_ = V3(home(0, -.30 if PAIR else -.42, .062)), V3(axis(-.02, TOP + .008, .12) if PAIR else axis(.34, TOP, .44))
OFF, HIT, LAND, SILK = 30.64, 31., 32., .75      # it leaves the tile, breaks the silk, stands on the field; how far from the last tile the silk hangs, on the way into the stadium
UP1, UP2, SHUT, SWING = 35.4, 39.4, 43.4, 44.2      # the pack comes, is cut, goes; the medal
MED_ = V3((*ring(54)[:2], TOP + .008))
def leap(t):
    """-> place, size, how far through"""
    a0 = MED_; u = clamp((t - OFF) / (LAND - OFF)); p = a0.lerp(IN, u); p.z += 4 * .52 * u * (1 - u); return p, .86 + (.52 - .86) * sm((u - .2) / .75), u
def foot(t):
    """where the shoe is, for the lamps, the lens and the way that must be free"""
    if t < OFF and PAIR: return V3((*ring(even(t))[:2], TOP))      # between the two feet
    if t < OFF: i, lift, _, _ = way(t); return V3((*ring(i)[:2], TOP + lift))
    if t < UP1 - .95: return leap(t)[0]
    u = clamp((t - UP1 + .95) / .95); p = IN.lerp(OUT_, u); p.z += 4 * 1.15 * u * (1 - u); return p
# ---------- the two feet. Left and right in turn, on the beats and tiles of STEPS (a second foot comes up beside the first where the run rests)
FS, FW = .82, .195      # size of a foot to the single piece; how far it stands from the line
FEET = sorted([q for q in STEPS if q[0] != 24.] + [(22.5, 41)])
def curve(*K):
    """through the keys (time, value), soft, never beyond them"""
    T, Y = zip(*K); d = [(b - a) / (v - u) for a, b, u, v in zip(Y, Y[1:], T, T[1:])]; m = [0.] + [0. if a * b <= 0 else 2 * a * b / (a + b) for a, b in zip(d, d[1:])] + [0.]
    def f(t):
        if t <= T[0]: return Y[0]
        if t >= T[-1]: return Y[-1]
        i = int(np.searchsorted(T, t, 'right')) - 1; h = T[i + 1] - T[i]; u = (t - T[i]) / h; return Y[i] * (1 + 2 * u) * (1 - u) ** 2 + m[i] * h * u * (1 - u) ** 2 + Y[i + 1] * u * u * (3 - 2 * u) + m[i + 1] * h * u * u * (u - 1)
    return f
def gait(k):
    """foot k (0 = left): when it is in the air (from, to, tile, tile), its pitch against flat (+ = heel up) and its lift. It rolls, pushes off from the toe, folds up behind, swings through low, reaches out, comes down on the front of the foot"""
    a, i = 0., 12; W, P, Z = [], [(0., 0.)], [(0., 0.)]; other = [q[0] for q in FEET[1 - k::2]]
    for b, j in FEET[k::2]:
        o = [q for q in other if a < q < b]; off = max(b - min(.66 * (b - a), 1.15), o[-1] - .16 if o else 0) if j != i else b - .6; d = b - off; g = .42 if j == i else 1. if d < .75 else .86
        P += [(max(a + .4 * (off - a), off - .20 - .25 * (d > .75)), 0.), (off, 48 * g), (off + .28 * d, 88 * g), (off + .5 * d, 62 * g), (off + .72 * d, 10 * g), (off + .88 * d, -10 * g), (b, 5 * g), (b + .07, 0.)]
        Z += [(off, 0.), (off + .3 * d, .33 * g), (off + .55 * d, .23 * g), (off + .8 * d, .09 * g), (b, 0.)]; W.append((off, b, i, j)); a, i = b, j
    if k == 0:      # it pushes off from the last tile and trails; the other one is in front and takes the silk
        P += [(30.64, 0.), (30.82, 50.), (31.02, 86.), (31.3, 66.), (31.62, 18.), (31.84, -8.), (32., 3.), (32.08, 0.), (33.18, 0.), (33.36, -19.), (33.5, 0.)]; Z += [(30.82, 0.), (31.08, .24), (31.45, .08), (31.8, 0.)]
    else: P += [(30.17, 0.), (30.34, 48.), (30.5, 84.), (30.66, 52.), (30.84, 2.), (31., -14.), (31.45, 2.), (31.82, -7.), (32., 3.), (32.08, 0.)]; Z += [(30.34, 0.), (30.55, .28), (30.8, .12), (31., .03), (31.4, 0.)]
    P += [(34.18, 0.), (34.45, 40.), (34.7, 64.), (34.98 + .03 * k, 20.), (35.22, -7.), (35.4, 2.), (35.48, 0.)]; return W, curve(*P), curve(*Z)
GAIT = [gait(0), gait(1)]
def reach(t, k): return curve((OFF, 0.), (HIT, .14), (LAND, 0.))(t) if k else curve((OFF, -.10), (HIT + .1, -.30), (LAND, 0.))(t)      # in the leap: how far in front of the middle, or behind it
# ---------- the camera: keys in the world, one C2 curve through each of place, target, lens
def natural(T, Y):
    T = np.asarray(T, float); Y = np.asarray(Y, float).reshape(len(T), -1); n = len(T); h = np.diff(T); A_ = np.zeros((n, n)); R = np.zeros_like(Y); A_[0, 0] = A_[-1, -1] = 1
    for i in range(1, n - 1): A_[i, i - 1:i + 2] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]; R[i] = 6 * ((Y[i + 1] - Y[i]) / h[i] - (Y[i] - Y[i - 1]) / h[i - 1])
    M_ = np.linalg.solve(A_, R)
    def f(t):
        i = int(np.clip(np.searchsorted(T, t) - 1, 0, n - 2)); t = max(T[0] - .4, min(T[-1] + .4, t)); a, b, w = T[i + 1] - t, t - T[i], h[i]
        return tuple((M_[i] * a ** 3 + M_[i + 1] * b ** 3) / (6 * w) + (Y[i] / w - M_[i] * w / 6) * a + (Y[i + 1] / w - M_[i + 1] * w / 6) * b)
    return f
W1, W2, W3 = 2.2, 2.05, 2.3      # widths of the three big cards
C1, C2 = 14.6, 40.6            # and the tiles behind which two of them stand
def keyframes():
    c1, c2 = rel(0, 0, -.40, 0, C1), rel(0, 0, -.46, 0, C2)
    K = [(0, (20.3, 1.1, 17.6), (5.1, .1, 1.), 40), (1.4, (19.2, .9, 16.1), (5.3, .0, .9), 40), (2.8, (15.2, -1.9, 9.4), (5.4, -1.8, .5), 38), (3.8, (10.8, -4.9, 4.1), (4.5, -4.0, .6), 35), (4.7, (7.3, -6.6, 1.9), (2.6, -4.3, .95), 32), (5.6, (4.4, -7.9, 1.5), (2.05, -4.1, 1.35), 30),
         (6.4, (c1[0] + 1.42, -8.8, 1.56), (c1[0] + .64, -4., 1.60), 29), (7.5, (c1[0] + .30, -8.1, 1.62), (c1[0] + .10, -4., 1.66), 29), (8.5, (c1[0] - .25, -7.9, 1.6), (c1[0] - .12, -4., 1.62), 28.5)]
    for t, ah, o, z, ta, to, tz, l in [(9.7, -1.5, 2.4, 1.2, .32, .1, 1.2, 27), (11., -2.3, 1.55, 1.0, .95, .15, 1.16, 26), (12.2, -2.7, 1.25, 1.05, 1.0, .15, 1.18, 25), (13.3, -2.7, .15, 1.15, .8, 0, 1.18, 25)]: K.append((t, rel(t, ah, o, z), rel(t, ta, to, tz), l))
    K += [(14.4, (-8.2, -1.0, 1.25), rel(0, 0, .2, 1.12, 27.0), 25), (15.45, (-7.75, 1.3, 1.6), rel(0, 0, .3, 1.12, 28.6), 25)]
    for t, ah, o, z, ta, to, tz, l in [(16.7, 2.7, .1, 1.3, -.5, 0, 1.08, 27), (18.2, 3.2, .35, 1.2, -.7, 0, 1.15, 27), (19.4, 3.3, .4, 1.36, -.5, 0, 1.2, 27), (20.4, 2.9, 1.1, 1.42, .1, 0, 1.25, 27)]: K.append((t, rel(t, ah, o, z), rel(t, ta, to, tz), l))
    K += [(21.4, (c2[0] + .25, 5.75, 1.45), (c2[0] - .30, 3.2, 1.40), 25.5), (22.2, (c2[0] + .22, 6.2, 1.48), (c2[0] + .10, 3.2, 1.48), 25), (24.05, (c2[0] + .36, 6.15, 1.5), (c2[0] + .10, 3.2, 1.5), 25)]
    for t, ah, o, z, ta, to, tz, l in [(25.2, -2.6, 2.0, 1.34, .85, 0, 1.12, 25.5), (26.4, -2.8, 1.45, 1.42, 1.1, 0, 1.12, 25)]: K.append((t, rel(t, ah, o, z), rel(t, ta, to, tz), l))
    K += [(27.8, (6.0, 5.4, 1.42), rel(27.8, .6, 0, 1.08), 25), (29., (9.35, 5.7, 1.6), rel(29., .5, 0, 1.05), 25), (30., (11.7, 3.4, 1.75), axis(.2, .95, .45), 26), (31., axis(2.65, 1.5, 1.05), axis(-.6, 1.12, -.12), 27), (32., axis(2.0, 1.47, .38), axis(-1.5, 1.32, .0), 28), (33.2, axis(1.22, 1.5, .05), axis(-2.4, 1.36), 29), (34.2, axis(1.12, 1.5), axis(-2.5, 1.36), 29),
          (35.05, axis(2.75, 1.62, .10), axis(-1.3, 1.42, .06), 28.5), (35.8, axis(3.95, 1.80, .04), axis(-.6, 1.62, .02), 32), (36.8, axis(4.62, 1.9), axis(-.3, 1.82), 35), (38.4, axis(4.8, 1.94), axis(-.3, 1.86), 36), (41.4, axis(4.7, 1.92), axis(-.3, 1.85), 36), (43.4, axis(4.55, 1.86), axis(-.1, 1.68), 36), (45., axis(4.12, 1.42, -.1), axis(.2, 1.27, -.1), 36), (46.4, axis(3.78, 1.30), axis(.3, 1.20), 36), (47.9, axis(3.69, 1.275), axis(.3, 1.25), 29), (49., axis(3.62, 1.26), axis(.3, 1.26), 29)]      # the last lens is the first one of G, and level like it
    return K
KEYS = keyframes(); PLACE_, AIM_, LENS_ = [natural([k[0] for k in KEYS], [k[i] for k in KEYS]) for i in (1, 2, 3)]
# two feet are longer on the way than one shoe: the look a little back to the trailing one (half widths of the picture, + = right), the lens a little wider
KEEP = [(0., 0., 1.), (4.4, 0., 1.), (5.7, .14, .94), (6.7, .11, .93), (7.7, .02, .96), (8.7, .05, .97), (9.6, .42, .93), (10.6, .52, .91), (11.5, .47, .92), (12.4, .20, .94), (13.4, -.32, .93), (14.2, -.42, .92), (15.2, -.18, .95), (16.4, 0., 1.), (19.6, 0., 1.), (20.9, .27, .93), (22., .0, .96), (22.7, -.10, .95), (23.4, -.24, .93), (24., -.22, .91), (24.9, .08, .93), (25.4, .13, .94), (26.4, .14, .94), (27.4, .28, .91), (28.3, .30, .91), (29.2, .18, .93), (30.3, .16, .95), (31.2, 0., 1.), (49., 0., 1.)]
KEEP_ = [curve(*[(k[0], k[i]) for k in KEEP]) for i in (1, 2)]
def look_(t):
    e, a, l = PLACE_(t), AIM_(t), LENS_(t)[0] if t < 47.9 else 29.
    if not PAIR: return e, a, l
    s, z = KEEP_[0](t), KEEP_[1](t); l *= z; dx, dy = a[0] - e[0], a[1] - e[1]; s *= 10.125 / l * math.dist(e, a) / math.hypot(dx, dy); return e, (a[0] + dy * s, a[1] - dx * s, a[2]), l
# past the food centre (tiles 36-39): the lens steps over to the city's side of the ring and looks out, so that the lit stalls pass behind the shoe. OUTSIDE is 0 while the cards are placed and the gardens are planted: all that keeps its place in every other picture
OUTSIDE, STEP_, OVER = [0], (18.1, 19.2, 20., 21.8), dict(ahead=.28, side=-.58, up=.03, shoe=-.21, lens=.82)
def look(t):
    e, a, l = look_(t); k = s5((t - STEP_[0]) / (STEP_[1] - STEP_[0])) * (1 - s5((t - STEP_[2]) / (STEP_[3] - STEP_[2]))) if OUTSIDE[0] else 0.
    if k <= 0: return e, a, l
    e, a, g = V3(e), V3(a), foot(t); d = a - e; h = ring(even(t))[2]; c = d.normalized(); v = V3((g.x, g.y, .6)) - e; x = v.dot(c.cross(V3((0, 0, 1))).normalized()) / v.dot(c) * l / 10.125      # where the shoe stands in the picture, half widths
    e = e + (V3((math.cos(h), math.sin(h), 0)) * OVER['ahead'] + V3((-math.sin(h), math.cos(h), 0)) * OVER['side'] + V3((0, 0, OVER['up']))) * k; l *= 1 + (OVER['lens'] - 1) * k
    b = math.atan2(g.y - e.y, g.x - e.x) + math.atan((x + OVER['shoe'] * k) * 10.125 / l); r = math.hypot(d.x, d.y); return tuple(e), (e.x + math.cos(b) * r, e.y + math.sin(b) * r, e.z + d.z), l
def turf(S, block):
    """the lawn on that side, which the survey of the gardens never saw: once, after the big one is laid. It is there only as long as the lens looks there"""
    if not OUTSIDE[0] or not bpy.data.objects.get('lawn.blades'): return []
    import lawn; W = []
    for i in range(27): e, a, l = look(STEP_[0] + i / 26 * (STEP_[3] - STEP_[0])); W.append((Matrix.Translation(e) @ (V3(a) - V3(e)).to_track_quat('-Z', 'Y').to_matrix().to_4x4(), l))
    return [S.track(o) for o in lawn.more(S, W, (-3.0, 1.5, 3.8, 6.0), block)]
def eye(t):
    e, a, l = look(t); q = t - HIT      # the blow goes through the camera once, very small
    if 0 < q < 1.2: a = (a[0], a[1], a[2] + .045 * math.exp(-5.5 * q) * math.sin(26 * q))
    return e, a, l
_T = np.linspace(-1, 50, 2041); _Y = []
for OUTSIDE[0] in (0, 1): _Y.append(np.unwrap([math.atan2(a[1] - e[1], a[0] - e[0]) - math.pi / 2 for e, a, _ in map(look, _T)]))
OUTSIDE[0] = 0
def steady(c, t):
    """the camera's turn as unbroken numbers. Looking south, to_euler() jumps between (91, 0, 179) and (-89, 180, 0), and the open shutter then sees a whole somersault"""
    e, a, _ = eye(t); d = (V3(a) - V3(e)).normalized(); c.rotation_euler = (math.pi / 2 + math.asin(d.z), 0., float(np.interp(t, _T, _Y[OUTSIDE[0]])))
def lens_axes(t):
    e, a, l = eye(t); f = (V3(a) - V3(e)).normalized(); r = f.cross(V3((0, 0, 1))).normalized(); return V3(e), f, r, r.cross(f), l
# ---------- the photographs along the way: beat of the step, clip, width, ratio, side (+ = towards the sea), how many tiles further on
# one at a time, each another picture, up on a strong beat, the dark ones first. until = down again before the next one comes and before an edge of the picture cuts it
POPS = [(11., 'race/44', 2.3, (2, 3), 1, 7.0, 2., 13.4), (15., 'race/48', 1.6, (2, 3), 1, .5, 1.2, 17.2), (18., 'race/49', 2.9, (3, 2), 1, -3.5, 1., 20.), (25., 'race/58', 2.1, (2, 3), -1, 8., .6, 27.)]
def spot(at, w, side, on, look):
    """where such a card stands, so that its near edge leaves the track free, and how it is turned: towards the camera as it will be a little later"""
    i = dict(STEPS)[at] + on; x, y, h = ring(i); nx, ny = -math.sin(h) * side, math.cos(h) * side; e = eye(at + look)[0]; o = .8
    for _ in range(12): cx, cy = x + nx * o, y + ny * o; yaw = math.atan2(e[1] - cy, e[0] - cx) + math.pi / 2; o = (.66 if 51.5 < i < 52.4 else .40) + w / 2 * abs(math.cos(yaw) * nx + math.sin(yaw) * ny)
    return i, side * o, math.degrees(yaw), (cx, cy)
def silk_line():
    e = [axis(-SILK, TOP + .57, k * .52) for k in (-1, 1)]; return e
BAG_AT = V3(axis(.18, TOP, -.78))      # where the backpack has been waiting: the tile behind the last one
def laps(S):
    """every card of the take, in the order of the film: the night, four in the running, the morning; then the great screen and the pack of two"""
    c1, c2 = rel(0, 0, -.40, 0, C1), rel(0, 0, -.46, 0, C2); e1, e2 = eye(8.2)[0], eye(23.)[0]
    one = big(S, 'race/46', 15, 5., 2.9, c1, (e1[0] - c1[0], e1[1] - c1[1]), W1, away=-.6); two = big(S, 'race/55', 41, 21., 2., c2, (e2[0] - c2[0], e2[1] - c2[1]), W2, away=.5); out = [one]
    for at_, clip, w, ra, side, on, look, until in POPS: i, o, yaw, _ = spot(at_, w, side, on, look); out.append(event.Pop(S, clip, i, at_, until=until, side=o, width=w, ratio=ra, yaw=yaw))
    out.insert(4, two); won = big(S, 'race/66', 54, UP1, SHUT - UP1 - event.UP, axis(-.42, 0), (_n.x, _n.y), W3, style='race'); won.swap('home/81', UP2, way='right'); sy = math.atan2(MED[1] - SCREEN[1], MED[0] - SCREEN[0]) + math.pi / 2
    return out + [Screen(S, 'race/65', HIT, 37., SCREEN, sy, 1.7, (4, 5)), won]
# ---------- things
LAST_YEAR = False    # 2025 is reserved for the comparison
def train(S):
    """the island's train, three cars, out of the station's own model"""
    with bpy.data.libraries.load(os.path.join(OUT, 'mrt.blend')) as (a, b): b.objects = [n for n in a.objects if n.startswith(('train', 'door-train', 'far-door'))]
    O = [o for o in b.objects if o and not o.get('retired')]; root = S.track(link(bpy.data.objects.new('train', None))); names = [o.name for o in O]; print('TRAIN', names[:12], flush=True)
    for m in {m for o in O if o.type == 'MESH' for m in o.data.materials if m and m.node_tree and 'Principled BSDF' in m.node_tree.nodes}:      # its own lacquer, and G's light in it: the last picture of F is the first of G
        q = m.node_tree.nodes['Principled BSDF'].inputs; k = m.name.split('.')[0]
        if k in ('train-black', 'train-red', 'train-white'): q['Coat Weight'].default_value = .5; q['Roughness'].default_value = .28; q['Specular IOR Level'].default_value = .4
        if k == 'train-red': q['Emission Color'].default_value = (1., .25, .18, 1); q['Emission Strength'].default_value = .23
        if k == 'train-white': q['Emission Color'].default_value = (.99, 1., .80, 1); q['Emission Strength'].default_value = .22
        if k == 'cabin-light': MR.glow(m, 4.)
        if k in ('train-inside', 'train-inside-2'):
            t = m.node_tree; c = q['Base Color']; v = t.nodes.new('ShaderNodeVectorMath'); v.operation = 'SCALE'; v.inputs['Scale'].default_value = .55
            if c.links: t.links.new(c.links[0].from_socket, v.inputs[0])
            else: v.inputs[0].default_value = c.default_value[:3]
            t.links.new(v.outputs[0], c)
    for c in range(4):
        e = link(bpy.data.objects.new(f'car {c}', None)); e.parent = root; e.location = (c * 1.419, 0, 0)      # so that the same window stands before the lens at the join as in G
        for o in O:
            k = o if c == 0 else o.copy(); link(k); k.parent = e
    w = box((8.75, .012, .82), (3.1, .626, .05), mat('train tunnel', '#2E322D', rough=.9, ao=0), name='train tunnel'); w.parent = root; w = box((8.2, .012, .06), (3.3, .100, .195), mat('train tunnel', '#2E322D', rough=.9, ao=0), name='train tunnel'); w.parent = root      # behind the far windows it is already the tunnel, no blue sky
    return root
def hall(S, E, F, R, k):
    """the station of G as the paint of the train sees it: the pale vault behind the lens and its lamp hoops. Only for reflections, and only once the train covers the picture"""
    X, Y, Z = -1.8005, -.286, .482; w = lambda x, y, z: E + R * ((x - X) * k) + F * ((y - Y) * k) + V3((0, 0, (z - Z) * k)); O = []
    def lamp(name, c, e):
        m = bpy.data.materials.new(name); m.use_nodes = True; n = m.node_tree.nodes; n.clear(); a, o = n.new('ShaderNodeEmission'), n.new('ShaderNodeOutputMaterial'); a.inputs[0].default_value = (*c, 1); a.inputs[1].default_value = e; m.node_tree.links.new(a.outputs[0], o.inputs[0]); return m
    U_ = [i / 24 * math.pi for i in range(25)]; v = [w(x, *MR.arch(u, 0.)[0]) for x in (-7., 3.4) for u in U_]
    me = bpy.data.meshes.new('hall vault'); me.from_pydata(v, [], [(i, i + 1, i + 26, i + 25) for i in range(24)]); me.materials.append(lamp('hall vault', (.90, 1., .96), .34)); O.append(link(bpy.data.objects.new('hall vault', me)))
    b = MR.arch(math.pi, 0.)[0]; me = bpy.data.meshes.new('hall floor'); me.from_pydata([w(x, *q) for x in (-7., 3.4) for q in (b, (b[0], .20), (.0, .20))], [], [(0, 1, 4, 3), (1, 2, 5, 4)]); me.materials.append(lamp('hall floor', (.9, 1., .96), .15)); O.append(link(bpy.data.objects.new('hall floor', me)))
    for i in range(-18, 2):
        e = (15.5, .40, 3.15)[(i + 18) % 3]
        if e > 1: O.append(tube([w((i + .5) * .21667, *MR.arch(u, .016)[0]) for u in U_[1:-1]], .0085 * k, lamp(f'hall hoop {i}', (1., .97, .91), e), name='hall hoop'))
    for o in O: o.visible_camera = o.visible_diffuse = o.visible_transmission = o.visible_shadow = o.visible_volume_scatter = False; S.track(o)
    return O
class Paper:
    """coloured paper over the finish: every sheet has its whole flight in it, one mesh, new points on every frame"""
    def __init__(s, S, n=300):
        import random; r = random.Random(42); s.P = []; mouth = V3(home(0, -1.42, .25)); side = V3((math.cos(_a), math.sin(_a), 0)); out = V3(_n)
        for i in range(n):
            sg = r.choice((-1, 1)); far = i % 3 == 0; o = mouth + side * sg * r.uniform(.42, .60) if not far else V3(home(sg * r.uniform(.5, 1.), r.uniform(-.6, .7), .9)); v = side * -sg * r.uniform(.1, 1.1) + out * r.uniform(-.75, .85) + V3((0, 0, r.uniform(1.9, 4.3)))
            s.P.append((o, v, HIT + r.uniform(0, .05) + (i % 5) * .06 + (.30 if far else 0), r.uniform(0, 9), r.uniform(1.6, 4.2), r.uniform(.022, .040), r.uniform(.034, .062), r.uniform(.30, .52)))
        me = bpy.data.meshes.new('paper'); k = len(s.P); me.from_pydata([(0, 0, -9)] * (6 * k), [], [f for i in range(k) for f in ((6 * i, 6 * i + 1, 6 * i + 3, 6 * i + 2), (6 * i + 2, 6 * i + 3, 6 * i + 5, 6 * i + 4))]); s.me = me
        for c in (*island.ENAMEL, '#F7F3EA', '#FFC21A'): me.materials.append(mat('paper ' + c, c, rough=.6, spec=.3, ao=0))
        me.polygons.foreach_set('material_index', np.repeat([r.randrange(7) for _ in range(k)], 2)); s.o = link(bpy.data.objects.new('paper', me)); S.live(s.draw)
    def draw(s, t):
        s.o.hide_render = not HIT < t < 41
        if s.o.hide_render: return
        e = V3(eye(t)[0]); Q = []
        for o, v, t0, ph, sp, w, h, fall in s.P:
            u = max(0., t - t0) * BEAT / FPS; k = 1 - math.exp(-2.6 * u); p = o + v * (k / 2.6) + V3((.05 * math.sin(ph + u * 2.3), .05 * math.cos(ph * 2 + u * 2.), -fall * max(0., u - .35 * k) * .9)); p.z = max(p.z, L.GROUND + .02 + .02 * (ph % 1)); z = 0. if u <= 0 or (p - e).length < .55 else smooth_(u / .1); still = p.z < L.GROUND + .05; a = ph + (0 if still else u * sp)
            m = Euler((a * 1.1, a * .7 + ph, ph + a * .4)).to_matrix() if not still else Euler((0, 0, ph)).to_matrix(); Q += [p + m @ V3((x * w, y * h, .012 * y * y * 4)) * z for y in (-.5, 0, .5) for x in (-.5, .5)]
        s.me.vertices.foreach_set('co', np.asarray(Q, 'f4').ravel()); s.me.update()
smooth_ = sm
def tape(S):
    """the silk across the way into the stadium: the toe takes it, it goes at once, and both ends blow back to their posts and fall. From the touch until the ends hang (32 frames) its points come from fx/tape.json: cloth against the real shoes, fx/tape_bake.py; before and after they come from the formulas below"""
    A_, B_ = (V3(q) for q in silk_line()); f = -_n; n = (B_ - A_).normalized(); half = (B_ - A_).length / 2; mid = (A_ + B_) / 2; z = mid.z; gone = HIT + .10; N = 22; m = mat('finish silk', '#E23B2E', rough=.42, sheen=.5, ao=0); post = mat('Kallang • tube', '#D6DDD9', rough=.34, metal=.52, ao=.16)
    gate = []
    for p in (A_, B_): gate.append(cyl(.014, z + .05 - L.GROUND, (p.x, p.y, L.GROUND - .01), post, r=.002, seg=16)); gate.append(blob(.024, mat('Kallang • ferrule', '#DCAC59', metal=.66, rough=.3, ao=0), loc=(p.x, p.y, z + .055), rough=0, sub=2))
    me = bpy.data.meshes.new('finish silk'); me.from_pydata([(0, 0, 0)] * (4 * (N + 1)), [], [(o + 2 * k, o + 2 * k + 1, o + 2 * k + 3, o + 2 * k + 2) for o in (0, 2 * (N + 1)) for k in range(N)]); me.materials.append(m); me.polygons.foreach_set('use_smooth', np.ones(2 * N, bool)); gate.append(link(bpy.data.objects.new('finish silk', me)))
    hit = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fx', 'tape.json'))); speed = me.attributes.new('velocity', 'FLOAT_VECTOR', 'POINT'); rod = [(o, o.location.copy(), i) for i in (0, 1) for o in gate[2 * i:2 * i + 2]]; foot_ = L.GROUND - .01; world = np.array([n, f, (0, 0, 1)])      # Cycles blurs the silk by 'velocity' (units a second), as the shoes beside it are blurred
    def draw(t):
        [setattr(o, 'hide_render', t > 37.) for o in gate]      # behind the card by then
        k_ = round(t * 14) - hit['first']; now = 0 <= k_ < len(hit['P']); ln = hit['lean'][k_] if now else (0.,) * 4      # the posts give a little under the pull and swing out
        for o, at_, i in rod: v = V3((0, 0, z - foot_)) + n * ln[2 * i] + f * ln[2 * i + 1]; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = V3((0, 0, 1)).rotation_difference(v); o.location = at_ + (n * ln[2 * i] + f * ln[2 * i + 1]) * ((at_.z - foot_) / (z - foot_))
        speed.data.foreach_set('vector', ((np.reshape(hit['V'][k_], (-1, 3)) @ world) if now else np.zeros((4 * (N + 1), 3))).astype('f4').ravel())
        if now: me.vertices.foreach_set('co', (np.array(mid) + np.reshape(hit['P'][k_], (-1, 3)) @ world).astype('f4').ravel()); me.update(); return
        g, sc, _ = leap(min(t, LAND)); push = clamp((g - mid).dot(f) + (reach(min(t, LAND), 1) + .33 * FS * sc if PAIR else .30 * sc), 0., .5) if OFF < t else 0.; Q = []; q = max(0., t - gone)
        for s_ in (-1, 1):
            pin = mid + n * s_ * half
            for k in range(N + 1):
                u = k / N
                if t < gone: p = pin.lerp(mid + f * push, u) - V3((0, 0, .02 * math.sin(math.pi * u * .5) * (1 - min(1, push * 4)))); w = V3((0, 0, .036))
                else:
                    a = (math.pi / 2) * (1 - math.exp(-9 * q)) + .5 * math.exp(-1.6 * q) * math.sin(9 * q - 2.2 * u); fall = 1 - math.exp(-3.2 * q * (.4 + u)); d = (n * -s_ * math.cos(a) + f * math.sin(a)) * (.62 * (1 - .72 * fall)); p = pin + d * u + V3((0, 0, -.50 * fall * u + .05 * math.exp(-1.4 * q) * math.sin(11 * q - 5 * u) * u)); w = V3((0, 0, .03 * math.cos(.5 * u * math.sin(6 * q)))) + n * (.018 * u * math.sin(8 * q - 4 * u))
                Q += [p - w, p + w]
        me.vertices.foreach_set('co', np.asarray(Q, 'f4').ravel()); me.update()
    S.live(draw)
def ring_s(t): return way(t)[0]
def dim(new, k_of):
    """every light in these materials goes with the lamps of the town: strength times one number"""
    g = bpy.data.node_groups.new('Lap lamps', 'ShaderNodeTree'); g.interface.new_socket('k', in_out='OUTPUT', socket_type='NodeSocketFloat'); v = g.nodes.new('ShaderNodeValue'); o = g.nodes.new('NodeGroupOutput'); g.links.new(v.outputs[0], o.inputs[0]); n = 0
    for m in new:
        for q in list(m.node_tree.nodes):
            i = q.inputs.get('Emission Strength') if q.type == 'BSDF_PRINCIPLED' else q.inputs.get('Strength') if q.type == 'EMISSION' else None
            if i is None or (not i.links and i.default_value <= 0): continue
            x = m.node_tree.nodes.new('ShaderNodeMath'); x.operation = 'MULTIPLY'; c = m.node_tree.nodes.new('ShaderNodeGroup'); c.node_tree = g; m.node_tree.links.new(c.outputs[0], x.inputs[1]); n += 1
            if i.links: m.node_tree.links.new(i.links[0].from_socket, x.inputs[0])
            else: x.inputs[0].default_value = i.default_value
            m.node_tree.links.new(x.outputs[0], i)
    print('LAP lamps', n, flush=True); return lambda t: (lambda k: k != v.outputs[0].default_value and setattr(v.outputs[0], 'default_value', k))(round(k_of(t), 3))
def signature(m):
    o = []
    for q in (m.node_tree.nodes if m.node_tree else ()):
        i = q.inputs.get('Emission Strength') if q.type == 'BSDF_PRINCIPLED' else q.inputs.get('Strength') if q.type == 'EMISSION' else None
        if i is not None: o.append((q.name, round(i.default_value, 4), i.links[0].from_node.name if i.links else ''))
    return tuple(o)
DARK = lambda t: keys(t, (15.5, 1.), (24., 0.))      # how much night there is for the lamps
def wave(t): return 13 + 51.6 * keys(t, (1.0, 0.), (4.45, 1., lambda x: 1 - (1 - x) ** 1.7 if x > 0 else 0))      # the light runs round the ring, the way the game goes, and ends under the shoe
def glow(i, t):
    """(level, whiteness) of tile i"""
    j = (i - 13) % 52 + 13; u = wave(t) - j; on = sm((u + .35) / .9); fl = math.exp(-max(0., u) / 3.2) * on; k = on * .62 + .75 * fl; w = .25 * on + .7 * fl
    for (a, tile) in STEPS:
        if tile % 52 == i and -.1 < t - a < 3: q = t - a; hit = sm((q + .08) / .1) * math.exp(-max(0., q) * 1.9); k += .62 * hit; w += .5 * hit
    return k * DARK(t), min(1., w)
def only(lamp_, *roots):
    c = bpy.data.collections.new('lit')
    for r in roots:
        for o in (r, *r.children_recursive): c.objects.link(o)
    lamp_.light_linking.receiver_collection = c; return lamp_
def tide(S):
    """night in the water, and out of it again with the light"""
    w = bpy.data.objects.get('water')
    if not w: return
    T = w.data.materials[0].node_tree.nodes; b = next(n for n in T if n.type == 'BSDF_PRINCIPLED' and n.inputs['Transmission Weight'].default_value); v = next((n for n in T if n.type == 'VOLUME_ABSORPTION'), None); I = [(b.inputs['Roughness'], .072), (b.inputs['IOR'], 1.37)] + ([(v.inputs['Color'], (.08, .39, .57, 1)), (v.inputs['Density'], 2.)] if v else []); day = [tuple(i.default_value) if hasattr(i.default_value, '__len__') else i.default_value for i, _ in I]
    mem = [None]
    def go(t):
        k = round(keys(t, (14.5, 1.), (25.5, 0.)), 3)
        if k == mem[0]: return
        mem[0] = k
        for (i, n), d in zip(I, day): i.default_value = mixv(d, n, k) if hasattr(n, '__len__') else d + (n - d) * k
    S.live(go)
def way_clear(S, spots):
    """loose trees and filler houses that stand before the lens, between it and the shoe or the two tiles it comes to, or in a card, go"""
    T = [i * .125 for i in range(round(END * 8) + 1) if i * .125 > 3.8]; seg = []; n = 0; near = []
    for t in T:
        e, a, l = eye(t); g = foot(t); seg.append((e, (g.x, g.y, .42), .12)); f = V3((a[0] - e[0], a[1] - e[1], 0)); near.append((e, f.normalized(), (a[2] - e[2]) / f.length, l, 2.5 if 20.9 < t < 27. else 1.9 if 16.6 < t < 18.2 or 28.2 < t < 29.6 else 1.5))
        if t < 30: seg.append((e, (*ring(way(t)[0] + 2)[:2], .40), .02))
    seg += [(eye(at + d)[0], (x, y, z), .12) for at, x, y in spots for d in (-.6, 0., .5, 1.) for z in (.9, .45)] + [(eye(t)[0], axis(.3, .33, k * .3), .12) for t in (36., 39., 43., 45., 48.) for k in range(-4, 5)]
    def gone(o):
        x, y = o.matrix_world.translation[:2]; bb = [o.matrix_world @ V3(c) for c in o.bound_box]; h = max(c.z for c in bb); r = max(max(abs(c.x - x), abs(c.y - y)) for c in bb) * .85
        for e, a, w in seg:
            d = V3((a[0] - e[0], a[1] - e[1])); q = clamp(((x - e[0]) * d.x + (y - e[1]) * d.y) / max(1e-6, d.length_squared), 0, .97)
            if math.hypot(e[0] + d.x * q - x, e[1] + d.y * q - y) < r + .02 and h > e[2] + (a[2] - e[2]) * q - .15: return True
        for e, f, up, l, far in near:
            u = (x - e[0]) * f.x + (y - e[1]) * f.y; v = abs((x - e[0]) * f.y - (y - e[1]) * f.x)
            if -r < u < far + r * .5 and v < max(u, 0) * 20.25 / 36 * 18 / l + r and h > e[2] + max(u + r, .1) * (up - 18 / l): return True
    def later():
        """the big trees of the garden are planted after this take is built (fx/meadow): the same for them, once"""
        T = [o for o in bpy.data.objects if o.name.startswith('meadow.raintree') and not o.hide_render]
        if not T: return False
        G = [o for o in T if gone(o)]
        for o in G: o.hide_render = True
        print('LAWN cleared', len(G), 'of', len(T), 'big trees', flush=True); return True
    for o in S.objs:
        nm = o.name.lower()
        if not nm.startswith(('green.', 'fab.')) and not any(w in nm for w in ('palm', 'tree', 'shrub', 'bush', 'house', 'shop', 'block', 'office', 'bung', 'post', 'lamp', 'sign')): continue
        if o.name.split('.')[0] in {k.split('.')[0] for k in L.PLACE}: continue
        x, y = o.location[:2]; bb = [o.matrix_basis @ V3(c) for c in o.bound_box] if o.type == 'MESH' else [V3((x - .3, y - .3, .2)), V3((x + .3, y + .3, 1.2))]; h = max(c.z for c in bb); r = max(max(abs(c.x - x), abs(c.y - y)) for c in bb) * .8; go = any(math.hypot(x - cx, y - cy) < r + .62 for _, cx, cy in spots)
        for e, a, w in seg:
            if go: break
            d = V3((a[0] - e[0], a[1] - e[1])); q = clamp(((x - e[0]) * d.x + (y - e[1]) * d.y) / max(1e-6, d.length_squared), 0, .97); go = math.hypot(e[0] + d.x * q - x, e[1] + d.y * q - y) < r + (.28 if q < .05 else w) and h > e[2] + (a[2] - e[2]) * q - .22
        for e, f, up, l, far in near:      # near and in the picture: only a blur over the track
            if go: break
            u = (x - e[0]) * f.x + (y - e[1]) * f.y; v = abs((x - e[0]) * f.y - (y - e[1]) * f.x); go = -r < u < far + r * .8 and v < max(u, 0) * 20.25 / 36 * 18 / l + r and h > e[2] + max(u + r, .1) * (up - 18 / l) - .06
        if go: o.hide_render = True; n += 1
    print('CLEARED', n, 'loose things', flush=True); return later
def big(S, clip, tile, at_, hold, stand, face, width, light=1., away=1., style=None):
    """a full card that jumps out of the tile and is put down beside the track, so that the runner passes in front of it. away: which side it swings to on its way, 1 = behind, below 0 = towards us"""
    c = event.Card(S, clip, tile, at_, hold, face=(stand[0] + face[0], stand[1] + face[1]), width=width, ratio=(2, 3), light=light, style=style); c.p = (stand[0], stand[1]); c.yaw = math.atan2(face[1], face[0]) + math.pi / 2; c.n = (math.sin(c.yaw), -math.cos(c.yaw)); c.turns = 1 + ((c.yaw - (c.home[2] + math.pi)) % math.tau) / math.tau
    if away != 1.: c.where = lambda t, w=c.where: (lambda o: {**o, 'away': o['away'] * away})(w(t))
    return c
class Screen(event.Card):
    """the big screen of the stadium, the last card of the lap: nobody sees it before the silk goes, then it claps up over the far stand and simply runs, until the pack stands before it. Its foot is its hinge"""
    screen_ = True
    def __init__(s, S, clip, at_, until, loc, yaw, width, ratio):
        event.Card.__init__(s, S, clip, 54, at_, 1e9, yaw=math.degrees(yaw), width=width, ratio=ratio, light=0.); s.until, s.loc = until, loc; s.tile = None; s.pop = 1; s.wall = []
        for o in s.parts + s.backs: o.hide_render = True
    def give(s, t): return 0.
    def up(s, t):
        """0 = lies flat behind the stand, 1 = stands; a quarter of a second, once a little too far"""
        u = (t - s.at) * BEAT / FPS; k = clamp(u / .24); return 1 - (1 - k) ** 2.4, 5. * math.exp(-9 * max(0, u - .24)) * math.sin(24 * max(0, u - .24))
    def where(s, t): on = s.at < t < s.until; b, over = s.up(t); return dict(on=on, open=b, z=0., turns=0., size=smo_(b), flat=1 - b, away=0., home=0., tilt=over, roll=0., side=0, other=None, shown=1. if on else 0., yaw=0., glow=0., swing=0.)
    def picture(s, t): return [(0, s.clips[0][1], (t - s.at) * BEAT / FPS, 1.)] if s.where(t)['on'] else []
    def pose(s, t):
        o = s.where(t); on = o['on']; r = s.root; r.hide_render = not on; r.location = s.loc if on else (0, 0, -9); r.rotation_euler = (math.radians(-90 * o['flat'] + o['tilt']), 0, s.yaw); r.scale = (o['size'],) * 3; s.glow.hide_render = True
        for k in (0, 1): s.faces[k].hide_render = not on or k == 1; s.faces[k].color = (*event.tint(s.clips[0][1]), 1.)
        for q in s.parts + s.backs: q.hide_render = True
        for q in s.wall: q.hide_render = not on
smo_ = lambda b: .15 + .85 * sm(b / .85)
# ---------- the take
@shot(209, beats=49, light='day', name='F', sky=HOURS)
def lap(S):
    L.PLACE['stadium'] = (SX, SY, HOUSE, SS); import stadium as ST; S.cam(*eye(0)); S.city(); ST.open_roof(1.)
    for o in bpy.data.objects:
        if PAIR and o.name.startswith('stadium-arch'): o.location.y += .56      # the red gantry stands behind the runner
    root = next(o for o in S.objs if o.name.split('.')[0] == 'stadium'); before = {m: signature(m) for m in bpy.data.materials}
    feet = [S.piece('shoe', base=not PAIR) for _ in range(1 + PAIR)]; shoe, bag = feet[0], S.piece('backpack')
    flutter = arena.approach(S, ring, TOP + .008, 53., 54.); arena.dress(root); crowd = arena.spectators(S, root)
    sweep, show = NI.skyline(S, True, NI.low_beams), NI.fountains(S, 1.1, lambda t: t < 13.); NI.quay_lamps(S); NI.mirror(S, DARK)      # the night of Marina Bay
    from fx import jet; jet.board(S, -6, 92, 52)      # the Merlion's water at night, as in C and H
    lamps = dim([m for m in bpy.data.materials if m.node_tree and before.get(m) != signature(m) and not m.name.startswith('Kallang')], lambda t: .9 * keys(t, (1., .30), (4., 1.)) * DARK(t)); S.live(lamps); tide(S)
    tiles = NI.tile_objects(); seen = []
    def lit(t):
        if not seen: NI.porcelain(False); seen.append(1)
        for i, o in tiles:
            k, w = glow(i, t); q = (round(k, 3), round(w if k > .001 else 0., 3))
            if o.get('lit') is None or tuple(o['lit']) != q: o.color = (*q, 0., 1.); o['lit'] = q      # by day nothing changes any more, and what is not touched need not be sent to the card again
    S.live(lit); NI.shine(S)
    cards = laps(S); one, two, scr, won = cards[0], cards[4], cards[-2], cards[-1]; pops = [c for c in cards if isinstance(c, event.Pop)]; spots = [(c.at + 1, *c.p[:2]) for c in cards if c is not scr]
    white = mat('Kallang • board', '#F1EDE2', rough=.35, coat=.4); board = S.track(box((1.68, .07, 2.02), (0, .06, -.02), white, r=.012, name='board')); board.parent = scr.root; scr.wall.append(board); legs = []
    q, r_ = V3((math.sin(scr.yaw), -math.cos(scr.yaw), 0)), V3((math.cos(scr.yaw), math.sin(scr.yaw), 0))
    for sx in (-.62, .62): g = V3(SCREEN) + r_ * sx - q * .10; legs.append(S.track(cyl(.022, g.z + .3 - L.GROUND, (g.x, g.y, L.GROUND), mat('Kallang • strut', '#FCF7EC', rough=.34))))
    for o in one.root.children_recursive: o.visible_glossy = False      # the photograph is laid in later: until then the card would lie in the dark water as a grey slab. The towers behind it lie there instead
    trees, done, grown = way_clear(S, spots), [], []; hang = medals.race(S, LAST_YEAR, start=SWING, pack=won) if medals else no_medal; mrt = train(S); Paper(S); tape(S)
    key = S.track(only(light('AREA', (0, 0, 3), k=20, size=1.1, color=(1, .92, .80)), *feet)); rim = S.track(only(light('AREA', (0, 0, 3), k=26, size=.5, color=(.60, .78, 1.)), *feet))
    gel = plane_(S) if os.getenv("GEL") == "old" else lambda t: None
    near = lambda a, b: a + math.tau * round((b - a) / math.tau)
    last = ring(54)[2] + math.pi / 2; into = near(math.atan2((IN - MED_).y, (IN - MED_).x) + math.pi / 2, last)      # along the track; and towards the field
    from bay import act as pose_, LEVEL; aside = D2R(56)      # it comes down across the track, so that one sees the yellow of it
    def shoe_at(t):
        i, lift, name, b = way(t); h = ring(i)[2]; face = h + math.pi / 2
        if t < OFF:      # the run; with the last step it already leans into the turn
            push = one.give(t) if 14.6 < i < 15.4 else two.give(t) if 40.6 < i < 41.4 else 0.
            S.put(shoe, i, lift=lift + push + (.008 if i > 52.6 else 0), turn=keys(t, (4.4, -14.), (5.6, 0.)) + 20 * hill(t, 6., 7.2, 8.8) + 20 * hill(t, 21.2, 22.2, 24.4) + math.degrees(into - last) * .8 * sm((t - 29.9) / .68), act=name, beat=b); return
        if t < LAND:      # flat and long, through the silk, on to the field
            p, sc, u = leap(t); S.set(shoe, p, last + (into - last) * (.8 + .2 * sm(u / .4)) + aside * s5(u), scale=sc)
            pose_(shoe, fore=-17 * hill(u, 0, .24, .7) + 13 * hill(u, .55, .86, 1.02), tall=1 + .12 * hill(u, 0, .14, .45) - .10 * hill(u, .86, 1., 1.2), swing=.9 * hill(u, .04, .3, .75) - .5 * hill(u, .6, .85, 1.1)); return
        if t < UP1 - .95:      # once more for joy, then it stands and looks up at the finish
            S.set(shoe, IN, into + aside, scale=.52, act='hop', beat=clamp(t - 33 + .739) if t > 32.262 else clamp(t - LAND + .739)); return
        up = into + D2R(38)
        if t < UP1:
            u = clamp((t - UP1 + .95) / .95); p = foot(t); S.set(shoe, p, into + aside + (up - into - aside) * s5(u), scale=.52 + .34 * sm(u / .7)); pose_(shoe, fore=12 * hill(u, 0, .3, .7) - 8 * hill(u, .5, .85, 1.), tall=1 + .1 * hill(u, 0, .2, .5), swing=.9 * hill(u, .05, .35, .8)); return
        S.set(shoe, (OUT_.x, OUT_.y, TOP + won.give(t)), up, act='hop', beat=clamp(t - UP1 + .739) if t < UP1 + .3 else 0.)
        if t > UP1 + .3: PC.pose(shoe, 'tilt', .9 * sm((t - UP1 - .45) / .8))      # looks up, and stays like that: at the card, at the medal
    turned, up_to = into + D2R(40), into + D2R(78)      # on the last tile they stand along the track, both soles on it, inside the fence
    def bend(t): return (into - last) * .8 * sm((t - 29.9) / .68)
    def feet_at(t):
        """the feet of a runner whom nobody sees: the sole that bears stays where it is"""
        side = lambda h: V3((math.cos(h), math.sin(h), 0)); nose = lambda h: V3((math.sin(h), -math.cos(h), 0))
        for k, (r, (W, pitch, lift)) in enumerate(zip(feet, GAIT)):
            sg = 1 - 2 * k; p_, z_ = pitch(t), lift(t); sc = .86; a, b, i, j = next((w for w in W if t < w[1]), W[-1]); q = clamp((t - a) / (b - a)); q = 0. if t < a else q; bear = 1 - sm(q * 3); g = sm(q)
            hi, hj = ring(i)[2] + math.pi / 2 + (bend(max([w[1] for w in W if w[1] <= t], default=0.)) if t < b else 0), ring(j)[2] + math.pi / 2 + bend(b); hj = near(hj, hi); h = hi + (hj - hi) * g
            m = V3((*ring(i + (j - i) * g)[:2], TOP)); h0 = ring(i + (j - i) * g)[2] + math.pi / 2; pl = m + side(h0) * sg * (FW + .02 * math.sin(math.pi * q)); pl.z += .008 * (i + (j - i) * g > 52.6) + (one.give(t) if 14.6 < i + (j - i) * g < 15.4 else two.give(t) if 40.6 < i + (j - i) * g < 41.4 else 0.); dh = hj - hi
            tilt = -clamp(math.degrees(dh) * .28, -7, 7) * math.sin(math.pi * q) * sg; since = min([t - w[1] for w in W if w[1] <= t] + [t - x for x in (LAND, UP1) if x <= t], default=9.); tall = 1 - .055 * math.exp(-11 * since) * min(1., since / .05) + .03 * hill(q, 0., .2, .6); laces = .7 * hill(q, .02, .35, .8) - .5 * math.exp(-7 * since) * min(1., since / .06)
            go_ = 30.34 if k else 30.82
            if t > go_ and t < UP1 - .95:      # the leap: off the bearing foot into the flight of the two
                c, sc, u = leap(t); c = c if t > OFF else c - nose(into) * (OFF - t) * ((IN - MED_).to_2d().length / (LAND - OFF)); hh = last + (into - last) * (.8 + .2 * sm(u / .4)) + (turned - into) * s5(u); e_ = sm((t - go_) / (.62 if k else .5)); flat = FW * sc / .86
                pl = pl.lerp(c + nose(into) * reach(t, k) + side(hh) * sg * flat, e_); h = h + (near(hh, h) - h) * e_; tilt = 0.; bear = 1. if t > LAND else 1 - sm((t - go_) * 5)
                if t < LAND: laces = .8 * hill(u, .04, .3, .75) - .4 * hill(u, .6, .85, 1.1); tall = 1 + .05 * hill(u, 0, .14, .45)
            elif t >= UP1 - .95:
                u = clamp((t - UP1 + .95) / .95); c = foot(t); sc = .52 + .34 * sm(u / .7); h = turned + (up_to - turned) * s5(u); pl = c + side(h) * sg * (FW + (.18 - FW) * sm(u)) * sc / .86 - nose(h) * sg * .08 * sm(u); bear = 1 - sm(u * 4) if t < UP1 else 1.; tilt = 0.
                if t < UP1: laces = .8 * hill(u, .05, .35, .8); tall = 1 + .06 * hill(u, 0, .2, .5)
                else: pl.z = TOP + .008 + won.give(t)
            sc *= FS; w_ = D2R(p_); pl += nose(h) * bear * sc * (.33 if p_ > 0 else -.69) * (1 - math.cos(w_))      # the toe that pushes, or the heel, stays on its spot
            S.set(r, pl, h, scale=(sc * sg, sc, sc)); pose_(r, high=z_ / sc - PC.PLINTH, fore=p_ - LEVEL, lean=tilt, tall=tall, swing=laces)
    out_ = math.atan2(_n.y, _n.x) + math.pi / 2
    def waits(t):
        """the backpack waits here, looks down the track and follows the shoe"""
        S.set(bag, BAG_AT, keys(t, (29., out_ + D2R(78)), (30., out_ + D2R(92)), (31.1, out_ + D2R(92)), (32.2, out_ + D2R(150), s5), (34.5, out_ + D2R(150)), (35.5, out_ + D2R(112), s5)), act='hop', beat=0.)
        lean = .55 * hill(t, 28.2, 29., 30.) if t < 31 else 0.
        if lean > 0: PC.pose(bag, 'tilt', lean)
        elif t > UP1 + .7:      # a small lean toward the medal with the whole sole on the plate: the full tilt would hang the bag over one far point
            from changi import act; x_ = sm((t - UP1 - .7) / .9); act(bag, lean=3 * x_, turn=8 * x_, fore=2 * x_)
    near_block = S.track(bpy.data.objects['hdb.2'])
    by_block = S.track(bpy.data.objects['hdb'])
    def go(t):
        if not done and trees(): done.append(1)
        OUTSIDE[0] = int(hasattr(S, 'garden_view') or not DRESS); sweep(t, t < 11.); show(t)
        if not grown: grown.extend(turf(S, by_block))
        for o in grown: o.hide_render = not 18. < t < 22.
        by_block.hide_render = 19.2 < t < 21.6 and OUTSIDE[0] == 1      # comes into the picture only with the step to the inner side, and then stands before the stalls
        near_block.hide_render = 24.3 < t < 28.6      # behind the lens before and after: from the way itself it would stand in the picture as a blur
        e, a, l = eye(t); (feet_at if PAIR else shoe_at)(t); waits(t); [c.pose(t) for c in cards]; k_ = scr.up(t)[0] if scr.at < t < scr.until else 0.      # from above by night the board would be a blank plate
        for o in legs: o.hide_render = k_ < .02; o.scale.z = max(.02, k_)
        flutter((t - 30) * BEAT if t < 33 else 60.); crowd(14 + ((t - HIT) * BEAT) % 24 if HIT < t < 36.6 else 0)
        V_, f, r_, up_, _ = lens_axes(t); P = foot(t) if PAIR else shoe.location; k = DARK(t) * (.45 + .55 * sm((t - 3.9) / .7)); aim = V3((P.x, P.y, .62)); to = V3((V_.x - P.x, V_.y - P.y, 0)).normalized(); si = V3((-to.y, to.x, 0))
        key.location = aim + to * .30 - si * 1.35 + V3((0, 0, 1.15)); key.rotation_euler = (aim - key.location).to_track_quat('-Z', 'Y').to_euler(); key.data.energy = 17 * k + .001; rim.location = aim - to * 1.2 + si * .7 + V3((0, 0, 1.1)); rim.rotation_euler = (aim - rim.location).to_track_quat('-Z', 'Y').to_euler(); rim.data.energy = 24 * k + .001
        rest = (*axis(-.22, 0, -.16)[:2], 1.12); hang(t, rest, back_yaw); go_train(t); gel(t)
        stay = lambda a, b, c, d: sm((t - a) / (b - a)) * (1 - sm((t - c) / (d - c))); run = (V3((P.x, P.y, .7)) - V_).dot(f); fd = 16.5 + (run - 16.5) * sm((t - 2.2) / 1.4)
        w, c = max(((stay(c.at + .2, c.at + 1., c.shut, c.shut + .6), c) for c in (one, two, won)), key=lambda q: q[0]); fd += ((V3(c.middle()) - V_).dot(f) - .12 - fd) * w
        w, c = max(((stay(c.at, c.at + .4, c.until - .1, c.until + .4), c) for c in pops), key=lambda q: q[0]); fd += ((V3(c.middle()) - V_).dot(f) - fd) * .55 * w      # shoe and card both: between the two
        fd += ((V3(SCREEN) - V_).dot(f) - fd) * .8 * stay(HIT + .3, 32.4, UP1 - 1.1, UP1 - .3); fd += ((V3(rest) - V_).dot(f) + .035 - fd) * sm((t - SWING - .1) / .83)
        S.cam(e, a, l, fstop=keys(t, (2.6, 34.), (4.4, 12.), (5.6, 8.), (8.9, 8.), (10.4, 20.), (20.8, 20.), (22., 9.), (24., 9.), (25., 20.), (30.6, 20.), (31.4, 28.), (34.4, 28.), (35.6, 12.), (36.4, 8.), (44.3, 8.), (45.1, 12.), (48.1, 12.), (48.6, 40.), (49., 68.)), focus=max(.4, fd + (NEAR_ - fd) * sm((t - 48.12) / .3))); steady(S.C, t)
        hang.camera(S.C, mrt, t, NEAR_)
    back_yaw = math.atan2(_n.y, _n.x) + math.pi / 2; E_, F_, R_, U_, LL = lens_axes(49.); ty = math.atan2(-R_.y, -R_.x)
    J_ = joints.F_G; CAR = 1.75; NEAR_ = J_['width'] * CAR * LL / 20.25      # as much of the train's side in the picture as in the first frame of G
    glass = hall(S, E_, F_, R_, CAR)
    def go_train(t):
        x = (t - 49.) * CAR * J_['speed']; c = E_ + F_ * (NEAR_ - .074 * CAR) + V3((0, 0, -CAR * .482)); p = c - R_ * (x + CAR * J_['at']); mrt.location = p; mrt.rotation_euler = (0, 0, math.atan2(R_.y, R_.x)); mrt.scale = (CAR,) * 3
        hide = t < 47.6
        for o in glass: o.hide_render = t < 48.42
        for o in mrt.children_recursive: o.hide_render = hide
    def air(t): bpy.context.scene.view_settings.exposure = -.20 * DARK(t) * sm((t - .1) / 1.2)
    S.live(air); return go
def plane_(S):
    """the blue of the gel in front of the lens, thinning into the night"""
    m = bpy.data.materials.new('gel veil'); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; n.clear(); e, tr, x, o = n.new('ShaderNodeEmission'), n.new('ShaderNodeBsdfTransparent'), n.new('ShaderNodeMixShader'), n.new('ShaderNodeOutputMaterial'); e.inputs[0].default_value = (*joints.GEL, 1); l.new(tr.outputs[0], x.inputs[1]); l.new(e.outputs[0], x.inputs[2]); l.new(x.outputs[0], o.inputs[0])
    p = S.track(link(bpy.data.objects.new('gel veil', bpy.data.meshes.new('gel veil')))); p.data.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)]); p.data.materials.append(m); p.visible_shadow = False
    c = n.new('ShaderNodeTexCoord'); q = n.new('ShaderNodeTexNoise'); q.inputs['Scale'].default_value = 5.; q.inputs['Detail'].default_value = 2.; q.inputs['Distortion'].default_value = 1.4; l.new(c.outputs['Object'], q.inputs['Vector']); w = n.new('ShaderNodeMapRange'); w.interpolation_type = 'SMOOTHSTEP'; l.new(q.outputs[0], w.inputs[0]); l.new(w.outputs[0], x.inputs[0])
    def thin(t):      # it opens where it is thinnest, and what is left of it goes dark like deep water: no curtain, the blue becomes the sea
        k = clamp((t - .11) / 1.4); w.inputs[1].default_value = 1.24 * k - .47; w.inputs[2].default_value = 1.24 * k + .17; d = sm((t - .11) / .9); e.inputs[0].default_value = (*mixv(joints.GEL, (.003, .012, .055), d), 1)
    S.live(thin)
    def pose(t): E, f, r, u, _ = lens_axes(t); p.location = E + f * .6; p.rotation_euler = Matrix((r, u, -f)).transposed().to_euler(); p.hide_render = t > 1.52
    return pose
